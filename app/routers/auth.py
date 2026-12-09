from fastapi import APIRouter, Depends, status, HTTPException
from app.schemas.schemas import UserRegister , UserResponse , UserLogin, TokenResponse
from app.service.auth import register_user, login_user
from sqlalchemy.orm import Session
from app.db.database import get_db
from sqlalchemy import select , update, func
from app.db.models import User, InvitationCode
from app.dependencies.dependencies import get_current_user_id, require_consumer
from typing import Annotated
import uuid
router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
    dependencies=[Depends(require_consumer)]
)

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def reg_usr(payload: UserRegister, db:Session = Depends(get_db)):
    return register_user(payload,db)

@router.post(
    "/login",
    response_model=TokenResponse)
def lgn_usr(payload:UserLogin,db:Session  = Depends(get_db)):
    return login_user(payload,db)

@router.get("/me")
def get_me(
    user_id:Annotated[str,Depends(get_current_user_id)],
    db:Session = Depends(get_db)
):
    user = db.get(User,user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )
    
    return{
        "user_id":str(user.user_id),
        "username":str(user.username),
        "email":str(user.email)
    }