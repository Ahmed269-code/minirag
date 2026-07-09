from fastapi import FastAPI
from src.routes.base import base_router
from src.routes.data import data_router
from src.routes.nlp import nlp_router
from motor.motor_asyncio import AsyncIOMotorClient
from src.helpers.config import get_settings
from src.stores.llm.LLMProviderFactory import LLMProviderFactory
from src.stores.vectordb.VectorDBProviderFactory import VectorDBProviderFactory
from src.stores.llm.templates.template_parser import TemplateParser

app = FastAPI()

async def startup_span():
    settings = get_settings()

    # 1. Database Setup
    app.state.mongo_conn = AsyncIOMotorClient(settings.MONGO_URI)
    app.state.db_client = app.state.mongo_conn[settings.MONGO_DATABASE]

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
    vectordb_provider_factory = VectorDBProviderFactory(config = settings)
    app.state.vectordb_client = vectordb_provider_factory.create(provider = settings.VECTOR_DB_BACKEND)
    app.state.vectordb_client.connect()


async def shutdown_span():
    app.state.mongo_conn.close()
    app.state.vectordb_client.disconnect()

#app.router.lifespan.on_startup.append(startup_span)
#app.router.lifespan.on_shutdown.append(shutdown_span)

app.on_event("startup")(startup_span)
app.on_event("shutdown")(shutdown_span)

app.include_router(base_router)
app.include_router(data_router)
app.include_router(nlp_router)
