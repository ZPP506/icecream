import time
from pathlib import Path
import aiosqlite


class SessionStore:
    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._db: aiosqlite.Connection | None = None

    async def init(self) -> None:
        Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        self._db = await aiosqlite.connect(self._db_path)
        self._db.row_factory = aiosqlite.Row
        schema = (Path(__file__).parent / "schema.sql").read_text()
        await self._db.executescript(schema)
        await self._db.commit()

    async def close(self) -> None:
        if self._db:
            await self._db.close()

    async def create_session(self, session_id: str) -> dict | None:
        now = int(time.time())
        await self._db.execute(
            "INSERT OR IGNORE INTO sessions (session_id, created_at, updated_at) VALUES (?, ?, ?)",
            (session_id, now, now),
        )
        await self._db.commit()
        return await self.get_session(session_id)

    async def get_session(self, session_id: str) -> dict | None:
        async with self._db.execute(
            "SELECT * FROM sessions WHERE session_id = ?", (session_id,)
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def create_run(
        self,
        run_id: str,
        session_id: str,
        idempotency_key: str | None = None,
    ) -> dict:
        now = int(time.time())
        await self._db.execute(
            "INSERT INTO runs (run_id, session_id, idempotency_key, created_at) VALUES (?, ?, ?, ?)",
            (run_id, session_id, idempotency_key, now),
        )
        await self._db.commit()
        return await self.get_run(run_id)

    async def get_run(self, run_id: str) -> dict | None:
        async with self._db.execute(
            "SELECT * FROM runs WHERE run_id = ?", (run_id,)
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def get_run_by_idempotency_key(self, key: str) -> dict | None:
        async with self._db.execute(
            "SELECT * FROM runs WHERE idempotency_key = ?", (key,)
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def update_run(self, run_id: str, **kwargs) -> None:
        now = int(time.time())
        allowed = {"status", "error", "started_at", "ended_at"}
        updates = {k: v for k, v in kwargs.items() if k in allowed}
        if updates.get("status") == "running":
            updates.setdefault("started_at", now)
        if updates.get("status") in ("done", "error"):
            updates.setdefault("ended_at", now)
        if not updates:
            return
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        await self._db.execute(
            f"UPDATE runs SET {set_clause} WHERE run_id = ?",
            (*updates.values(), run_id),
        )
        await self._db.commit()

    async def save_message(
        self, session_id: str, run_id: str, role: str, content: str
    ) -> None:
        now = int(time.time())
        await self._db.execute(
            "INSERT INTO messages (session_id, run_id, role, content, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (session_id, run_id, role, content, now),
        )
        await self._db.commit()

    async def get_messages(self, session_id: str) -> list[dict]:
        async with self._db.execute(
            "SELECT * FROM messages WHERE session_id = ? ORDER BY created_at ASC, id ASC",
            (session_id,),
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]
