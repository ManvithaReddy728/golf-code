from __future__ import annotations

import secrets
import string

from sqlmodel import Session, select

from app.models import Contest


def generate_join_code(db: Session, length: int = 6) -> str:
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = "".join(secrets.choice(alphabet) for _ in range(length))
        exists = db.exec(select(Contest).where(Contest.join_code == code)).first()
        if not exists:
            return code

