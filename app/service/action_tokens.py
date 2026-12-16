import hashlib
import uuid
from datetime import timedelta
from sqlalchemy.orm import Session
from sqlalchemy import update, func
from app.db.models import UserActionToken
import secrets
def hash_action_token(token:str)->str:
    return hashlib.sha256(token.encode("utf-8").hexdigest())

def issue_action_token(
    db: Session,
    user_id: uuid.UUID,
    purpose:str,
    expires_in: timedelta
)->str:
    db.execute(
        update(UserActionToken).where(
            UserActionToken.user_id==user_id,
            UserActionToken.purpose == purpose,
            UserActionToken.used_at.is_(None)
        ).values(used_at=func.now())
    )
    raw_token=secrets.token_urlsafe(32)
    token_record=UserActionToken(
        user_id=user_id,
        purpose=purpose,
        token_hash=hash_action_token(raw_token),
        expires_at=func.now()+expires_in
    )
    db.add(token_record)
    return raw_token

def consume_raw_token(
    db:Session,
    raw_token:str,
    purpose:str
):
    stmt=(
        update(UserActionToken).where(
            UserActionToken.token_hash==hash_action_token(raw_token),
            UserActionToken.purpose == purpose,
            UserActionToken.used_at.is_(None),
            UserActionToken.expires_at>func.now()
        ).values(used_at=func.now()).returning((UserActionToken.user_id))
    )
    return db.execute(stmt).scalar_one_or_none()