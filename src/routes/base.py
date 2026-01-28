from fastapi import APIRouter, Depends
from src.helpers.config import get_settings

base_router = APIRouter(
    prefix="/api/v1",
    tags=["api_v1"]
)

@base_router.get("/welcome")
async def welcome(app_settings = Depends(get_settings)):
    #app_settings = get_settings()

    app_name = app_settings.APP_NAME
    app_version = app_settings.APP_VERSION

    return {
        "message": f"Welcome to {app_name} application!",
        "version": app_version
    }
