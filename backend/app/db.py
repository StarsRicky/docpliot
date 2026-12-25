import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from uuid import uuid4


def uid():
    return uuid4().hex


def now():
    return datetime.now(UTC).isoformat()


SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS sessions(
 id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS session_list ON sessions(owner,updated_at);
CREATE TABLE IF NOT EXISTS messages(
 id TEXT PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions ON DELETE CASCADE,
 role TEXT NOT NULL, content TEXT NOT NULL, status TEXT NOT NULL,
 citations TEXT NOT NULL DEFAULT '[]', created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS history ON messages(session_id);
CREATE TABLE IF NOT EXISTS tool_calls(
 id TEXT PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions ON DELETE CASCADE,
 message_id TEXT NOT NULL REFERENCES messages ON DELETE CASCADE,
 tool_name TEXT NOT NULL, arguments_json TEXT NOT NULL, result_summary TEXT NOT NULL DEFAULT '',
 status TEXT NOT NULL, duration_ms INTEGER, error_message TEXT, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS timeline ON tool_calls(session_id);
CREATE TABLE IF NOT EXISTS files(
 id TEXT PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions ON DELETE CASCADE,
 original_name TEXT NOT NULL, stored_name TEXT UNIQUE NOT NULL, file_size INTEGER NOT NULL,
 mime_type TEXT NOT NULL, checksum TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS attachments ON files(session_id);
"""


class Database:
    def __init__(self, path):
        self.path = path

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path, timeout=2)) as conn, conn:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            yield conn

    def init(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.executescript(SCHEMA)
            conn.execute(
                "UPDATE messages SET status='error',content='服务已重启，请重新提问。' WHERE status='running'"
            )
            conn.execute(
                "UPDATE tool_calls SET status='failed',error_message='服务已重启' WHERE status IN ('running','waiting')"
            )

    def rows(self, sql, *args):
        with self.connect() as conn:
            return [dict(row) for row in conn.execute(sql, args)]

    def execute(self, sql, *args):
        with self.connect() as conn:
            conn.execute(sql, args)

    def messages(self, sid):
        items = self.rows("SELECT * FROM messages WHERE session_id=? ORDER BY rowid", sid)
        for item in items:
            item["citations"] = json.loads(item["citations"])
        return items

    def files(self, sid):
        return self.rows(
            "SELECT id, original_name, file_size, mime_type, created_at FROM files WHERE session_id=? ORDER BY rowid DESC",
            sid,
        )

    def begin(self, sid, question):
        mid = uid()
        title = " ".join(question.split())
        if len(title) > 32:
            title = title[:31] + "…"
        with self.connect() as conn:
            conn.execute(
                """UPDATE sessions SET updated_at=?, title=CASE WHEN NOT EXISTS
            (SELECT 1 FROM messages WHERE session_id=?) THEN ? ELSE title END WHERE id=?""",
                (now(), sid, title, sid),
            )
            conn.executemany(
                "INSERT INTO messages(id,session_id,role,content,status,created_at) VALUES(?,?,?,?,?,?)",
                [
                    (uid(), sid, "user", question, "done", now()),
                    (mid, sid, "assistant", "", "running", now()),
                ],
            )
        return mid

    def finish(self, mid, content, status, citations):
        with self.connect() as conn:
            conn.execute(
                "UPDATE messages SET content=?,status=?,citations=? WHERE id=?",
                (content, status, json.dumps(citations, ensure_ascii=False), mid),
            )
            conn.execute(
                "UPDATE tool_calls SET status='failed',error_message='任务已终止' WHERE message_id=? AND status IN ('running','waiting')",
                (mid,),
            )
