import uuid
from fastapi import HTTPException , status
from app.schemas.schemas import UserRegister , UserResponse , UserLogin, TokenResponse
from sqlalchemy.orm import Session
from app.service.security import hash_password, verify_password
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select , update , func
from app.db.models import User , InvitationCode
from app.service.jwt import create_access_token

import hashlib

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

    code_hash = hash_invitation_code(
        payload.invitation_code
    )

    password_hash = hash_password(payload.password)

    try:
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
            invitation_id=invitation_id
        )

        db.add(user)

        db.commit()
        db.refresh(user)
        return {
        "user_id": str(user.user_id),
        "username": user.username,
        "email": user.email
        }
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


def login_user(payload: UserLogin, db : Session):
    user = db.scalar(
        select(User).where(
            User.email == str(payload.email).lower()
            )
    )
    if not user or not verify_password(payload.password, user.pass_hash):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    token = create_access_token(str(user.user_id),audience="psys-users")

    return {
        "access_token": token,
        "token_type": "bearer"
    }