import uuid
from fastapi import HTTPException , status
from app.schemas.schemas import UserRegister , UserResponse , UserLogin, TokenResponse, PasswordResetRequest
from sqlalchemy.orm import Session
from app.service.security import hash_password, verify_password
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select , update , func, or_
from app.db.models import User , InvitationCode , UserActionToken
from app.service.jwt import create_access_token

import hashlib
import logging
from datetime import timedelta

from app.service.action_tokens import (
    issue_action_token,
    consume_raw_token
)
from app.service.email import (
    send_verification_email,
    send_password_reset_email,
    EmailDeliveryError
)

logger = logging.getLogger(__name__)

VERIFICATION_TTL = timedelta(hours=24)
RESET_TTL = timedelta(minutes=30)
EMAIL_COOLDOWN = timedelta(seconds=60)

def hash_invitation_code(code:str)->str:
    return hashlib.sha256(
        code.encode("utf-8")
    ).hexdigest()

def register_user(payload: UserRegister, db : Session):

    normalized_email = str(payload.email).strip().lower()

    existing_user = db.scalar(
        select(User).where(
            (User.email==normalized_email) |
            (User.username==payload.username)       
        )
    )
    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Username or email already exists"
        )

    password_hash = hash_password(payload.password)

    try:
        code_hash = hash_invitation_code(
            payload.invitation_code
        )
        stmt = (
            update(InvitationCode).where(
                InvitationCode.code_hash == code_hash,
                InvitationCode.used_at.is_(None),
                InvitationCode.revoked_at.is_(None),
                InvitationCode.expires_at > func.now(),
                InvitationCode.recipient_email.is_(None) | (InvitationCode.recipient_email == normalized_email)
            ).values(
                used_at=func.now()
            ).returning(InvitationCode.id)
        )
        
        invitation_id = db.execute(stmt).scalar_one_or_none()

        if invitation_id is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid or expired invitation code"
            )

        user = User(
            user_id=uuid.uuid4(),
            username=payload.username,
            email=normalized_email,
            pass_hash=password_hash,
            registration_source="invite",
            invitation_id=invitation_id,
            is_verified=False
        )

        db.add(user)

        verification_token = issue_action_token(
            db,
            user.user_id,
            "email_verification",
            VERIFICATION_TTL
        )

        db.commit()

        db.refresh(user)
    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Username or email already exists"
        )
    except Exception:
        db.rollback()
        raise
    try:
        send_verification_email(
            user.email,
            verification_token
        )
    except EmailDeliveryError:
        logger.warning(
            "Verification email failed for user_id=%s",
            user.user_id
        )
    return {
        "user_id": str(user.user_id),
        "username": user.username,
        "email": user.email,
        "message":(
            "Account created. Check your email for verification."
            "Request another verification email if it does not arrive."
        )
        }

def login_user(payload: UserLogin, db : Session):
    normalized_email = str(payload.email).strip().lower()

    user = db.scalar(
        select(User).where(
            User.email == normalized_email
            )
    )
    if not user or not verify_password(payload.password, user.pass_hash):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    if not user.is_verified:
        raise HTTPException(
            status_code=403,
            detail="Email verification required"
        )

    token = create_access_token(str(user.user_id),audience="psys-users")

    return {
        "access_token": token,
        "token_type": "bearer"
    }

def verify_email(token:str , db: Session):
    try:
        user_id= consume_action_token(
            db,
            token,
            "email_verification"
        )
        if user_id is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid,expired or already used token"
            )

        db.execute(
            update(User).where(User.user_id==user_id).values(is_verified==True,verified_at=func.now())
        )
        db.commit()
        return{"message":"Email successfully verified"}
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise

def resend_verification(email:str,db:Session):
    generic_response = {
        "message" : (
            "If the account exists and needs verification, "
            "a verification email will be sent."
        )
    }

    normalized_email = email.strip().lower()

    user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if not user or user.is_verified:
        return generic_response

    recent_token = db.scalar(
        select(UserActionToken.id).where(
            UserActionToken.user_id == user.user_id,
            UserActionToken.purpose == "email_verification",
            UserActionToken.used_at.is_(None),
            UserActionToken.created_at > func.now() - EMAIL_COOLDOWN
        ).limit(1)
    )
    if recent_token:
        return generic_response
    
    try:
        token = issue_action_token(
            db,
            user.user_id,
            "email_verification",
            VERIFICATION_TTL
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    
def forgot_password(email: str, db: Session):

    generic_response = {
        "message": (
            "If an account exists for this email, "
            "password reset instructions will be sent."
        )
    }

    normalized_email = email.strip().lower()

    user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if not user:
        return generic_response

    recent_token = db.scalar(
        select(UserActionToken.id)
        .where(
            UserActionToken.user_id == user.user_id,
            UserActionToken.purpose == "password_reset",
            UserActionToken.used_at.is_(None),
            UserActionToken.created_at
            > func.now() - EMAIL_COOLDOWN
        )
        .limit(1)
    )

    if recent_token:
        return generic_response

    try:
        token = issue_action_token(
            db,
            user.user_id,
            "password_reset",
            RESET_TTL
        )

        db.commit()

    except Exception:
        db.rollback()
        raise

    try:
        send_password_reset_email(user.email, token)
    except EmailDeliveryError:
        logger.warning(
            "Password reset email failed for user_id=%s",
            user.user_id
        )

    return generic_response


def reset_password(payload: PasswordResetRequest, db: Session):

    new_password_hash = hash_password(payload.new_password)

    try:
        user_id = consume_action_token(
            db,
            payload.token,
            "password_reset"
        )

        if user_id is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid, expired or already used token"
            )

        db.execute(
            update(User)
            .where(User.user_id == user_id)
            .values(pass_hash=new_password_hash)
        )

        # Invalidate any remaining password-reset tokens.
        db.execute(
            update(UserActionToken)
            .where(
                UserActionToken.user_id == user_id,
                UserActionToken.purpose == "password_reset",
                UserActionToken.used_at.is_(None)
            )
            .values(used_at=func.now())
        )

        db.commit()

        return {"message": "Password successfully reset"}

    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise
