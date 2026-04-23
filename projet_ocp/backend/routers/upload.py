# ============================================================
# routers/upload.py
# Gestion de l'upload des fichiers Excel de capteurs
# ============================================================

import os
import uuid
import shutil
from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import List

from utils.data_processing import load_excel_file, check_file_content
from utils.thresholds import SENSORS_CONFIG

router = APIRouter()

# Dossier où on sauvegarde les fichiers uploadés
UPLOAD_DIR = "uploaded_files"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Colonnes attendues dans les fichiers Excel
REQUIRED_COLUMNS = list(SENSORS_CONFIG.keys()) + ["Date"]


@router.post("/")
async def upload_files(files: List[UploadFile] = File(...)):
    """
    Reçoit plusieurs fichiers Excel, les sauvegarde et vérifie leur contenu.
    Retourne la liste des fichiers avec leur statut de validation.
    """
    results = []

    for file in files:
        # Vérification du format (.xlsx ou .xls uniquement)
        if not file.filename.endswith((".xlsx", ".xls")):
            results.append({
                "filename": file.filename,
                "valid": False,
                "error": "Format non supporté. Utilisez .xlsx ou .xls"
            })
            continue

        # Sauvegarde du fichier avec un nom unique
        file_id = str(uuid.uuid4())
        save_path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")

        try:
            with open(save_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            # Chargement et validation du contenu
            df = load_excel_file(save_path)
            validation = check_file_content(df, REQUIRED_COLUMNS)

            results.append({
                "filename": file.filename,
                "file_id": file_id,
                "saved_path": save_path,
                "valid": True,  # On accepte le fichier même si colonnes partielles
                "rows": validation["rows"],
                "columns": validation["columns_found"],
                "date_range": validation["date_range"],
                "content_ok": validation["valid"],
            })

        except Exception as e:
            results.append({
                "filename": file.filename,
                "valid": False,
                "error": str(e)
            })

    return {"files": results, "total": len(results)}


@router.get("/list")
def list_uploaded_files():
    """Retourne la liste de tous les fichiers déjà uploadés."""
    files = []
    for fname in os.listdir(UPLOAD_DIR):
        fpath = os.path.join(UPLOAD_DIR, fname)
        files.append({
            "filename": fname,
            "size_kb": round(os.path.getsize(fpath) / 1024, 1),
            "path": fpath,
        })
    return {"files": files}
