# ============================================================
# utils/model_service.py
# Service encapsulant le chargement et l'inference du modele CNN-LSTM.
# S'assure que le modele (et TensorFlow) n'est charge qu'une seule fois
# au demarrage de l'application via FastAPI Lifespan.
# ============================================================

import os
import json
import math
import logging

import numpy as np
import pandas as pd
from fastapi import HTTPException

from utils.features import engineer_features
from utils.thresholds import SENSORS_CONFIG, FEATURE_COLS

logger = logging.getLogger("uvicorn.error")

class ModelService:
    """
    Gestionnaire global du modele LSTM.
    Charge Keras, le modele, et les metadonnees au demarrage.
    Offre une methode thread-safe pour l'inference.
    """
    
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    MODEL_DIR = os.path.join(BASE_DIR, "models")
    MODEL_PATH = os.path.join(MODEL_DIR, "best_model.keras")
    NORM_PATH = os.path.join(MODEL_DIR, "norm_params.json")
    INFO_PATH = os.path.join(MODEL_DIR, "model_info.json")

    def __init__(self):
        self._model = None
        self._norm_params = None
        self._model_info = None

    def load(self):
        """Charge le modele Keras en memoire. Ne doit etre appele qu'une fois."""
        logger.info("Chargement du modele CNN-LSTM...")
        if not os.path.isfile(self.MODEL_PATH):
            logger.warning(f"Modele non trouve : {self.MODEL_PATH}. Lancez train_lstm.py.")
            return False
            
        if not os.path.isfile(self.NORM_PATH):
            logger.warning(f"Parametres de normalisation introuvables : {self.NORM_PATH}")
            return False

        # Import TensorFlow ici pour deferer l'initialisation lourde
        import tensorflow as tf
        tf.get_logger().setLevel("ERROR")
        
        from utils.lstm_model import focal_loss, F2Score
        
        try:
            self._model = tf.keras.models.load_model(
                self.MODEL_PATH,
                custom_objects={"loss_fn": focal_loss(), "F2Score": F2Score},
                compile=False,
            )
            
            with open(self.NORM_PATH) as f:
                self._norm_params = json.load(f)
                
            if os.path.isfile(self.INFO_PATH):
                with open(self.INFO_PATH) as f:
                    self._model_info = json.load(f)
            else:
                self._model_info = {}
                
            logger.info("Modele LSTM charge avec succes.")
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors du chargement du modele : {e}")
            self._model = None
            return False

    @property
    def is_loaded(self) -> bool:
        return self._model is not None and self._norm_params is not None

    def get_status(self) -> dict:
        return {
            "model_available": self.is_loaded,
            "model_path": self.MODEL_PATH,
            "norm_path": self.NORM_PATH,
            "model_info": self._model_info or {},
        }

    def predict(self, df: pd.DataFrame, max_display: int = 300, freq_min: int = 2) -> dict:
        """
        Lance la prediction sur un DataFrame nettoye.
        Retourne un dictionnaire JSON-serialisable.
        """
        if not self.is_loaded:
            raise HTTPException(
                status_code=503,
                detail=f"Modele non charge. Lancez train_lstm.py d'abord. ({self.MODEL_PATH})",
            )

        window = self._norm_params.get("window_size", 96)
        horizon = self._norm_params.get("horizon_steps", 30)
        norm_min = np.array(self._norm_params["norm_min"], dtype=np.float32)
        norm_rng = np.array(self._norm_params["norm_rng"], dtype=np.float32)
        opt_thr = self._model_info.get("optimal_threshold", 0.5)

        # Feature engineering
        feats_raw = engineer_features(df)
        feats_norm = np.clip((feats_raw - norm_min) / norm_rng, 0.0, 1.0).astype(np.float32)

        N = len(feats_norm)
        if N < window:
            raise HTTPException(
                status_code=422,
                detail=f"Pas assez de points ({N}) pour la fenetre {window}. Chargez au moins {window} lignes.",
            )

        # Sequences glissantes (stride=1)
        starts = np.arange(0, N - window + 1)
        X = np.stack([feats_norm[i : i + window] for i in starts])

        # Prediction par batch
        y_prob = self._model.predict(X, batch_size=512, verbose=0).ravel()

        # Alignement : y_prob[i] correspond a la fin de la sequence i
        indices_pred = starts + window - 1
        full_prob = np.full(N, np.nan)
        full_prob[indices_pred] = y_prob

        # Indicateur binaire avec seuil optimal
        full_bin = np.zeros(N, dtype=np.int32)
        full_bin[indices_pred] = (y_prob >= opt_thr).astype(np.int32)

        # Alertes actives sur la fenetre la plus recente
        recent_prob = y_prob[-window:] if len(y_prob) >= window else y_prob
        prob_max = float(recent_prob.max()) if len(recent_prob) > 0 else 0.0
        alerte = prob_max >= opt_thr

        # Horizon de prediction en minutes
        horizon_min = horizon * freq_min

        # ── Sous-echantillonnage pour le frontend
        step = max(1, N // max_display)
        idx_out = np.arange(0, N, step)

        dates = df["Date"].dt.strftime("%Y-%m-%dT%H:%M:%S").values

        points = []
        for i in idx_out:
            p = float(full_prob[i]) if not math.isnan(full_prob[i]) else None
            point_data = {
                "date": dates[i],
                "proba": round(p, 4) if p is not None else None,
                "alerte": int(full_bin[i]),
            }
            # Valeurs capteurs
            for col in FEATURE_COLS:
                if col in df.columns:
                    v = df[col].iloc[i]
                    point_data[col] = self._safe(v)
            points.append(point_data)

        # ── Statistiques
        valid_prob = y_prob[~np.isnan(y_prob)]
        stats = {
            "proba_max": round(float(valid_prob.max()), 4) if len(valid_prob) else 0,
            "proba_mean": round(float(valid_prob.mean()), 4) if len(valid_prob) else 0,
            "nb_alertes": int(full_bin.sum()),
            "pct_alertes": round(100 * full_bin.sum() / max(1, len(indices_pred)), 2),
        }

        # ── Seuils capteurs pour affichage Y-axis
        sensor_bounds = {
            col: {
                "min_normal": cfg["min_normal"],
                "max_normal": cfg["max_normal"],
                "alarm": cfg["alarm"],
                "alarm_dir": cfg["alarm_dir"],
                "unit": cfg["unit"],
                "label": cfg["label"],
            }
            for col, cfg in SENSORS_CONFIG.items()
        }

        return {
            "alerte_active": alerte,
            "proba_recente": round(prob_max, 4),
            "seuil_decision": round(opt_thr, 4),
            "horizon_min": horizon_min,
            "nb_points_total": N,
            "nb_points_pred": len(indices_pred),
            "statistiques": stats,
            "sensor_bounds": sensor_bounds,
            "points": points,
            "model_info": {
                "window_size": window,
                "horizon_steps": horizon,
                "test_auc": self._model_info.get("test_auc"),
                "val_f2_max": self._model_info.get("val_f2_max"),
            },
        }

    @staticmethod
    def _safe(v):
        if hasattr(v, "item"):
            v = v.item()
        if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
            return None
        return v
