from fastapi import APIRouter , HTTPException , Depends, Header
from app.schemas.schemas import InvitationCreate, InvitationResponse
from sqlalchemy.orm import Session
from app.db.database import get_db
from typing import Annotated
from app.core.config import settings
import hmac
import secrets
from app.service.auth import hash_invitation_code
from datetime import datetime , timedelta, timezone
from app.db.models import InvitationCode
router = APIRouter(
    prefix="/admin",
    tags=["Administration"],
)

@router.post("/invitations",response_model=InvitationResponse,status_code=201)
def create_invitation(
    payload:InvitationCreate,
    x_admin_secret:Annotated[
        str | None,
        Header(alias="X-Admin-Secret")
    ]=None,
    db: Session = Depends(get_db)
    ):
    expected_secret = (settings.admin_secret.get_secret_value())

    if not x_admin_secret or not hmac.compare_digest(
        x_admin_secret,
        expected_secret
    ):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized"
        )
    invitation_code = secrets.token_urlsafe(32)

    code_hash = hash_invitation_code(invitation_code)

    expires_at = (
        datetime.now(timezone.utc)
        + timedelta(days=payload.expires_in_days)
    )

    recipient_email = (str(payload.recipient_email).strip().lower() if payload.recipient_email else None)
    
    invitation = InvitationCode(
        code_hash = code_hash,
        recipient_email = recipient_email,
        expires_at = expires_at
    )

    try:
        
        db.add(invitation)
        db.commit()
        db.refresh(invitation)
    except Exception:
        db.rollback()
        raise
    except HTTPException:
        db.rollback()
        raise
    return {
        "invitation_id":str(invitation.id),
        "invitation_code":str(invitation_code),
        "recipient_email":str(recipient_email),
        "expires_at":invitation.expires_at
    }
