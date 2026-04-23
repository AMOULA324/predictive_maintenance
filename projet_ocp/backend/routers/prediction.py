# ============================================================
# routers/prediction.py
# Prediction LSTM + Detection d anomalies — OCP 994F
#
# Trois categories de sortie :
#   1. Capteurs depassant le seuil MAXIMUM
#   2. Capteurs depassant le seuil MINIMUM
#   3. Capteurs presentant des DEFAUTS electroniques
#
# Prediction : 2 semaines (2016 pas x 10 min) via prediction recursive
# ============================================================

import os, glob
import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException

from utils.data_processing import load_excel_file
from utils.lstm_model import load_trained_model, WINDOW_SIZE, N_SENSORS
from utils.thresholds import SENSORS_CONFIG, FEATURE_COLS, LABEL_COL

router     = APIRouter()
UPLOAD_DIR = "uploaded_files"
NORM_PATH  = "saved_model/norm_params.json"

# 2 semaines = 14 jours x 24h x 6 mesures/h = 2016 pas
PRED_HORIZON_2W = 2016
FREQ_MIN        = 10   # frequence des mesures en minutes

FAULT_CODES = {-32764, -16383, -32768, 32767}

# Modele et normalisation charges une seule fois au demarrage
_MODEL      = None
_NORM       = None   # {"data_min": [...], "data_rng": [...], "feature_cols": [...]}

def _get_model():
    global _MODEL
    if _MODEL is None:
        _MODEL = load_trained_model()
    return _MODEL

def _get_norm():
    """Charge les parametres de normalisation sauvegardes a l entrainement."""
    global _NORM
    if _NORM is None:
        if not os.path.exists(NORM_PATH):
            return None
        import json
        with open(NORM_PATH) as f:
            _NORM = json.load(f)
    return _NORM


# ─────────────────────────────────────────────────────────────
# Chargement + renommage des colonnes
# ─────────────────────────────────────────────────────────────
def _load_data() -> pd.DataFrame:
    files = (glob.glob(os.path.join(UPLOAD_DIR, "*.xlsx")) +
             glob.glob(os.path.join(UPLOAD_DIR, "*.xls")))
    if not files:
        return None

    dfs = []
    for f in files:
        try:
            df = _read_and_rename(f)
            if df is not None:
                dfs.append(df)
        except Exception:
            continue

    if not dfs:
        return None

    df = pd.concat(dfs, ignore_index=True)
    if "Date" in df.columns:
        df = df.sort_values("Date").drop_duplicates("Date").reset_index(drop=True)
    return df


def _read_and_rename(filepath: str) -> pd.DataFrame:
    """Charge un fichier et renomme les colonnes vers FEATURE_COLS."""
    df = load_excel_file(filepath)
    if df is None:
        return None

    # Cas 1 : deja au bon format
    if all(c in df.columns for c in FEATURE_COLS):
        return df

    # Cas 2 : renommage par position (Date | cap1..5 | [Label])
    non_date = [c for c in df.columns if c != "Date"]
    if len(non_date) >= len(FEATURE_COLS):
        rename_map = {non_date[i]: FEATURE_COLS[i] for i in range(len(FEATURE_COLS))}
        if len(non_date) > len(FEATURE_COLS):
            rename_map[non_date[len(FEATURE_COLS)]] = LABEL_COL
        df = df.rename(columns=rename_map)

    return df


# ─────────────────────────────────────────────────────────────
# Nettoyage des valeurs aberrantes
# ─────────────────────────────────────────────────────────────
def _clean_raw(df: pd.DataFrame, cols: list) -> pd.DataFrame:
    df = df.copy()
    for col in cols:
        if col not in df.columns:
            continue
        # Forcer en numerique (les strings deviennent NaN)
        df[col] = pd.to_numeric(df[col], errors="coerce")
        # Valeurs codes electroniques
        mask = df[col].isin(FAULT_CODES) | (df[col] < -1000)
        df.loc[mask, col] = np.nan
    df[cols] = df[cols].ffill().bfill().fillna(0)
    return df


