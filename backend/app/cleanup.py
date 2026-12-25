"""Report or remove old attachments without deleting conversation history."""

import argparse
from datetime import UTC, datetime, timedelta

from .config import Settings
from .db import Database
from .tools.file_reader import safe_path


def prune(cfg, days, apply=False):
    if days < 1:
        raise ValueError("保留天数至少为 1")
    before = (datetime.now(UTC) - timedelta(days=days)).isoformat()
    db = Database(cfg.database_path)
    count = 0
    with db.connect() as conn:
        if apply:
            conn.execute("BEGIN IMMEDIATE")
        rows = conn.execute(
            """SELECT id,session_id,stored_name FROM files AS f
        WHERE created_at < ? AND NOT EXISTS
        (SELECT 1 FROM messages WHERE session_id=f.session_id AND status='running')""",
            (before,),
        ).fetchall()
        for row in rows:
            if apply:
                safe_path(cfg.upload_dir, row["session_id"], row["stored_name"]).unlink(
                    missing_ok=True
                )
                conn.execute("DELETE FROM files WHERE id=?", (row["id"],))
            count += 1
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    print(
        "已删除" if args.apply else "预计删除", prune(Settings(), args.days, args.apply), "个附件"
    )
