import sys
import os

# Ensure src directory is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from routes.base import base_router
from routes.data import data_router
from routes.nlp import nlp_router
from helpers.config import get_settings
from stores.llm.LLMProviderFactory import LLMProviderFactory
from stores.vectordb.VectorDBProviderFactory import VectorDBProviderFactory
from stores.llm.templates.template_parser import TemplateParser
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import sessionmaker
from utils.metrics import setup_metrics

app = FastAPI()
setup_metrics(app)

async def startup_span():
    settings = get_settings()

    # 1. Database Setup
    postgres_conn_str = f"postgresql+asyncpg://{settings.POSTGRES_USERNAME}:{settings.POSTGRES_PASSWORD}@{settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_MAIN_DATABASE}"

    app.state.postgres_engine = create_async_engine(
        postgres_conn_str,
        echo=True, # for debug
        future=True, # modern SQLAlchemy
        pool_pre_ping=True,
        pool_recycle=1800
    )

    app.state.async_session = async_sessionmaker(        # to create session and start transaction
        app.state.postgres_engine, expire_on_commit=False
    )

    # 2. LLM Factory Initialization
    llm_provider_factory = LLMProviderFactory(config = settings)

    # 3. Generation Provider Setup
    app.state.generation_client = llm_provider_factory.create(provider = settings.GENERATION_BACKEND)

    gen_model_id = settings.GEMINI_GENERATION_MODEL_ID if settings.GENERATION_BACKEND == "GEMINI" else settings.GENERATION_MODEL_ID
    app.state.generation_client.set_generation_model(model_id = gen_model_id)


    # 4. Embedding Provider Setup    
    app.state.embedding_client = llm_provider_factory.create(provider = settings.EMBEDDING_BACKEND)

    embed_model_id = settings.GEMINI_EMBEDDING_MODEL_ID if settings.EMBEDDING_BACKEND == "GEMINI" else settings.EMBEDDING_MODEL_ID
    app.state.embedding_client.set_embedding_model(
        model_id = embed_model_id,
        embedding_size = settings.EMBEDDING_MODEL_SIZE
    )

    # 4.5 Prompt template setup
    app.state.template_parser = TemplateParser(
        language=settings.PRIMARY_LANG,
        default_language=settings.DEFAULT_LANG
    )

    # 5. VectorDB Provider Setup
    vectordb_provider_factory = VectorDBProviderFactory(config = settings, db_client=app.state.async_session)
    app.state.vectordb_client = vectordb_provider_factory.create(provider = settings.VECTOR_DB_BACKEND)
    await app.state.vectordb_client.connect()


async def shutdown_span():
    await app.state.postgres_engine.dispose()
    await app.state.vectordb_client.disconnect()

#app.router.lifespan.on_startup.append(startup_span)
#app.router.lifespan.on_shutdown.append(shutdown_span)

app.on_event("startup")(startup_span)
app.on_event("shutdown")(shutdown_span)

app.include_router(base_router)
app.include_router(data_router)
app.include_router(nlp_router)
