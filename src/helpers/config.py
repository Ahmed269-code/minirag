# app settings management
from pydantic_settings import BaseSettings
from pathlib import Path
from typing import List, Literal  


BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    # --- App Info ---
    APP_NAME: str
    APP_VERSION: str

    # --- File Upload Settings ---
    FILE_ALLOWED_TYPE: List[str] = ['text/plain', 'application/pdf']
    FILE_MAX_SIZE_MB: int = 10
    FILE_STORAGE_CHUNK_SIZE: int  # 512 KB

    # --- Database Settings ---
    POSTGRES_USERNAME: str
    POSTGRES_PASSWORD: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int
    POSTGRES_MAIN_DATABASE: str

    # --- Global LLM Routing ---
    GENERATION_BACKEND: str  
    EMBEDDING_BACKEND: str

    # --- LLM Defaults ---
    INPUT_DEFAULT_MAX_CHARACTERS: int = None
    GENERATION_DEFAULT_MAX_TOKENS: int = None
    GENERATION_DEFAULT_TEMPERATURE: float = None

    # --- OpenAI Settings ---
    OPENAI_API_KEY: str = None 
    OPENAI_API_URL: str = None
    GENERATION_MODEL_ID: str = None # خلي بالك دي كانت بتاعت اوبن اي اي 

    # --- Cohere Settings ---
    COHERE_API_KEY: str = None
    EMBEDDING_MODEL_ID: str = None
    EMBEDDING_MODEL_SIZE: int = None

    # --- Gemini Specific Settings ---
    GEMINI_API_KEY: str = None
    GEMINI_GENERATION_MODEL_ID: str = None
    GEMINI_EMBEDDING_MODEL_ID: str = None

    # --- VectorDB Settings ---
    VECTOR_DB_BACKEND: Literal["QDRANT", "PGVECTOR"] = "PGVECTOR"
    VECTOR_DB_PATH: str = None
    VECTOR_DB_DISTANCE_METHOD: str = None
    VECTOR_DB_PGVEC_INDEX_THRESHOLD: int = 100


    # --- Template Config ---
    PRIMARY_LANG: str = "en"
    DEFAULT_LANG: str = "en"


    model_config = {
        "env_file": BASE_DIR / ".env",
        "env_file_encoding": "utf-8",
    }

def get_settings():
    return Settings()