# ─────────────────────────────────────────────────────────────
# Detection defauts capteurs
# ─────────────────────────────────────────────────────────────
def _detect_faults(df: pd.DataFrame, col: str) -> dict:
    series = pd.to_numeric(df[col], errors="coerce")
    total  = len(series)
    n_nan  = int(series.isna().sum())
    n_fault = int((series.isin(FAULT_CODES) | (series < -1000)).sum())
    n_bad  = n_nan + n_fault
    pct    = round(n_bad / max(total, 1) * 100, 2)
    cfg    = SENSORS_CONFIG.get(col, {})
    return {
        "sensor":      col,
        "label":       cfg.get("label", col),
        "unit":        cfg.get("unit", ""),
        "fault_pct":   pct,
        "nan_count":   n_nan,
        "fault_count": n_fault,
        "is_faulty":   pct > 2.0,
        "fault_values_detected": [v for v in FAULT_CODES
                                   if int((series == v).sum()) > 0],
    }


# ─────────────────────────────────────────────────────────────
# Prediction recursive 2 semaines
# Le modele predit 168 pas a la fois, on enchaine jusqu a 2016 pas
# ─────────────────────────────────────────────────────────────
def _predict_2weeks(model, window_norm: np.ndarray,
                    data_min: np.ndarray, data_rng: np.ndarray) -> np.ndarray:
    """
    window_norm : (WINDOW_SIZE, N_SENSORS) normalise [0,1]
    Retourne    : (PRED_HORIZON_2W, N_SENSORS) valeurs reelles
    """
    current = window_norm.copy()   # (168, 5)
    all_preds = []
    steps_done = 0

    while steps_done < PRED_HORIZON_2W:
        X_in   = current[np.newaxis, :, :]            # (1, 168, 5)
        chunk  = model.predict(X_in, verbose=0)[0]    # (168, 5)
        chunk  = np.clip(chunk, 0.0, 1.0)

        remaining = PRED_HORIZON_2W - steps_done
        take      = min(WINDOW_SIZE, remaining)
        all_preds.append(chunk[:take])

        # Glisser la fenetre : jeter les anciens, ajouter les nouveaux
        current = np.vstack([current[take:], chunk[:take]])
        steps_done += take

    pred_norm = np.vstack(all_preds)                  # (2016, 5)
    pred_real = pred_norm * data_rng + data_min       # denormaliser
    return pred_real


def _predict_simulation(window_norm: np.ndarray,
                        data_min: np.ndarray, data_rng: np.ndarray) -> np.ndarray:
    """Mode simulation si le modele n est pas disponible."""
    trend   = (window_norm[-1] - window_norm[-12]) / 12 * 0.2
    current = window_norm[-1].copy()
    preds   = []
    for _ in range(PRED_HORIZON_2W):
        current = np.clip(current + trend + np.random.normal(0, 0.003, N_SENSORS), 0, 1)
        preds.append(current.copy())
    return np.vstack(preds) * data_rng + data_min


# ─────────────────────────────────────────────────────────────
# Route principale
# ─────────────────────────────────────────────────────────────
@router.get("/run")
def run_prediction():
    try:
        return _run()
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        raise HTTPException(status_code=500, detail=traceback.format_exc())


