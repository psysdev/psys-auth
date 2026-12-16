
from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from typing import Annotated

from app.schemas.schemas import (
    UserRegister,
    UserResponse,
    UserLogin,
    TokenResponse,
    RegistrationResponse,
    VerifyEmailRequest,
    EmailAddressRequest,
    PasswordResetRequest,
    MessageResponse
)

from app.service.auth import (
    register_user,
    login_user,
    verify_email,
    resend_verification,
    forgot_password,
    reset_password
)

from app.db.database import get_db
from app.db.models import User
from app.dependencies.dependencies import (
    get_current_user_id,
    require_consumer
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
    dependencies=[Depends(require_consumer)]
)

@router.post(
    "/register",
    response_model=RegistrationResponse,
    status_code=status.HTTP_201_CREATED
)
def reg_usr(
    payload: UserRegister,
    db: Session = Depends(get_db)
):
    return register_user(payload, db)

@router.post(
    "/login",
    response_model=TokenResponse
)
def lgn_usr(
    payload: UserLogin,
    db: Session = Depends(get_db)
):
    return login_user(payload, db)

@router.post(
    "/verify-email",
    response_model=MessageResponse
)
def verify_email_endpoint(
    payload: VerifyEmailRequest,
    db: Session = Depends(get_db)
):
    return verify_email(payload.token, db)

@router.post(
    "/resend-verification",
    response_model=MessageResponse
)
def resend_verification_endpoint(
    payload: EmailAddressRequest,
    db: Session = Depends(get_db)
):
    return resend_verification(str(payload.email), db)

@router.post(
    "/forgot-password",
    response_model=MessageResponse
)
def forgot_password_endpoint(
    payload: EmailAddressRequest,
    db: Session = Depends(get_db)
):
    return forgot_password(str(payload.email), db)


@router.post(
    "/reset-password",
    response_model=MessageResponse
)
def reset_password_endpoint(
    payload: PasswordResetRequest,
    db: Session = Depends(get_db)
):
    return reset_password(payload, db)

@router.get("/me")
def get_me(
    user_id: Annotated[str, Depends(get_current_user_id)],
    db: Session = Depends(get_db)
):
    user = db.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return {
        "user_id": str(user.user_id),
        "username": str(user.username),
        "email": str(user.email)
    }
