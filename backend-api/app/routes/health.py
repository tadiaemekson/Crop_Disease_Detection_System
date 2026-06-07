from fastapi import APIRouter, Request
from app.services.database import check_db_health

router = APIRouter()

@router.get("/health")
async def health_check(request: Request):
    """
    Returns API health status along with ONNX model and MySQL database status.
    """
    onnx_service = request.app.state.inference_service
    model_status = "loaded" if onnx_service.is_loaded else "not_loaded"
    
    # Check database connection
    db_connected = check_db_health()
    db_status = "connected" if db_connected else "disconnected"
    
    return {
        "status": "healthy",
        "model_status": model_status,
        "database_status": db_status,
        "config": {
            "model_path": onnx_service.model_path,
            "classes_path": onnx_service.classes_path,
            "classes_count": len(onnx_service.classes) if onnx_service.is_loaded else 0
        }
    }
