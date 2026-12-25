import asyncio
import json
from dataclasses import dataclass, field
from time import monotonic

import httpx
from pydantic import ValidationError

from ..config import Problem, Settings
from ..db import Database, now, uid
from ..tools import calculator, file_reader, formatter, knowledge_search
from .schemas import Calculate, Format, Read, Search


@dataclass
class Context:
    settings: Settings
    db: Database
    client: httpx.AsyncClient
    sid: str
    mid: str
    sources: list[dict] = field(default_factory=list)
    seen: set[str] = field(default_factory=set)


TOOLS = {
    "search_knowledge_base": (
        Search,
        knowledge_search.run,
        "检索知宝团子的企业知识库，返回真实片段及引用编号。",
    ),
    "read_uploaded_file": (
        Read,
        file_reader.run,
        "按文件 ID 读取当前对话的文件，一次至多 200 行。",
    ),
    "calculate": (Calculate, calculator.run, "计算十进制数字、括号、加减乘除组成的表达式。"),
    "format_text": (Format, formatter.run, "按换行或分号分项，生成项目符号、编号、表格或摘录。"),
}


def definitions():
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": desc,
                "parameters": model.model_json_schema(),
            },
        }
        for name, (model, _, desc) in TOOLS.items()
    ]


def clip(value, n):
    return value if len(value) <= n else value[: n - 5] + "…已截断"


def enqueue(ctx, name, raw):
    eid = uid()
    args = {}
    if name in TOOLS:
        try:
            parsed = TOOLS[name][0].model_validate_json(raw)
            args = {k: clip(str(v), 160) for k, v in parsed.model_dump().items()}
        except ValidationError:
            args = {"error": "参数格式错误"}
    ctx.db.execute(
        """INSERT INTO tool_calls(id,session_id,message_id,tool_name,arguments_json,status,created_at)
    VALUES(?,?,?,?,?,'waiting',?)""",
        eid,
        ctx.sid,
        ctx.mid,
        clip(name, 64) if name.isidentifier() else "unknown",
        json.dumps(args, ensure_ascii=False),
        now(),
    )
    return eid


async def execute(ctx, eid, name, raw):
    start = monotonic()
    ctx.db.execute("UPDATE tool_calls SET status='running' WHERE id=?", eid)
    result = None
    error = None
    try:
        if name not in TOOLS:
            raise Problem("未注册的工具")
        model, handler, _ = TOOLS[name]
        args = model.model_validate_json(raw)
        signature = name + args.model_dump_json()
        if signature in ctx.seen:
            raise Problem("请勿重复调用相同工具和参数，请使用已有结果")
        ctx.seen.add(signature)
        async with asyncio.timeout(ctx.settings.tool_timeout_seconds):
            result = await handler(ctx, args)
        result = clip(result, ctx.settings.max_tool_result_chars)
    except ValidationError:
        error = "工具参数校验失败，请检查类型和范围"
    except Problem as exc:
        error = str(exc)
    except (TimeoutError, httpx.TimeoutException):
        error = "工具调用超时"
    except Exception:
        error = "工具暂时不可用"
    finally:
        if result is None and not error:
            error = "工具调用已终止"
        ctx.db.execute(
            """UPDATE tool_calls SET status=?,duration_ms=?,result_summary=?,error_message=?
        WHERE id=?""",
            "failed" if error else "success",
            int(1000 * (monotonic() - start)),
            "" if error else clip(result, 320),
            error,
            eid,
        )
    return "工具错误：" + error if error else result
