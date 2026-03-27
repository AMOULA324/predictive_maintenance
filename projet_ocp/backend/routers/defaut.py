# ============================================================
# routers/defaut.py
# Détection des dépassements de seuils et défauts capteurs
# ============================================================

import os
import glob
from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any

from utils.data_processing import load_excel_file, detect_sensor_faults, df_to_json_records
from utils.thresholds import SENSORS_CONFIG

router = APIRouter()
UPLOAD_DIR = "uploaded_files"


def analyze_thresholds(df, sensor_name: str, config: Dict) -> Dict[str, Any]:
    """
    Analyse un capteur et détecte les dépassements de seuil Min/Max.
    Calcule le % de dépassement.
    """
    if sensor_name not in df.columns:
        return None

    col = df[sensor_name].dropna()
    total = len(col)
    if total == 0:
        return None

    # Dépassements au-dessus du seuil MAX
    over_max = (col > config["max"]).sum()
    # Dépassements en-dessous du seuil MIN
    under_min = (col < config["min"]).sum()

    pct_max = round((over_max / total) * 100, 2)
    pct_min = round((under_min / total) * 100, 2)

    return {
        "sensor": sensor_name,
        "unit": config["unit"],
        "criticality": config["criticality"],
        "threshold_min": config["min"],
        "threshold_max": config["max"],
        "current_value": round(float(col.iloc[-1]), 2),  # Dernière valeur
        "mean_value": round(float(col.mean()), 2),
        "over_max_count": int(over_max),
        "over_max_pct": pct_max,
        "under_min_count": int(under_min),
        "under_min_pct": pct_min,
        "exceeds_max": pct_max > 0,
        "exceeds_min": pct_min > 0,
    }


@router.get("/analyze")
def analyze_defauts():
    """
    Analyse tous les fichiers uploadés et retourne :
    - Les capteurs dépassant le seuil MAX
    - Les capteurs dépassant le seuil MIN
    - Les capteurs présentant des défauts (données manquantes)
    """
    # Récupération de tous les fichiers Excel uploadés
    files = glob.glob(os.path.join(UPLOAD_DIR, "*.xlsx")) + \
            glob.glob(os.path.join(UPLOAD_DIR, "*.xls"))

    if not files:
        return {
            "exceeds_max": [],
            "exceeds_min": [],
            "faulty_sensors": [],
            "message": "Aucun fichier uploadé. Veuillez d'abord uploader des fichiers."
        }

    # Fusion de tous les fichiers
    import pandas as pd
    all_dfs = []
    for f in files:
        try:
            df = load_excel_file(f)
            all_dfs.append(df)
        except Exception:
            continue

    if not all_dfs:
        raise HTTPException(status_code=400, detail="Impossible de lire les fichiers.")

    merged_df = pd.concat(all_dfs, ignore_index=True).sort_values("Date")

    # Analyse de chaque capteur
    exceeds_max = []
    exceeds_min = []
    faulty_sensors = []

    for sensor_name, config in SENSORS_CONFIG.items():
        # Dépassements de seuil
        result = analyze_thresholds(merged_df, sensor_name, config)
        if result:
            if result["exceeds_max"]:
                exceeds_max.append(result)
            if result["exceeds_min"]:
                exceeds_min.append(result)

        # Défauts capteur (données manquantes)
        if sensor_name in merged_df.columns:
            fault = detect_sensor_faults(merged_df, sensor_name)
            if fault["is_faulty"]:
                faulty_sensors.append(fault)

    return {
        "exceeds_max": exceeds_max,
        "exceeds_min": exceeds_min,
        "faulty_sensors": faulty_sensors,
        "files_analyzed": len(all_dfs),
        "total_records": len(merged_df),
    }


@router.get("/sensor/{sensor_name}")
def get_sensor_detail(sensor_name: str, limit: int = 500):
    """
    Retourne les données historiques d'un capteur avec ses seuils.
    Utilisé pour afficher le graphique de détail.
    """
    files = glob.glob(os.path.join(UPLOAD_DIR, "*.xlsx")) + \
            glob.glob(os.path.join(UPLOAD_DIR, "*.xls"))

    if not files:
        raise HTTPException(status_code=404, detail="Aucun fichier disponible")

    import pandas as pd
    all_dfs = [load_excel_file(f) for f in files if os.path.exists(f)]
    df = pd.concat(all_dfs, ignore_index=True).sort_values("Date")

    # Décodage du nom du capteur (les / dans l'URL sont encodés)
    sensor_name = sensor_name.replace("%20", " ")

    if sensor_name not in df.columns:
        available = [c for c in df.columns if c != "Date"]
        raise HTTPException(
            status_code=404,
            detail=f"Capteur '{sensor_name}' non trouvé. Disponibles: {available}"
        )

    config = SENSORS_CONFIG.get(sensor_name, {})
    subset = df[["Date", sensor_name]].tail(limit)

    return {
        "sensor": sensor_name,
        "unit": config.get("unit", ""),
        "threshold_min": config.get("min"),
        "threshold_max": config.get("max"),
        "data": df_to_json_records(subset),
    }
