from fastapi import FastAPI
from src.routes.base import base_router
from src.routes.data import data_router
from motor.motor_asyncio import AsyncIOMotorClient
from src.helpers.config import get_settings

app = FastAPI()

@app.on_event("startup")
async def startup_db_client():
    settings = get_settings()
    app.state.mongo_conn = AsyncIOMotorClient(settings.MONGO_URI)
    app.state.db_client = app.state.mongo_conn[settings.MONGO_DATABASE]

@app.on_event("shutdown")
async def shutdown_db_client():
    app.state.mongo_conn.close()

app.include_router(base_router)
app.include_router(data_router)