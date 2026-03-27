# ============================================================
# routers/prediction.py
# Prédiction des tendances des paramètres capteurs (LSTM)
# ============================================================

import os
import glob
import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException
from typing import List, Dict

from utils.data_processing import load_excel_file, normalize_data, df_to_json_records
from utils.lstm_model import load_trained_model, predict, WINDOW_SIZE, PREDICTION_HORIZON
from utils.thresholds import SENSORS_CONFIG

router = APIRouter()
UPLOAD_DIR = "uploaded_files"

# Colonnes de capteurs utilisées pour la prédiction
SENSOR_COLUMNS = list(SENSORS_CONFIG.keys())


def load_all_data() -> pd.DataFrame:
    """Charge et fusionne tous les fichiers Excel uploadés."""
    files = glob.glob(os.path.join(UPLOAD_DIR, "*.xlsx")) + \
            glob.glob(os.path.join(UPLOAD_DIR, "*.xls"))
    if not files:
        return None

    all_dfs = []
    for f in files:
        try:
            df = load_excel_file(f)
            all_dfs.append(df)
        except Exception:
            continue

    if not all_dfs:
        return None

    return pd.concat(all_dfs, ignore_index=True).sort_values("Date").reset_index(drop=True)


@router.get("/run")
def run_prediction():
    """
    Lance la prédiction LSTM sur les 7 prochains jours.
    
    Retourne pour chaque capteur :
      - Les données historiques (valeurs réelles)
      - Les données prédites
      - Les seuils Min/Max
      - Une alerte si une panne est probable
    """
    df = load_all_data()
    if df is None:
        raise HTTPException(status_code=400, detail="Aucun fichier de prédiction disponible.")

    # Sélection des colonnes capteurs présentes dans le fichier
    available_cols = [c for c in SENSOR_COLUMNS if c in df.columns]
    if not available_cols:
        raise HTTPException(status_code=400, detail="Aucune colonne capteur reconnue dans les fichiers.")

    # Normalisation des données
    norm_data, norm_params = normalize_data(df, available_cols)

    # Vérification : assez de données pour une fenêtre ?
    if len(norm_data) < WINDOW_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"Données insuffisantes ({len(norm_data)} enregistrements). "
                   f"Minimum requis : {WINDOW_SIZE}."
        )

    # Fenêtre d'entrée = les WINDOW_SIZE derniers points
    X_input = norm_data[-WINDOW_SIZE:][np.newaxis, :, :]  # (1, 168, n_features)

    # Chargement du modèle (ou mode simulation)
    model = load_trained_model()

    # Prédiction
    predictions = predict(model, X_input, norm_params, available_cols)

    # Construction des timestamps futurs (à partir de la dernière date)
    last_date = pd.to_datetime(df["Date"].max())
    future_dates = pd.date_range(
        start=last_date + pd.Timedelta(hours=1),
        periods=PREDICTION_HORIZON,
        freq="h"
    )

    # Données historiques (500 dernières valeurs pour l'affichage)
    historical_subset = df[["Date"] + available_cols].tail(500)
    historical_records = df_to_json_records(historical_subset)

    # Détection d'alertes : si une prédiction dépasse les seuils
    alerts = []
    for col in available_cols:
        config = SENSORS_CONFIG.get(col, {})
        pred_values = predictions[col]
        max_val = max(pred_values)
        min_val = min(pred_values)

        if config.get("max") and max_val > config["max"]:
            alerts.append({
                "sensor": col,
                "type": "MAX",
                "message": f"Attention! Le paramètre {col} pourrait dépasser le seuil maximum ({config['max']} {config.get('unit','')})",
                "predicted_max": round(max_val, 2),
                "threshold": config["max"],
                "fault_type": _classify_fault(col),
            })
        elif config.get("min") and min_val < config["min"]:
            alerts.append({
                "sensor": col,
                "type": "MIN",
                "message": f"Attention! Le paramètre {col} pourrait descendre sous le seuil minimum ({config['min']} {config.get('unit','')})",
                "predicted_min": round(min_val, 2),
                "threshold": config["min"],
                "fault_type": _classify_fault(col),
            })

    # Formatage de la réponse
    sensor_results = []
    for col in available_cols:
        config = SENSORS_CONFIG.get(col, {})
        sensor_results.append({
            "sensor": col,
            "unit": config.get("unit", ""),
            "threshold_min": config.get("min"),
            "threshold_max": config.get("max"),
            "prediction_dates": [str(d) for d in future_dates],
            "prediction_values": [round(v, 2) for v in predictions[col]],
        })

    return {
        "historical_data": historical_records,
        "sensor_predictions": sensor_results,
        "alerts": alerts,
        "mode": "lstm" if model else "simulation",
        "prediction_horizon_hours": PREDICTION_HORIZON,
    }


def _classify_fault(sensor_name: str) -> str:
    """Associe un type de panne probable à un capteur en alerte."""
    mapping = {
        "Température liquide refroidissement": "échauffement moteur thermique",
        "Pression huile moteur": "pression huile basse",
        "Régime moteur": "anomalie régime moteur",
        "Température échappement gauche": "surchauffe échappement",
        "Température échappement Droit": "surchauffe échappement",
    }
    return mapping.get(sensor_name, "anomalie capteur")
