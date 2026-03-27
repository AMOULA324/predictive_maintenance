# ============================================================
# routers/sensors.py
# Données des capteurs + troubleshooting (causes racines)
# ============================================================

from fastapi import APIRouter, HTTPException
from utils.thresholds import TROUBLESHOOTING_DB, SENSORS_CONFIG

router = APIRouter()


@router.get("/config")
def get_sensors_config():
    """Retourne la configuration de tous les capteurs (seuils, unités, criticité)."""
    return {"sensors": SENSORS_CONFIG}


@router.get("/troubleshooting/{fault_type}")
def get_troubleshooting(fault_type: str):
    """
    Retourne les causes racines et recommandations pour un type de panne.
    
    Exemples de fault_type :
      - echauffement-moteur-thermique
      - pression-huile-basse
    """
    # Normalisation du paramètre URL
    key = fault_type.replace("-", " ").lower()

    # Recherche dans la base de données
    for db_key, data in TROUBLESHOOTING_DB.items():
        if db_key in key or key in db_key:
            return data

    raise HTTPException(
        status_code=404,
        detail=f"Type de panne '{fault_type}' non trouvé dans la base de données."
    )


@router.get("/troubleshooting")
def list_troubleshooting():
    """Liste tous les types de pannes disponibles dans la base."""
    return {
        "fault_types": [
            {"key": k.replace(" ", "-"), "title": v["titre"]}
            for k, v in TROUBLESHOOTING_DB.items()
        ]
    }
