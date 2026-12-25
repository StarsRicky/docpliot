import json

import httpx
from pydantic import BaseModel, Field, ValidationError

from ..config import Problem, configured


class Source(BaseModel):
    document_id: str = Field(max_length=128)
    document_name: str = Field(min_length=1, max_length=256, pattern=r"^[^/\\]+$")
    page_number: int | None = Field(None, ge=1)
    paragraph_number: int | None = Field(None, ge=1)
    section: str | None = Field(None, max_length=256)


class Hit(BaseModel):
    chunk_id: str = Field(max_length=128)
    content: str = Field(min_length=1, max_length=32000)
    score: float = Field(allow_inf_nan=False)
    source: Source


class Results(BaseModel):
    results: list[Hit] = Field(max_length=10)


async def run(ctx, args):
    cfg = ctx.settings
    if not configured(cfg.rag_internal_token):
        raise Problem("尚未连接知宝团子知识库")
    token = cfg.rag_internal_token.get_secret_value()
    auth = f"Bearer {token}" if cfg.rag_auth_header == "Authorization" else token
    try:
        response = await ctx.client.post(
            cfg.rag_api_url,
            headers={cfg.rag_auth_header: auth},
            json={**args.model_dump(), "score_threshold": 0.25},
            timeout=cfg.tool_timeout_seconds,
        )
        response.raise_for_status()
        hits = Results.model_validate_json(response.content).results[: args.top_k]
    except httpx.TimeoutException:
        raise
    except (httpx.HTTPError, ValidationError) as exc:
        raise Problem("知宝团子检索不可用，请稍后再试") from exc

    # 只登记真正放入模型上下文的片段，截断时保留完整的来源元数据。
    output = []
    remaining = cfg.max_tool_result_chars
    for hit in hits:
        index = len(ctx.sources) + 1
        meta = {
            "index": index,
            **hit.source.model_dump(),
            "score": hit.score,
            "chunk_id": hit.chunk_id,
        }
        prefix = json.dumps(meta, ensure_ascii=False) + " "
        size = min(2000, remaining - len(prefix) - 1)
        if size < 1:
            break
        excerpt = hit.content[:size]
        ctx.sources.append({**meta, "excerpt": excerpt[:480]})
        output.append(prefix + excerpt)
        remaining -= len(output[-1]) + 1
    return "\n".join(output) or "没有可用的相关片段"
