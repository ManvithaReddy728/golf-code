from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Query, WebSocket
from jose import JWTError
from sqlmodel import Session, select

from app.core.db import engine
from app.core.security import decode_token
from app.models import ContestParticipant, Language, User
from app.services.ws_hub import hub

router = APIRouter(tags=["ws"])


@router.websocket("/ws")
async def websocket_endpoint(
    ws: WebSocket,
    token: str = Query(...),
    contest_id: str = Query(...),
    language: str | None = Query(None),
):
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if not user_id:
            await ws.close(code=4401)
            return
    except JWTError:
        await ws.close(code=4401)
        return

    cid = UUID(contest_id)
    lang = Language(language) if language else None

    with Session(engine) as db:
        user = db.exec(select(User).where(User.id == user_id)).first()
        if not user:
            await ws.close(code=4401)
            return
        if not db.get(ContestParticipant, (cid, user.id)):
            await ws.close(code=4403)
            return

    await hub.start()
    conn = await hub.connect(ws, cid, lang)
    await hub.send_snapshot(cid, None)

    try:
        while True:
            _ = await ws.receive_text()
            # ignore client messages in prototype
    except Exception:
        await hub.disconnect(conn)

