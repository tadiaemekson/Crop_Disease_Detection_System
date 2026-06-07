from fastapi import APIRouter, UploadFile, File, HTTPException, Request, Query
from app.services.database import get_db_connection

router = APIRouter()

ALLOWED_CONTENT_TYPES = ["image/jpeg", "image/png", "image/jpg"]

@router.post("/predict")
async def predict_crop_disease(
    request: Request, 
    file: UploadFile = File(...),
    user_id: int = Query(None, description="Optional ID of the user performing the scan")
):
    """
    Accepts an uploaded crop image file, runs ONNX model inference, 
    persists the scan to the database, queries treatment recommendations, 
    and returns both the prediction and treatment advice.
    """
    # Validate file content type
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type: {file.content_type}. Only JPEG and PNG are allowed."
        )
        
    try:
        # Read file bytes
        contents = await file.read()
        
        # Get ONNX service from app state
        onnx_service = request.app.state.inference_service
        
        # Run inference
        result = onnx_service.predict(contents)
        
        predicted_disease = result["prediction"]
        confidence = result["confidence"]
        
        # Parse crop type from disease label (format: Crop___Disease)
        crop_type = predicted_disease.split("___")[0] if "___" in predicted_disease else "Unknown"
        
        # DB Operations: Query treatments and insert scan log
        treatment_info = None
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                # 1. Fetch treatment recommendations
                cursor.execute(
                    "SELECT description, chemical_control, organic_control, preventive_measures "
                    "FROM treatments WHERE disease_name = %s",
                    (predicted_disease,)
                )
                treatment_info = cursor.fetchone()
                
                # 2. Insert scan log record
                cursor.execute(
                    "INSERT INTO scans (user_id, image_url, crop_type, disease_name, confidence) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (user_id, file.filename, crop_type, predicted_disease, confidence)
                )
        finally:
            conn.close()
            
        # Return combined result
        return {
            "status": "success",
            "filename": file.filename,
            "prediction": predicted_disease,
            "confidence": confidence,
            "crop_type": crop_type,
            "treatment": treatment_info if treatment_info else {
                "description": "No detailed advice available for this disease.",
                "chemical_control": "N/A",
                "organic_control": "N/A",
                "preventive_measures": "N/A"
            },
            "all_predictions": result["all_predictions"]
        }
        
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred during inference/database save: {str(e)}"
        )


@router.get("/history")
async def get_scan_history(
    user_id: int = Query(None, description="Filter history by user ID"),
    limit: int = Query(10, ge=1, le=100, description="Max number of logs to return")
):
    """
    Retrieves the crop scan history from the database, ordered by scanning time.
    """
    try:
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                if user_id is not None:
                    query = (
                        "SELECT id, user_id, image_url, crop_type, disease_name, confidence, scanned_at "
                        "FROM scans WHERE user_id = %s ORDER BY scanned_at DESC LIMIT %s"
                    )
                    cursor.execute(query, (user_id, limit))
                else:
                    query = (
                        "SELECT id, user_id, image_url, crop_type, disease_name, confidence, scanned_at "
                        "FROM scans ORDER BY scanned_at DESC LIMIT %s"
                    )
                    cursor.execute(query, (limit,))
                history = cursor.fetchall()
        finally:
            conn.close()
            
        return {
            "status": "success",
            "count": len(history),
            "history": history
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve scan history: {str(e)}"
        )


@router.get("/treatments/{disease_name}")
async def get_treatment_details(disease_name: str):
    """
    Retrieves recommended treatment and preventive controls for a specific crop disease.
    """
    try:
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                query = (
                    "SELECT disease_name, description, chemical_control, organic_control, preventive_measures "
                    "FROM treatments WHERE disease_name = %s"
                )
                cursor.execute(query, (disease_name,))
                treatment = cursor.fetchone()
        finally:
            conn.close()
            
        if not treatment:
            raise HTTPException(
                status_code=404,
                detail=f"Treatment details for crop disease '{disease_name}' not found."
            )
            
        return {
            "status": "success",
            "treatment": treatment
        }
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve treatment details: {str(e)}"
        )
