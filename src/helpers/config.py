# app settings management
from pydantic_settings import BaseSettings
from pathlib import Path
from typing import List


BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    APP_NAME: str
    APP_VERSION: str
    OPENAI_API_KEY: str

    FILE_ALLOWED_TYPE: List[str] = ['text/plain', 'application/pdf']
    FILE_MAX_SIZE_MB: int = 10
    FILE_STORAGE_CHUNK_SIZE: int  # 512 KB

    MONGO_URI: str
    MONGO_DATABASE: str

    model_config = {
        "env_file": BASE_DIR / ".env",
        "env_file_encoding": "utf-8",
    }

def get_settings():
    return Settings()