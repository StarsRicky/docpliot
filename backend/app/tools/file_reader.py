import asyncio
import re
from itertools import islice

from ..config import Problem


def safe_path(root, sid, name):
    if not re.fullmatch("[a-f0-9]{32}", sid) or not re.fullmatch("[a-f0-9]{32}", name):
        raise Problem("文件路径无效")
    directory = root.resolve() / sid
    path = directory / name
    if directory.resolve() != directory or path.is_symlink() or path.resolve().parent != directory:
        raise Problem("文件路径无效")
    return path


def read(ctx, args):
    if not 0 <= args.end_line - args.start_line < 200:
        raise Problem("行号范围无效，每次最多读取 200 行")
    rows = ctx.db.rows(
        "SELECT stored_name FROM files WHERE session_id=? AND id=?", ctx.sid, args.file_id
    )
    if not rows:
        raise Problem("当前对话中找不到文件")
    path = safe_path(ctx.settings.upload_dir, ctx.sid, rows[0]["stored_name"])
    try:
        if path.stat().st_size > ctx.settings.max_upload_mb * 1024**2:
            raise Problem("文件过大")
        with path.open(encoding="utf-8-sig") as stream:
            lines = []
            remaining = ctx.settings.max_tool_result_chars
            for line in islice(stream, args.start_line - 1, args.end_line):
                lines.append(line[: remaining + 1])
                remaining -= len(line)
                if remaining < 0:
                    break
            return "".join(lines) or "指定范围没有内容"
    except (OSError, UnicodeError) as exc:
        raise Problem("文件不存在或无法读取") from exc


async def run(ctx, args):
    return await asyncio.to_thread(read, ctx, args)