def _run():
    # 1. Charger donnees
    df_raw = _load_data()
    if df_raw is None:
        raise HTTPException(status_code=400,
            detail="Aucun fichier disponible. Veuillez uploader capteurs.xlsx.")

    available = [c for c in FEATURE_COLS if c in df_raw.columns]
    if not available:
        raise HTTPException(status_code=400,
            detail="Colonnes capteurs introuvables dans le fichier.")

    # 2. Detection defauts (avant nettoyage)
    faulty_sensors = []
    for col in available:
        info = _detect_faults(df_raw, col)
        if info["is_faulty"]:
            faulty_sensors.append(info)

    # 3. Nettoyage
    df = _clean_raw(df_raw, available)

    # Forcer toutes les colonnes en float
    for col in available:
        df[col] = pd.to_numeric(df[col], errors="coerce").ffill().bfill().fillna(0)

    data = df[available].values.astype(np.float32)

    if len(data) < WINDOW_SIZE:
        raise HTTPException(status_code=400,
            detail=f"Donnees insuffisantes ({len(data)} pts). Minimum : {WINDOW_SIZE}.")

    # 4. Normalisation avec les MEMES parametres qu a l entrainement
    norm = _get_norm()
    if norm is not None:
        data_min = np.array(norm["data_min"],  dtype=np.float32)
        data_rng = np.array(norm["data_rng"],  dtype=np.float32)
    else:
        # Fallback : calculer depuis les donnees (moins precis)
        data_min = data.min(axis=0)
        data_max = data.max(axis=0)
        data_rng = data_max - data_min + 1e-8

    data_norm   = np.clip((data - data_min) / data_rng, 0.0, 1.0)
    window_norm = data_norm[-WINDOW_SIZE:]   # derniere fenetre (168, 5)

    # 5. Prediction 2 semaines
    model = _get_model()
    if model is not None:
        pred_real = _predict_2weeks(model, window_norm, data_min, data_rng)
        mode = "lstm"
    else:
        pred_real = _predict_simulation(window_norm, data_min, data_rng)
        mode = "simulation"

    # pred_real : (2016, 5) — valeurs reelles predites sur 2 semaines

    # 6. Timestamps futurs (toutes les 10 minutes sur 2 semaines)
    last_date = pd.to_datetime(df["Date"].max()) if "Date" in df.columns \
                else pd.Timestamp.now()
    future_dates = [
        str(last_date + pd.Timedelta(minutes=FREQ_MIN * (i + 1)))
        for i in range(PRED_HORIZON_2W)
    ]

    # 7. Resultats par capteur + classification alertes
    exceeds_max = []
    exceeds_min = []
    sensor_results = []

    import math
    for j, col in enumerate(available):
        cfg    = SENSORS_CONFIG.get(col, {})
        values = [0.0 if (math.isnan(v) or math.isinf(v)) else round(float(v), 2)
                  for v in pred_real[:, j].tolist()]

        val_max = max(values)
        val_min = min(values)
        val_avg = round(sum(values) / len(values), 2)

        alert_type = None

        if cfg.get("alarm_dir") == "max":
            alarm    = cfg.get("alarm")
            max_norm = cfg.get("max_normal")
            if alarm and val_max >= alarm:
                pct = round(sum(1 for v in values if v >= alarm) / len(values) * 100, 1)
                exceeds_max.append({
                    "sensor": col, "label": cfg.get("label", col),
                    "unit": cfg.get("unit", ""), "alarm": alarm,
                    "peak_value": round(val_max, 2), "pct_above": pct,
                    "fault_type": _fault_type(col),
                    "criticality": cfg.get("criticality", 1),
                })
                alert_type = "max"
            elif max_norm and val_max >= max_norm:
                pct = round(sum(1 for v in values if v >= max_norm) / len(values) * 100, 1)
                exceeds_max.append({
                    "sensor": col, "label": cfg.get("label", col),
                    "unit": cfg.get("unit", ""), "alarm": max_norm,
                    "peak_value": round(val_max, 2), "pct_above": pct,
                    "fault_type": _fault_type(col),
                    "criticality": cfg.get("criticality", 1),
                    "pre_alert": True,
                })
                alert_type = "pre_max"

        elif cfg.get("alarm_dir") == "min":
            alarm    = cfg.get("alarm")
            min_norm = cfg.get("min_normal")
            if alarm and val_min <= alarm:
                pct = round(sum(1 for v in values if v <= alarm) / len(values) * 100, 1)
                exceeds_min.append({
                    "sensor": col, "label": cfg.get("label", col),
                    "unit": cfg.get("unit", ""), "alarm": alarm,
                    "trough_value": round(val_min, 2), "pct_below": pct,
                    "fault_type": _fault_type(col),
                    "criticality": cfg.get("criticality", 1),
                })
                alert_type = "min"
            elif min_norm and val_min <= min_norm:
                pct = round(sum(1 for v in values if v <= min_norm) / len(values) * 100, 1)
                exceeds_min.append({
                    "sensor": col, "label": cfg.get("label", col),
                    "unit": cfg.get("unit", ""), "alarm": min_norm,
                    "trough_value": round(val_min, 2), "pct_below": pct,
                    "fault_type": _fault_type(col),
                    "criticality": cfg.get("criticality", 1),
                    "pre_alert": True,
                })
                alert_type = "pre_min"

        sensor_results.append({
            "sensor":               col,
            "label":                cfg.get("label", col),
            "unit":                 cfg.get("unit", ""),
            "alarm_dir":            cfg.get("alarm_dir", "max"),
            "threshold_alarm":      cfg.get("alarm"),
            "threshold_max_normal": cfg.get("max_normal"),
            "threshold_min_normal": cfg.get("min_normal"),
            "prediction_dates":     future_dates,
            "prediction_values":    values,
            "stats": {"min": round(val_min, 2), "max": round(val_max, 2), "avg": val_avg},
            "alert_type":           alert_type,
        })

    # 8. Historique (200 derniers points pour les graphiques)
    # Filtrer les valeurs hors plage physique (evite les donnees aberrantes
    # provenant de fichiers mal structures ou de mauvaises fusions)
    # 8. Historique (200 derniers points pour les graphiques)
    df_hist = df.copy()
    for col in available:
        cfg = SENSORS_CONFIG.get(col, {})
        lo  = cfg.get("min_abs", -9999)
        hi  = cfg.get("alarm", 99999) * 2
        df_hist[col] = pd.to_numeric(df_hist[col], errors="coerce")
        df_hist[col] = df_hist[col].where(
            (df_hist[col] >= lo) & (df_hist[col] <= hi), other=np.nan
        )
    df_hist[available] = df_hist[available].ffill().bfill().fillna(0)

    # Garder uniquement les lignes avec une date valide
    if "Date" in df_hist.columns:
        df_hist = df_hist[df_hist["Date"].notna()]
        df_hist["Date"] = pd.to_datetime(df_hist["Date"]).dt.strftime("%Y-%m-%d %H:%M")

    hist_cols = ["Date"] + available if "Date" in df_hist.columns else available
    hist_tail  = df_hist[hist_cols].tail(200)

    # Serialisation manuelle — remplace NaN par None (JSON-safe)
    import math
    historical = []
    for row in hist_tail.to_dict(orient="records"):
        clean = {}
        for k, v in row.items():
            if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                clean[k] = None
            else:
                clean[k] = v
        historical.append(clean)

    # Bornes physiques par capteur (domaine Y du graphique)
    sensor_bounds = {
        col: {
            "y_min": SENSORS_CONFIG[col].get("min_abs", 0),
            "y_max": SENSORS_CONFIG[col].get("alarm", 9999) * 1.2,
        }
        for col in available
    }

    return {
        "mode":               mode,
        "prediction_horizon": PRED_HORIZON_2W,
        "prediction_days":    14,
        "freq_min":           FREQ_MIN,
        "sensor_predictions": sensor_results,
        "historical_data":    historical,
        "exceeds_max":        exceeds_max,
        "exceeds_min":        exceeds_min,
        "faulty_sensors":     faulty_sensors,
        "alert_counts": {
            "exceeds_max":    len(exceeds_max),
            "exceeds_min":    len(exceeds_min),
            "faulty_sensors": len(faulty_sensors),
            "total":          len(exceeds_max) + len(exceeds_min) + len(faulty_sensors),
        },
        "sensor_bounds": sensor_bounds,
    }


def _fault_type(sensor: str) -> str:
    return {
        "Temp_refroid":    "echauffement moteur thermique",
        "Pression_huile":  "pression huile basse",
        "Regime_moteur":   "anomalie regime moteur",
        "Temp_ech_gauche": "surchauffe echappement gauche",
        "Temp_ech_droit":  "surchauffe echappement droit",
    }.get(sensor, "anomalie capteur")
