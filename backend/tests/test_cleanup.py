from app.cleanup import prune
from app.config import Settings
from app.db import Database, now, uid
from app.tools.file_reader import safe_path


def test_prune_ignores_active_and_recent(tmp_path):
    cfg = Settings(
        _env_file=None, database_path=tmp_path / "data.db", upload_dir=tmp_path / "files"
    )
    db = Database(cfg.database_path)
    db.init()
    paths = []
    for index in range(3):
        sid, stored = uid(), uid()
        path = safe_path(cfg.upload_dir, sid, stored)
        path.parent.mkdir(parents=True)
        path.write_text("test")
        paths.append(path)
        db.execute("INSERT INTO sessions VALUES (?,?,?,?,?)", sid, "owner", "test", now(), now())
        db.execute(
            "INSERT INTO files VALUES(?,?,?,?,?,?,?,?)",
            uid(),
            sid,
            "test.md",
            stored,
            4,
            "text/plain",
            "sum",
            now() if index == 0 else "2001-01-01",
        )
        if index == 2:
            db.begin(sid, "test")
    assert prune(cfg, 7) == 1 and all(p.exists() for p in paths)
    assert prune(cfg, 7, True) == 1
    assert [p.exists() for p in paths] == [True, False, True]
    assert len(db.rows("SELECT id FROM files")) == 2
