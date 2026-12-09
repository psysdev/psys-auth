from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr

class Settings(BaseSettings):
    database_url: str
    jwt_issuer: str = "psys-auth-service"
    auth_internal_api_key:SecretStr
    jwt_access_token_minutes: int = 25
    private_key_path:str = "keys/private.pem"
    public_key_path: str = "keys/public.pem"
    admin_secret: SecretStr
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )

settings = Settings()