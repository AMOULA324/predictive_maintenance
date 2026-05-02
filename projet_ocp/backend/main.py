# ============================================================
# main.py
# Application FastAPI — Maintenance Predictive Chargeuse 994F
# ============================================================

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import upload, sensors, defaut, health, prediction
from utils.model_service import ModelService

# ─────────────────────────────────────────────────────────────
# LIFESPAN
# ─────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Model Loading: Load the saved model once at startup
    # The ModelService checks for backend/models/best_model.keras
    # It sets the model to evaluation (inference mode) internally by setting compile=False
    app.state.model_service = ModelService()
    success = app.state.model_service.load()
    if not success:
        print("[WARNING] Model not loaded. Prediction endpoints will return 503 errors.")
    yield
    # Cleanup on shutdown if necessary
    pass

# ─────────────────────────────────────────────────────────────
# APPLICATION
# ─────────────────────────────────────────────────────────────

app = FastAPI(
    title="Maintenance Predictive 994F",
    description="API de surveillance et prediction de pannes — Chargeuse CAT 994F",
    version="2.0.0",
    lifespan=lifespan,
)

# ─────────────────────────────────────────────────────────────
# CORS (frontend React sur localhost:3000 / 5173)
# ─────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────────────────────
# ROUTERS
# ─────────────────────────────────────────────────────────────

app.include_router(upload.router,     prefix="/api", tags=["Upload"])
app.include_router(sensors.router,    prefix="/api", tags=["Capteurs"])
app.include_router(defaut.router,     prefix="/api", tags=["Defauts"])
app.include_router(health.router,     prefix="/api", tags=["Sante"])
app.include_router(prediction.router, prefix="/api", tags=["Prediction (Legacy)"])


# ─────────────────────────────────────────────────────────────
# PREDICTION PIPELINE
# ─────────────────────────────────────────────────────────────

from fastapi import File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
import tempfile
from utils.data_processing import load_data, clean_data

@app.post("/api/predict_pipeline", tags=["Prediction (New Pipeline)"])
async def run_prediction_pipeline(file: UploadFile = File(...)):
    """
    Complete Prediction Pipeline:
    1. Takes new input data (.xlsx)
    2. Applies preprocessing (data_processing.py)
    3. Extracts features (features.py via ModelService)
    4. Passes data into the LSTM model
    5. Returns prediction results
    """
    # Error Handling: Case where model file does not exist
    if not app.state.model_service.is_loaded:
        raise HTTPException(
            status_code=503,
            detail="Error: Model file does not exist or is not loaded. Please train the model first."
        )

    if not file.filename.lower().endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="Error: Invalid file format. Please upload an Excel file.")

    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".xlsx")
    try:
        # Save uploaded file temporarily
        with os.fdopen(tmp_fd, "wb") as f:
            f.write(await file.read())
            
        # Pipeline Step 1 & 2: Load and Apply preprocessing
        df_raw = load_data(tmp_path)
        df_clean = clean_data(df_raw)
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Data processing error: {str(e)}")
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    try:
        # Pipeline Step 3 & 4 & 5: Feature extraction, LSTM inference, return results
        # The ModelService internally calls engineer_features(df_clean) and runs the model
        result = app.state.model_service.predict(df_clean)
        return JSONResponse(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")


# ─────────────────────────────────────────────────────────────
# HEALTH CHECK
# ─────────────────────────────────────────────────────────────

@app.get("/", tags=["Root"])
def root():
    return {
        "service": "Maintenance Predictive 994F",
        "version": "2.0.0",
        "status":  "running",
    }


# ─────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
