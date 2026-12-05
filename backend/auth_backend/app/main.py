"""VetSight AI backend entry point. Run with: uvicorn app.main:app --reload"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import router as api_router
from app.core.config import get_settings
from app.core.errors import validation_error_handler
from app.db.mongodb import close_mongodb_connection, connect_to_mongodb

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(name)s: %(message)s")

settings = get_settings()  # fails early with a clear message if .env is incomplete


@asynccontextmanager
async def lifespan(app: FastAPI):
    connect_to_mongodb()
    yield
    close_mongodb_connection()


app = FastAPI(
    title="VetSight AI Backend",
    description="FastAPI backend for VetSight AI (authentication module)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_exception_handler(RequestValidationError, validation_error_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,  # the frontend sends the JWT in the Authorization header, not cookies
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/", tags=["Health"])
def root():
    return {"message": "Welcome to VetSight AI Backend"}
