from fastapi import FastAPI
from dotenv import load_dotenv

load_dotenv()# Load environment variables from a .env file

from routes.base import router

app = FastAPI()
app.include_router(router)
