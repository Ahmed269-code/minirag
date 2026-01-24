from fastapi import APIRouter
import os

router = APIRouter(
    prefix="/api/v1",
    tags=["api_v1"]
)

@router.get("/")
def root():
    return {
        "msg": "root",
        "app_name": os.getenv("APP_NAME"),
        "app_version": os.getenv("APP_VERSION")
    }

@router.get("/welcome")
def welcome():
    return {
        "message": f"Welcome to {os.getenv('APP_NAME')} application!",
        "version": os.getenv("APP_VERSION")
    }
