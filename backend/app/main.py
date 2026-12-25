import hashlib
import re
import secrets
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from ipaddress import ip_address
from time import monotonic
from typing import Annotated
from urllib.parse import urljoin

import httpx
from fastapi import Depends, FastAPI, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .agent.loop import respond
from .agent.schemas import Message
from .agent.tool_registry import Context
from .config import Problem, Settings, configured
from .db import Database, now, uid
from .tools.file_reader import safe_path


def failure(text, status):
    return JSONResponse({"detail": text}, status_code=status)


def create_app(cfg=None, transport=None):
    cfg = cfg or Settings()
    db = Database(cfg.database_path)
    origins = {cfg.cors_origin}
    if cfg.app_env == "development":
        origins.update(
            f"http://{host}:{port}"
            for host in ("127.0.0.1", "localhost")
            for port in (5173, 5174, 4173)
        )
    busy = set()
    requests = defaultdict(deque)
    max_bytes = cfg.max_upload_mb * 1024**2

    @asynccontextmanager
    async def lifespan(app):
        db.init()
        cfg.upload_dir.mkdir(parents=True, exist_ok=True)
        async with httpx.AsyncClient(transport=transport, trust_env=False) as client:
            app.state.client = client
            yield

    app = FastAPI(
        title="纸间向导", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None
    )
    app.state.db = db

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return failure("请求格式有误，请检查输入和长度", 422)

    @app.exception_handler(Problem)
    async def problem(request, exc):
        return failure(str(exc), exc.status)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if request.url.path == "/api/health":
            return await call_next(request)
        if request.method in ("POST", "DELETE"):
            origin = request.headers.get("origin")
            if origin and origin not in origins:
                return failure("请求来源不受信任", 403)
            if request.method == "POST" and request.url.path != "/api/sessions":
                size = request.headers.get("content-length", "")
                if not size.isdigit() or len(size) > 10:
                    return failure("请提供请求大小", 411)
                limit = max_bytes + 16384 if request.url.path.endswith("/files") else 32768
                if int(size) > limit:
                    return failure("请求或文件过大", 413)
        stamp = monotonic()
        ip = request.client.host if request.client else "local"
        # Only Caddy is exposed in production. It overwrites this header on every request.
        if cfg.app_env == "production" and "x-docpilot-client" in request.headers:
            try:
                ip = str(ip_address(request.headers["x-docpilot-client"]))
            except ValueError:
                return failure("请求地址无效", 400)
        if len(requests) > 2048:
            for key in list(requests):
                if not requests[key] or requests[key][-1] < stamp - 60:
                    del requests[key]
        bucket = requests[ip]
        while bucket and bucket[0] < stamp - 60:
            bucket.popleft()
        if len(bucket) >= cfg.rate_limit:
            return failure("请求过于频繁，请稍后重试", 429)
        bucket.append(stamp)
        token = request.cookies.get("docpilot_id", "")
        fresh = not re.fullmatch("[A-Za-z0-9_-]{43}", token)
        if fresh:
            token = secrets.token_urlsafe(32)
        request.state.owner = hashlib.sha256(token.encode()).hexdigest()
        try:
            response = await call_next(request)
        except Exception:
            return failure("服务暂时不可用，请稍后再试", 500)
        if fresh:
            response.set_cookie(
                "docpilot_id",
                token,
                httponly=True,
                secure=cfg.app_env == "production",
                samesite="lax",
                max_age=30 * 86400,
            )
        response.headers["Cache-Control"] = "no-store"
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.get("/api/health")
    async def health():
        return {
            "status": "alive",
            "mode": "demo" if cfg.demo else "deepseek",
            "max_upload_mb": cfg.max_upload_mb,
        }

    @app.get("/api/ready")
    async def ready():
        try:
            db.rows("SELECT id FROM sessions LIMIT 1")
            database = True
        except Exception:
            database = False
        rag = False
        if configured(cfg.rag_internal_token):
            try:
                result = await app.state.client.get(
                    urljoin(cfg.rag_api_url, "/api/ready"), timeout=3
                )
                rag = result.is_success and result.json().get("status") == "ready"
            except (httpx.HTTPError, ValueError, AttributeError):
                pass
        model = configured(cfg.deepseek_api_key)
        ok = database and model and rag
        return JSONResponse(
            {
                "status": "ready" if ok else "degraded",
                "database": database,
                "model_configured": model,
                "rag": rag,
            },
            status_code=200 if ok else 503,
        )

    async def session(sid: str, request: Request):
        rows = db.rows(
            "SELECT id,title,created_at,updated_at FROM sessions WHERE id=? AND owner=?",
            sid,
            request.state.owner,
        )
        if not rows:
            raise Problem("对话不存在或已删除", 404)
        return rows[0]

    async def writable(record: Annotated[dict, Depends(session)]):
        if record["id"] in busy:
            raise Problem("回答生成中，请稍后操作", 409)
        return record

    @app.post("/api/sessions", status_code=201)
    async def create(request: Request):
        sid = uid()
        db.execute(
            "INSERT INTO sessions VALUES(?,?,?,?,?)",
            sid,
            request.state.owner,
            "新对话",
            now(),
            now(),
        )
        return await session(sid, request)

    @app.get("/api/sessions")
    async def sessions(request: Request):
        return db.rows(
            "SELECT id,title,created_at,updated_at FROM sessions WHERE owner=? ORDER BY updated_at DESC",
            request.state.owner,
        )

    def calls(sid):
        return db.rows("SELECT * FROM tool_calls WHERE session_id=? ORDER BY rowid", sid)

    @app.get("/api/sessions/{sid}")
    async def detail(sid: str, record: Annotated[dict, Depends(session)]):
        return {
            **record,
            "messages": db.messages(sid),
            "tool_calls": calls(sid),
            "files": db.files(sid),
        }

    @app.delete("/api/sessions/{sid}", status_code=204)
    async def delete(sid: str, record: Annotated[dict, Depends(writable)]):
        for row in db.rows("SELECT stored_name FROM files WHERE session_id=?", sid):
            safe_path(cfg.upload_dir, sid, row["stored_name"]).unlink(missing_ok=True)
        db.execute("DELETE FROM sessions WHERE id=?", sid)
        directory = cfg.upload_dir / sid
        if directory.is_dir() and not directory.is_symlink():
            directory.rmdir()

    @app.get("/api/sessions/{sid}/messages")
    async def messages(sid: str, record: Annotated[dict, Depends(session)]):
        return db.messages(sid)

    @app.get("/api/sessions/{sid}/tool-calls")
    async def timeline(sid: str, record: Annotated[dict, Depends(session)]):
        return calls(sid)

    @app.post("/api/sessions/{sid}/messages")
    async def send(
        sid: str, body: Message, request: Request, record: Annotated[dict, Depends(writable)]
    ):
        if len(busy) >= 4:
            raise Problem("当前任务较多，请稍后重试", 429)
        busy.add(sid)
        try:
            mid = db.begin(sid, body.content)
            ctx = Context(cfg, db, app.state.client, sid, mid)
            await respond(ctx, body.content)
            return await detail(sid, record=await session(sid, request))
        finally:
            busy.discard(sid)

    @app.get("/api/sessions/{sid}/files")
    async def files(sid: str, record: Annotated[dict, Depends(session)]):
        return db.files(sid)

    @app.post("/api/sessions/{sid}/files", status_code=201)
    async def upload(sid: str, file: UploadFile, record: Annotated[dict, Depends(writable)]):
        name = file.filename or ""
        if not re.fullmatch(r"[^/\\:\x00-\x1f]{1,120}\.(?:txt|md)", name, re.I) or ".." in name:
            raise Problem("请选择文件名有效的 .txt 或 .md 文件")
        if file.content_type not in (
            "text/markdown",
            "text/plain",
            "text/x-markdown",
            "application/octet-stream",
            None,
        ):
            raise Problem("文件类型不支持")
        data = await file.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise Problem(f"单个文件不能超过 {cfg.max_upload_mb} MB", 413)
        try:
            if b"\0" in data or not data.decode("utf-8-sig").strip():
                raise Problem("仅接受非空 UTF-8 文本文件")
        except UnicodeError as exc:
            raise Problem("请选择 UTF-8 编码的文本文件") from exc
        if len(db.files(sid)) >= 8:
            raise Problem("每个对话最多上传 8 个文件")
        fid, stored = uid(), uid()
        path = safe_path(cfg.upload_dir, sid, stored)
        path.parent.mkdir(exist_ok=True)
        try:
            path.write_bytes(data)
            db.execute(
                "INSERT INTO files VALUES(?,?,?,?,?,?,?,?)",
                fid,
                sid,
                name,
                stored,
                len(data),
                file.content_type or "text/plain",
                hashlib.sha256(data).hexdigest(),
                now(),
            )
        except Exception:
            path.unlink(missing_ok=True)
            raise
        return db.files(sid)[0]

    @app.delete("/api/sessions/{sid}/files/{fid}", status_code=204)
    async def remove(sid: str, fid: str, record: Annotated[dict, Depends(writable)]):
        rows = db.rows("SELECT stored_name FROM files WHERE session_id=? AND id=?", sid, fid)
        if not rows:
            raise Problem("文件不存在", 404)
        safe_path(cfg.upload_dir, sid, rows[0]["stored_name"]).unlink(missing_ok=True)
        db.execute("DELETE FROM files WHERE id=? AND session_id=?", fid, sid)

    return app


app = create_app()
