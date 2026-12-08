from pwdlib import PasswordHash

from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt

from app.core.config import settings

import secrets

password_hash = PasswordHash.recommended()

def hash_password(password:str) -> str:
    return password_hash.hash(password)

def verify_password(password:str,hashed:str)->bool:
    return password_hash.verify(password,hashed)

def generate_service_secret() -> str:
    return secrets.token_urlsafe(32)

def hash_service_secret(secret: str) -> str:
    return password_hash.hash(secret)

def verify_service_secret(secret: str, hashed:str) -> bool:
    return password_hash.verify(secret,hashed)