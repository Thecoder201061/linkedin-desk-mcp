"""Schema upgrades and opt-in encrypted SQLite snapshots for small local desks."""

import os
import sqlite3
import tempfile
from contextlib import closing, contextmanager
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from filelock import FileLock

SCHEMA = """
CREATE TABLE IF NOT EXISTS drafts(id INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT,body TEXT,rev INTEGER);
CREATE TABLE IF NOT EXISTS jobs(job_id TEXT PRIMARY KEY,title TEXT,stage TEXT,follow_up TEXT);
CREATE TABLE IF NOT EXISTS prefs(name TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS contacts(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,company TEXT,need TEXT,stage TEXT,due TEXT,UNIQUE(name,company));
CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY AUTOINCREMENT,contact INTEGER REFERENCES contacts(id) ON DELETE CASCADE,day TEXT,note TEXT);
CREATE TABLE IF NOT EXISTS calendar(id INTEGER PRIMARY KEY AUTOINCREMENT,draft INTEGER REFERENCES drafts(id) ON DELETE CASCADE,day TEXT,channel TEXT,status TEXT,UNIQUE(draft,day,channel));
CREATE TABLE IF NOT EXISTS metrics(day TEXT,label TEXT,channel TEXT,impressions INTEGER,reactions INTEGER,comments INTEGER,reposts INTEGER,PRIMARY KEY(day,label,channel));
PRAGMA user_version=2;
"""


@contextmanager
def connect(root: Path):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    plain, sealed = root / "desk.db", root / "desk.enc"
    with FileLock(str(root / "desk.lock"), timeout=10):
        key = os.getenv("DESK_KEY")
        if sealed.exists() and not key:
            raise ValueError("Encrypted desk requires DESK_KEY.")
        if key and plain.exists():
            raise ValueError(
                "Select a new DESK_HOME for encrypted storage. Existing desk.db was left unchanged."
            )
        cipher = Fernet(key) if key else None
        with closing(sqlite3.connect(":memory:" if cipher else plain)) as db:
            db.row_factory = sqlite3.Row
            if cipher and sealed.exists():
                try:
                    db.deserialize(cipher.decrypt(sealed.read_bytes()))
                except InvalidToken:
                    raise ValueError(
                        "Cannot unlock desk. Check DESK_KEY and file integrity."
                    ) from None
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA temp_store=MEMORY")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version > 2:
                raise ValueError("Newer desk format. Upgrade the server.")
            if version < 2:
                db.executescript("BEGIN IMMEDIATE;" + SCHEMA + "COMMIT;")
            with db:
                yield db
            if cipher and (version < 2 or db.total_changes):
                payload = cipher.encrypt(db.serialize())
                with tempfile.NamedTemporaryFile(dir=root, delete=False) as temp:
                    temp.write(payload)
                    temp.flush()
                    os.fsync(temp.fileno())
                os.replace(temp.name, sealed)
