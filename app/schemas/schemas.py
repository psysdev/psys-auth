from pydantic import BaseModel, EmailStr, Field

from datetime import datetime

class InvitationCreate(BaseModel):
    recipient_email: EmailStr | None = None
    expires_in_days: int = Field(
        default=7,
        ge=1,
        le=30
    )

class InvitationResponse(BaseModel):
    invitation_id: str
    invitation_code: str
    recipient_email: EmailStr | None = None
    expires_at: datetime

class UserRegister(BaseModel):
    username: str = Field(min_length=3,max_length=50)
    email: EmailStr
    password: str = Field(min_length=8,max_length=128)
    invitation_code: str = Field(min_length=32,max_length=128)

class UserResponse(BaseModel):
    user_id: str
    username: str
    email: EmailStr

    model_config = {"from_attributes":True}

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class ServiceRegister(BaseModel):
    service_name: str = Field(min_length=3,max_length=100)

class ServiceResponse(BaseModel):
    service_id: str
    service_name: str
    client_id: str
    client_secret: str

class RegistrationResponse(BaseModel):
    user_id: str
    username: str
    email: EmailStr
    message: str

class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=32,max_length=128)

class EmailAddressRequest(BaseModel):
    email: EmailStr

class PasswordResetRequest(BaseModel):
    token: str = Field(min_length=32,max_length=128)
    new_password: str = Field(min_length=8,max_length=128)

class MessageResponse(BaseModel):
    message: str