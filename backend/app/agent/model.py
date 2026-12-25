import json
import re

import httpx
from pydantic import BaseModel, Field, ValidationError

from ..config import Problem, configured
from .tool_registry import definitions


class Function(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    arguments: str = Field(max_length=16000)


class Call(BaseModel):
    id: str = Field(min_length=1, max_length=128)
    type: str = Field(pattern="^function$")
    function: Function


class Reply(BaseModel):
    content: str | None = Field(None, max_length=24000)
    tool_calls: list[Call] | None = Field(None, max_length=6)


async def complete(ctx, messages):
    cfg = ctx.settings
    if not configured(cfg.deepseek_api_key):
        raise Problem("尚未配置模型，请联系管理员")
    try:
        response = await ctx.client.post(
            cfg.deepseek_base_url.rstrip("/") + "/chat/completions",
            headers={"Authorization": "Bearer " + cfg.deepseek_api_key.get_secret_value()},
            json={
                "model": cfg.deepseek_model,
                "messages": messages,
                "tools": definitions(),
                "tool_choice": "auto",
                "max_tokens": 3000,
                "stream": False,
            },
            timeout=cfg.agent_total_timeout_seconds,
        )
        response.raise_for_status()
        reply = Reply.model_validate(response.json()["choices"][0]["message"])
        if reply.content:
            reply.content = re.sub(
                r"<think>.*?(?:</think>|$)", "", reply.content, flags=re.S | re.I
            ).strip()
        return reply
    except httpx.TimeoutException:
        raise
    except httpx.HTTPError as exc:
        raise Problem("模型服务暂时不可用，请稍后重试") from exc
    except (ValueError, ValidationError, KeyError, TypeError, IndexError) as exc:
        raise Problem("模型响应格式异常，请重新提问") from exc


def demo(ctx, question, outputs, files):
    """离线规则示例。所有动作仍走同一套工具校验、执行和记录流程。"""
    if outputs:
        return Reply(content="**本地演示 · 工具返回**\n\n" + "\n\n".join(outputs)[:23500])
    calls = []

    def add(name, **args):
        calls.append(
            Call(
                id=f"demo-{len(calls)}",
                type="function",
                function=Function(name=name, arguments=json.dumps(args, ensure_ascii=False)),
            )
        )

    if re.search("上传|文件|文档", question):
        if not files:
            return Reply(content="请先上传一份 TXT 或 Markdown 文件，再让我读取它。")
        add("read_uploaded_file", file_id=files[0]["id"])
    if re.search("知识库|制度|报销|年假|住宿|出差", question):
        add("search_knowledge_base", query=question[:1000])
    match = re.search(r"[\d(][0-9. ()]{0,198}[+*/×÷-][0-9. ()+*/×÷-]{0,198}\d\)*", question)
    nights = re.search(r"(\d+)\s*晚.*?每晚\s*(\d+)", question)
    if match or nights:
        add("calculate", expression=match[0] if match else " × ".join(nights.groups()))
    if re.search("清单|列表|表格|编号", question):
        fmt = (
            "markdown_table"
            if "表格" in question
            else "numbered_list"
            if "编号" in question
            else "bullet_list"
        )
        add(
            "format_text",
            text=re.split("[：:]", question)[-1].replace("、", "\n").replace("，", "\n"),
            format=fmt,
        )
    if calls:
        return Reply(tool_calls=calls)
    return Reply(
        content="当前为本地演示，可试试 **计算 3 × 380**、读取上传文件或整理清单。完整问答需要在后端配置 DeepSeek。"
    )
