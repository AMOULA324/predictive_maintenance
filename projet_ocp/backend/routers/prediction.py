# ============================================================
# routers/prediction.py
# Prediction LSTM — probabilite de panne future
#
# GET  /api/prediction          → prediction sur les donnees chargees
# POST /api/prediction/upload   → prediction sur fichier ad-hoc
# GET  /api/prediction/status   → modele disponible ?
# ============================================================

import os
from fastapi import APIRouter, File, HTTPException, UploadFile, Request
from fastapi.responses import JSONResponse

from utils.data_processing import load_data, clean_data

router = APIRouter()

CURRENT_FILE  = "uploads/current_data.xlsx"


# ─────────────────────────────────────────────────────────────
# ENDPOINTS
# ─────────────────────────────────────────────────────────────

@router.get("/prediction")
def predict_current(request: Request):
    """
    Lance la prediction LSTM sur les donnees actuellement chargees
    (via POST /api/upload).
    """
    if not os.path.isfile(CURRENT_FILE):
        raise HTTPException(
            status_code=404,
            detail="Aucun fichier de donnees charge. "
            "Utilisez POST /api/upload d'abord.",
        )
    df = clean_data(load_data(CURRENT_FILE))
    result = request.app.state.model_service.predict(df)
    return JSONResponse(result)


@router.post("/prediction/upload")
async def predict_from_upload(request: Request, file: UploadFile = File(...)):
    """
    Lance la prediction sur un fichier Excel fourni directement.
    Ne modifie pas le fichier courant.
    """
    if not file.filename.lower().endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400,
                            detail="Seuls .xlsx et .xls sont acceptes.")

    import tempfile, shutil
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".xlsx")
    try:
        with os.fdopen(tmp_fd, "wb") as f:
            f.write(await file.read())
        df = clean_data(load_data(tmp_path))
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    result = request.app.state.model_service.predict(df)
    return JSONResponse(result)


@router.get("/prediction/status")
def prediction_status(request: Request):
    """Indique si le modele LSTM est disponible."""
    return request.app.state.model_service.get_status()
