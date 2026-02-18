from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "OspreyAI EDI Platform"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"

    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "osprey_user"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = "osprey"
    DATABASE_URL: Optional[str] = None

    VM_HOST: str = "192.168.1.168"
    VM_PORT: int = 8080

    SECRET_KEY: str = "your-secret-key-here"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    ALGORITHM: str = "HS256"

    CUSTOMER_API_BASE_URL: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
