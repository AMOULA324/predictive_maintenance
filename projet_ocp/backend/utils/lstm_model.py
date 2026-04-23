# ============================================================
# utils/lstm_model.py
# Chargement et inference du modele LSTM de prediction
# Architecture : LSTM(400) -> Dropout -> LSTM(300) -> Dropout
#                -> Dense(840) -> Reshape(168, 5)
# Entree  : (1, 168, 5)  — 168 pas x 5 capteurs
# Sortie  : (1, 168, 5)  — prediction 28h future
# ============================================================

import numpy as np
import pandas as pd
import os

try:
    import tensorflow as tf
    from tensorflow.keras.models import load_model
    TF_AVAILABLE = True
except ImportError:
    TF_AVAILABLE = False
    print("Warning: TensorFlow non installe. Mode simulation actif.")

# ── Constantes (coherentes avec train_lstm.py) ───────────────
WINDOW_SIZE        = 168   # 168 pas x 10 min = 28h d historique
PREDICTION_HORIZON = 168   # 168 pas x 10 min = 28h de prediction
N_SENSORS          = 5     # nombre de capteurs
MODEL_PATH         = "saved_model/lstm_prediction.h5"

# Valeurs aberrantes typiques d un capteur defaillant
FAULT_VALUES = [-32764, -16383, -32768, 32767, -1]
FAULT_THRESHOLD = -1000   # toute valeur < -1000 est consideree aberrante


def load_trained_model():
    """Charge le modele LSTM entraine (lstm_prediction.h5)."""
    if not TF_AVAILABLE:
        return None
    if not os.path.exists(MODEL_PATH):
        print(f"[WARN] Modele introuvable : {MODEL_PATH}")
        print("       Lancer train_lstm.py pour entrainer le modele.")
        return None
    try:
        model = load_model(MODEL_PATH, compile=False)
        print(f"[OK] Modele charge : {MODEL_PATH}  "
              f"(input={model.input_shape}, output={model.output_shape})")
        return model
    except Exception as e:
        print(f"[WARN] Impossible de charger le modele : {e}")
        return None


def predict_future(model, X_input: np.ndarray,
                   data_min: np.ndarray, data_range: np.ndarray,
                   columns: list) -> dict:
    """
    Lance la prediction sur PREDICTION_HORIZON pas en avant.

    Parametres
    ----------
    model      : modele Keras charge (ou None -> simulation)
    X_input    : (1, WINDOW_SIZE, N_SENSORS) normalise [0, 1]
    data_min   : vecteur min par capteur (pour denormaliser)
    data_range : vecteur range par capteur (pour denormaliser)
    columns    : liste des noms de capteurs

    Retour
    ------
    dict { capteur: [valeurs_reelles (float)] }  longueur = PREDICTION_HORIZON
    """
    use_model = (
        model is not None
        and TF_AVAILABLE
        and X_input.shape == (1, WINDOW_SIZE, N_SENSORS)
    )

    if use_model:
        # Prediction directe : (1, 168, 5)
        pred_norm = model.predict(X_input, verbose=0)[0]   # (168, 5)
        pred_norm = np.clip(pred_norm, 0.0, 1.0)
    else:
        # Mode simulation : continuation lissee des dernieres valeurs
        pred_norm = _simulate(X_input[0])   # (168, 5)

    # Denormalisation : valeur_reelle = norm * range + min
    pred_real = pred_norm * data_range + data_min   # (168, 5)

    import math
    result = {}
    for i, col in enumerate(columns):
        vals = pred_real[:, i].tolist()
        result[col] = [0.0 if (math.isnan(v) or math.isinf(v)) else round(v, 2)
                       for v in vals]
    return result


def _simulate(last_window: np.ndarray) -> np.ndarray:
    """
    Simulation realiste quand le modele n est pas disponible.
    Continue la tendance des 12 derniers pas avec un petit bruit.
    """
    trend   = last_window[-1, :] - last_window[-12, :]  # pente sur 12 pas
    trend   = trend / 12 * 0.3              # attenuation de la tendance

    preds = []
    current = last_window[-1, :].copy()
    for _ in range(PREDICTION_HORIZON):
        noise   = np.random.normal(0, 0.005, N_SENSORS)
        current = current + trend + noise
        current = np.clip(current, 0.0, 1.0)
        preds.append(current.copy())
    return np.array(preds)                  # (168, 5)


def detect_sensor_faults_raw(df, sensor_col: str) -> dict:
    """
    Detecte les defauts electroniques d un capteur.
    Un capteur est defaillant si ses valeurs sont :
      - egales a des valeurs impossibles (-32764, -16383, etc.)
      - inferieures a FAULT_THRESHOLD
      - NaN (capteur debranche)
    """
    series = pd.to_numeric(df[sensor_col], errors="coerce")
    total  = len(series)

    # Valeurs NaN (incluant les valeurs non numeriques converties en NaN)
    n_nan = int(series.isna().sum())

    # Valeurs aberrantes (valeurs codes + valeurs negatives extremes)
    mask_fault = series.isin(FAULT_VALUES) | (series < FAULT_THRESHOLD)
    n_fault    = int(mask_fault.sum())

    n_total_bad = n_nan + n_fault
    pct         = round(n_total_bad / max(total, 1) * 100, 2)

    return {
        "sensor":         sensor_col,
        "total":          total,
        "nan_count":      n_nan,
        "fault_count":    n_fault,
        "fault_pct":      pct,
        "is_faulty":      pct > 2.0,   # defaillant si > 2% de valeurs aberrantes
        "fault_values_detected": [v for v in FAULT_VALUES
                                  if int((series == v).sum()) > 0],
    }
