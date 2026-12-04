
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings

# =====================================================
# API ROUTER IMPORTS
# =====================================================

from app.api.v1.farms import router as farm_router
from app.api.v1.cattle import router as cattle_router
from app.api.v1.predictions import router as prediction_router
from app.api.v1.uploads import router as upload_router


# =====================================================
# FASTAPI APPLICATION
# =====================================================

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="VetSight AI - Livestock Healthcare Platform"
)


# =====================================================
# CORS CONFIGURATION
# =====================================================



app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================
# ROOT ENDPOINT
# =====================================================

@app.get("/")
async def root():

    return {
        "message": "Welcome to VetSight AI API",
        "status": "running",
        "project": "VetSight AI"
    }


# =====================================================
# HEALTH CHECK
# =====================================================

@app.get("/health")
async def health_check():

    return {
        "status": "healthy",
        "project": "VetSight AI"
    }


# =====================================================
# REGISTER FARMS ROUTER
# =====================================================

app.include_router(
    farm_router,
    prefix="/api/v1",
    tags=["Farms"]
)


# =====================================================
# REGISTER CATTLE ROUTER
# =====================================================

app.include_router(
    cattle_router,
    prefix="/api/v1",
    tags=["Cattle"]
)


# =====================================================
# REGISTER DISEASE PREDICTION ROUTER
# =====================================================

app.include_router(
    prediction_router,
    prefix="/api/v1",
    tags=["Disease Predictions"]
)


# =====================================================
# REGISTER IMAGE UPLOAD ROUTER
# =====================================================

app.include_router(
    upload_router,
    prefix="/api/v1",
    tags=["Image Upload"]
)


# =====================================================
# APPLICATION STARTUP MESSAGE
# =====================================================

@app.on_event("startup")
async def startup_event():

    print("\n======================================")
    print("       VETSIGHT AI BACKEND")
    print("======================================")
    print("FastAPI application started")
    print("API Version: v1")
    print("======================================\n")
