import os
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.services.onnx_inference import ONNXInferenceService
from app.services.database import check_db_health
from app.routes import health, predict

# Configuration from environment variables
MODEL_PATH = os.getenv("MODEL_PATH", "ml-model/models/best_model.onnx")
CLASSES_PATH = os.getenv("CLASSES_PATH", "ml-model/models/classes.json")

# Life-span handler for startup and shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize global ONNX service
    inference_service = ONNXInferenceService(MODEL_PATH, CLASSES_PATH)
    app.state.inference_service = inference_service
    
    # Preload model on startup
    try:
        inference_service.load_model()
    except Exception as e:
        print(f"CRITICAL WARNING: Failed to load ONNX model on startup: {e}")
        print("API will still run, but prediction calls will fail until the model is available.")
        
    # Check MySQL connectivity on startup
    print("Verifying database connectivity...")
    if check_db_health():
        print("Database connection test: SUCCESS")
    else:
        print("CRITICAL WARNING: Database connection test: FAILED")
        print("Ensure local WAMP server is running and database 'crop_disease_detection' is initialized.")
        
    yield
    # Cleanups on shutdown can go here
    print("FastAPI Application is shutting down...")

# Create FastAPI app instance
app = FastAPI(
    title="🌿 Crop Disease Detection System API",
    description="Backend API for crop disease classification using deep learning CNN models exported to ONNX.",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(health.router, tags=["Health & Status"])
app.include_router(predict.router, prefix="/api/v1", tags=["Prediction"])

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)