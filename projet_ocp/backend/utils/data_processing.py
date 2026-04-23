# ============================================================
# utils/data_processing.py
# Traitement et nettoyage des données capteurs Excel
# ============================================================

import pandas as pd
import numpy as np
from typing import Tuple, List, Dict, Any


import re

def clean_column_name(c: str) -> str:
    c = str(c).replace("CH994.P1.", "").replace("CH994.P2.", "")
    c = re.sub(r"\s*\(.*?\)", "", c)
    return c.strip()

def load_excel_file(filepath: str) -> pd.DataFrame:
    """
    Charge un fichier Excel et retourne un DataFrame pandas.
    Gère les en-têtes complexes et les noms de colonnes (Heure ou Date).
    """
    try:
        # Chercher la ligne d'en-tête (qui contient 'Date' ou 'Heure')
        temp_df = pd.read_excel(filepath, nrows=30, header=None)
        header_row = 0
        for i in range(len(temp_df)):
            row_vals = [str(x).lower() for x in temp_df.iloc[i].fillna("").values]
            if "date" in row_vals or "heure" in row_vals:
                header_row = i
                break

        df = pd.read_excel(filepath, header=header_row)

        if "Heure" in df.columns and "Date" not in df.columns:
            df.rename(columns={"Heure": "Date"}, inplace=True)

        if "Date" in df.columns:
            df["Date"] = pd.to_datetime(df["Date"])

        df = df.dropna(how="all")          # Supprimer les lignes vides
        if "Date" in df.columns:
            df = df.sort_values("Date")        # Trier par date
        df = df.reset_index(drop=True)
        
        # Nettoyer complètement les noms de colonnes
        df.columns = [clean_column_name(c) for c in df.columns]
        return df
    except Exception as e:
        raise ValueError(f"Erreur lors du chargement du fichier: {str(e)}")


def check_file_content(df: pd.DataFrame, required_columns: List[str]) -> Dict[str, Any]:
    """
    Vérifie si le fichier contient les colonnes nécessaires.
    Retourne un rapport de validation.
    """
    existing_cols = list(df.columns)
    missing = [col for col in required_columns if col not in existing_cols]
    
    return {
        "valid": len(missing) == 0,
        "columns_found": existing_cols,
        "columns_missing": missing,
        "rows": len(df),
        "date_range": {
            "start": str(df["Date"].min()) if "Date" in df.columns else None,
            "end":   str(df["Date"].max()) if "Date" in df.columns else None,
        }
    }


def detect_sensor_faults(df: pd.DataFrame, sensor_col: str) -> Dict[str, Any]:
    """
    Détecte les défauts d'un capteur (valeurs manquantes, valeurs anormales).
    Un capteur est considéré défaillant si > 5% de ses valeurs sont NaN.
    """
    total = len(df)
    missing = df[sensor_col].isna().sum()
    fault_pct = (missing / total) * 100

    # Détection de valeurs aberrantes (outliers) via IQR
    q1 = df[sensor_col].quantile(0.25)
    q3 = df[sensor_col].quantile(0.75)
    iqr = q3 - q1
    outliers = ((df[sensor_col] < q1 - 3 * iqr) | (df[sensor_col] > q3 + 3 * iqr)).sum()

    return {
        "sensor": sensor_col,
        "total_readings": total,
        "missing_count": int(missing),
        "fault_percentage": round(float(fault_pct), 2),
        "is_faulty": fault_pct > 5,
        "outliers_count": int(outliers),
    }


def prepare_sequences(data: np.ndarray, window_size: int = 168, horizon: int = 168) -> Tuple[np.ndarray, np.ndarray]:
    """
    Prépare les séquences pour le modèle LSTM.
    window_size = 168 (7 jours × 24h) : fenêtre de passé
    horizon = 168 (7 jours × 24h) : prédiction future
    """
    X, y = [], []
    for i in range(len(data) - window_size - horizon):
        X.append(data[i : i + window_size])                    # fenêtre passée
        y.append(data[i + window_size : i + window_size + horizon])  # valeurs futures
    return np.array(X), np.array(y)


def normalize_data(df: pd.DataFrame, columns: List[str]) -> Tuple[np.ndarray, Dict]:
    """
    Normalise les données entre 0 et 1 (Min-Max scaling).
    Retourne les données normalisées + les paramètres pour dé-normaliser.
    """
    params = {}
    result = df[columns].copy().astype(float)

    for col in columns:
        col_min = result[col].min()
        col_max = result[col].max()
        result[col] = (result[col] - col_min) / (col_max - col_min + 1e-8)
        params[col] = {"min": float(col_min), "max": float(col_max)}

    return result.values, params


def denormalize(values: np.ndarray, col_name: str, params: Dict) -> np.ndarray:
    """Dé-normalise les valeurs prédites."""
    p = params[col_name]
    return values * (p["max"] - p["min"] + 1e-8) + p["min"]


def df_to_json_records(df: pd.DataFrame, date_col: str = "Date") -> List[Dict]:
    """
    Convertit un DataFrame en liste de dictionnaires JSON-sérialisables.
    """
    df = df.copy()
    if date_col in df.columns:
        df[date_col] = df[date_col].astype(str)
    return df.to_dict(orient="records")
