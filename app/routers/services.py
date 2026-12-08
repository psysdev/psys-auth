import secrets
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.db.database import get_db
from app.db.models import Service 
from app.schemas.schemas import ServiceRegister, ServiceResponse
from app.service.security import (
    generate_service_secret,
    hash_service_secret, 
)

router = APIRouter(
    prefix="/services",
    tags=["Services"]
)

@router.post(
    "/register",
    response_model=ServiceResponse,
    status_code=201
    )
def register_service(
    payload:ServiceRegister,
    admin_secret: str = Header(..., alias="X-Admin-Secret"),
    db:Session = Depends(get_db)
):
    if not secrets.compare_digest(
        admin_secret,
        settings.admin_secret
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid admin secret"
        )
    existing = db.scalar(
        select(Service).where(
            Service.service_name == payload.service_name
        )
    )
    if existing:
        raise HTTPException(
            status_code = 409,
            detail = "Service already exists"
        )
    client_secret = generate_service_secret()

    service = Service(
        service_name = payload.service_name,
        service_secret_hash=hash_service_secret(client_secret)
    )

    db.add(service)

    try:
        db.commit()
        db.refresh(service)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Service Registration conflict"
        )
    return {
        "service_id":str(service.service_id),
        "service_name":service.service_name,
        "client_id":service.client_id,
        "client_secret":client_secret
    }
