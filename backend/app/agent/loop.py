import asyncio
import re

import httpx

from ..config import Problem
from . import model
from .prompts import SYSTEM, file_list
from .tool_registry import enqueue, execute


def validate_answer(text, sources):
    used = {}
    valid = {s["index"]: s for s in sources}

    def replace(match):
        number = int(match[1]) if len(match[1]) <= 4 else 0
        if number not in valid:
            return "（来源未核实）"
        used[number] = valid[number]
        return f"[{number}]"

    # 来源位置由服务端渲染，不信任模型自写的文献表、页码与文件名。
    text = re.split(r"(?m)^\s*#{0,6}\s*\**(?:参考来源|引用来源|参考文献|来源)\s*[:：]", text)[0]
    text = re.sub(
        r"(?i)《[^》\n]{1,256}》|[^\s，。；、：:()（）\[\]]{1,256}\.(?:pdf|docx)\b|第\s*\d+\s*[页段]",
        "（见来源卡片）",
        text,
    )
    text = re.sub(r"\[(\d+)\](?:\([^)]*\))?", replace, text)
    return text.strip(), list(used.values())


async def run(ctx, question):
    files = ctx.db.files(ctx.sid)
    history = ctx.db.rows(
        """SELECT role,substr(content,1,4000) AS content FROM messages
        WHERE session_id=? AND status='done' ORDER BY rowid DESC LIMIT 12""",
        ctx.sid,
    )
    messages = [{"role": "system", "content": SYSTEM}, *reversed(history)]
    if files:
        messages[-1]["content"] = file_list(files) + "\n用户问题：" + question
    outputs = []
    for step in range(ctx.settings.agent_max_rounds + 1):
        if ctx.settings.demo:
            reply = model.demo(ctx, question, outputs, files)
        else:
            reply = await model.complete(ctx, messages)
        if not reply.tool_calls:
            answer, refs = validate_answer(reply.content or "", ctx.sources)
            if not answer:
                raise Problem("模型未返回有效内容，请尝试重新提问")
            return answer, refs
        if step >= ctx.settings.agent_max_rounds:
            raise Problem("已达到工具调用轮次上限，请缩小问题范围后重试")
        calls = reply.tool_calls
        if len({c.id for c in calls}) != len(calls):
            raise Problem("模型返回重复的调用编号")
        messages.append(
            {"role": "assistant", "content": None, "tool_calls": [c.model_dump() for c in calls]}
        )
        events = [enqueue(ctx, c.function.name, c.function.arguments) for c in calls]
        for call, eid in zip(calls, events, strict=True):
            output = await execute(ctx, eid, call.function.name, call.function.arguments)
            if ctx.settings.demo and call.function.name == "search_knowledge_base" and ctx.sources:
                outputs.append("\n\n".join(f"{s['excerpt']} [{s['index']}]" for s in ctx.sources))
            else:
                outputs.append(output)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": output})
        if sum(len(m.get("content") or "") for m in messages) > 96000:
            raise Problem("本次读取内容过多，请缩小范围后重试")


async def respond(ctx, question):
    status = "error"
    answer = "请求已中断，请稍后重试"
    refs = []
    try:
        async with asyncio.timeout(ctx.settings.agent_total_timeout_seconds):
            answer, refs = await run(ctx, question)
            status = "done"
    except Problem as exc:
        answer = str(exc)
    except (TimeoutError, httpx.TimeoutException):
        answer = "回答超时，请简化问题后重试"
    except Exception:
        answer = "生成回答时发生错误，请稍后重试"
    finally:
        ctx.db.finish(ctx.mid, answer, status, refs)
