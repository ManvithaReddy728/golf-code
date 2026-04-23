from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import WebSocket
from sqlmodel import Session

from app.core.db import engine
from app.models import Contest, Language
from app.services.leaderboard import compute_leaderboard


@dataclass
class ClientConn:
    ws: WebSocket
    contest_id: UUID
    language: Language | None
    conn_id: int


class WebSocketHub:
    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._clients: dict[UUID, dict[int, ClientConn]] = defaultdict(dict)
        self._leaderboard_queue: "asyncio.Queue[UUID]" = asyncio.Queue()
        self._started = False
        self._next_conn_id = 1

    async def start(self) -> None:
        if self._started:
            return
        self._started = True
        asyncio.create_task(self._leaderboard_worker())
        asyncio.create_task(self._timer_worker())

    async def connect(self, ws: WebSocket, contest_id: UUID, language: Language | None) -> ClientConn:
        await ws.accept()
        async with self._lock:
            cid = self._next_conn_id
            self._next_conn_id += 1
            conn = ClientConn(ws=ws, contest_id=contest_id, language=language, conn_id=cid)
            self._clients[contest_id][cid] = conn
        return conn

    async def disconnect(self, conn: ClientConn) -> None:
        async with self._lock:
            self._clients[conn.contest_id].pop(conn.conn_id, None)
            if not self._clients[conn.contest_id]:
                self._clients.pop(conn.contest_id, None)

    def enqueue_leaderboard_broadcast(self, contest_id: UUID) -> None:
        try:
            self._leaderboard_queue.put_nowait(contest_id)
        except Exception:
            pass

    async def _broadcast(self, contest_id: UUID, msg: dict[str, Any]) -> None:
        async with self._lock:
            clients = list(self._clients.get(contest_id, {}).values())
        dead: list[ClientConn] = []
        data = json.dumps(msg, default=str)
        for c in clients:
            try:
                await c.ws.send_text(data)
            except Exception:
                dead.append(c)
        for c in dead:
            await self.disconnect(c)

    async def send_snapshot(self, contest_id: UUID, language: Language | None) -> None:
        with Session(engine) as db:
            rows = compute_leaderboard(db, contest_id, language=language)
        msg = {
            "type": "leaderboard",
            "contest_id": str(contest_id),
            "language": language.value if language else None,
            "rows": [
                {
                    "user_id": str(r["user_id"]),
                    "username": r["username"],
                    "solved": r["solved"],
                    "total_bytes": r["total_bytes"],
                    "per_problem_bytes": {str(k): v for k, v in r["per_problem_bytes"].items()},
                }
                for r in rows
            ],
        }
        await self._broadcast(contest_id, msg)

    async def _leaderboard_worker(self) -> None:
        while True:
            contest_id = await self._leaderboard_queue.get()
            # broadcast both overall and each language so UI can filter instantly
            await self.send_snapshot(contest_id, None)
            for lang in [Language.python, Language.javascript, Language.c]:
                await self.send_snapshot(contest_id, lang)

    async def _timer_worker(self) -> None:
        while True:
            await asyncio.sleep(5)
            now = datetime.now(timezone.utc)
            # push timer snapshots for contests that have connected clients
            async with self._lock:
                contest_ids = list(self._clients.keys())
            with Session(engine) as db:
                for cid in contest_ids:
                    contest = db.get(Contest, cid)
                    if not contest:
                        continue
                    starts_at = contest.starts_at.replace(tzinfo=timezone.utc) if contest.starts_at else None
                    ends_at_ms = (
                        int((starts_at.timestamp() + contest.duration_seconds) * 1000) if starts_at else None
                    )
                    msg = {
                        "type": "timer",
                        "server_now_ms": int(now.timestamp() * 1000),
                        "starts_at_ms": int(starts_at.timestamp() * 1000) if starts_at else None,
                        "ends_at_ms": ends_at_ms,
                    }
                    await self._broadcast(cid, msg)


hub = WebSocketHub()

