# ============================================================
# utils/lstm_model.py
# Modèle LSTM pour la prédiction des séries temporelles
# ============================================================

import numpy as np
import os

# On essaie d'importer TensorFlow. Si non installé, on utilise une simulation.
try:
    import tensorflow as tf
    from tensorflow.keras.models import Sequential, load_model
    from tensorflow.keras.layers import LSTM, Dense, Dropout, Reshape
    from tensorflow.keras.callbacks import EarlyStopping
    TF_AVAILABLE = True
except ImportError:
    TF_AVAILABLE = False
    print("Warning: TensorFlow non installe. Utilisation du mode simulation.")

WINDOW_SIZE = 168      # 7 jours × 24h
PREDICTION_HORIZON = 168  # On prédit 168 pas (7 jours)
MODEL_PATH = "saved_model/lstm_model.h5"


def build_lstm_model(n_features: int, window_size: int = WINDOW_SIZE) -> "Sequential":
    """
    Construit le modèle LSTM (architecture du rapport de stage).
    
    Architecture :
      LSTM(400) → Dropout → LSTM(300) → Dropout → Dense(n_features×horizon) → Reshape
    """
    if not TF_AVAILABLE:
        raise RuntimeError("TensorFlow n'est pas installé.")

    model = Sequential([
        LSTM(400, return_sequences=True, input_shape=(window_size, n_features)),
        Dropout(0.2),
        LSTM(300, return_sequences=False),
        Dropout(0.2),
        Dense(PREDICTION_HORIZON * n_features),
        Reshape((PREDICTION_HORIZON, n_features))
    ])

    model.compile(optimizer="adam", loss="mse", metrics=["mae"])
    model.summary()
    return model


def train_model(X_train: np.ndarray, y_train: np.ndarray, n_features: int,
                epochs: int = 50, batch_size: int = 32):
    """
    Entraîne le modèle LSTM et le sauvegarde.
    
    Paramètres :
        X_train : séquences d'entrée  (n_samples, window_size, n_features)
        y_train : valeurs cibles       (n_samples, horizon, n_features)
        n_features : nombre de capteurs
    """
    if not TF_AVAILABLE:
        raise RuntimeError("TensorFlow requis pour l'entraînement.")

    model = build_lstm_model(n_features)

    # Arrêt automatique si la perte ne s'améliore plus
    early_stop = EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True)

    history = model.fit(
        X_train, y_train,
        epochs=epochs,
        batch_size=batch_size,
        validation_split=0.2,
        callbacks=[early_stop],
        verbose=1
    )

    # Sauvegarde du modèle
    os.makedirs("saved_model", exist_ok=True)
    model.save(MODEL_PATH)
    print(f"✅ Modèle sauvegardé : {MODEL_PATH}")

    return model, history


def load_trained_model():
    """Charge le modèle LSTM déjà entraîné."""
    if not TF_AVAILABLE:
        return None
    if not os.path.exists(MODEL_PATH):
        return None
    return load_model(MODEL_PATH)


def predict(model, X_input: np.ndarray, norm_params: dict, columns: list) -> dict:
    """
    Fait une prédiction avec le modèle LSTM.
    
    Retourne un dict { capteur: [valeurs_prédites] }
    """
    if model is not None and TF_AVAILABLE:
        pred = model.predict(X_input)  # (1, horizon, n_features)
        pred = pred[0]  # (horizon, n_features)
    else:
        # ── Mode simulation (sans TensorFlow) ──────────────────
        # On génère une prédiction fictive basée sur la tendance
        pred = _simulate_prediction(X_input[0], len(columns))

    result = {}
    for i, col in enumerate(columns):
        values = pred[:, i]
        # Dé-normalisation
        if norm_params and col in norm_params:
            p = norm_params[col]
            values = values * (p["max"] - p["min"] + 1e-8) + p["min"]
        result[col] = values.tolist()

    return result


def _simulate_prediction(last_window: np.ndarray, n_features: int) -> np.ndarray:
    """
    Simulation de prédiction (utilisée quand TensorFlow n'est pas disponible).
    Génère une continuation lissée des données historiques.
    """
    # Prend la moyenne des 24 derniers points + bruit léger
    last_24 = last_window[-24:].mean(axis=0)
    noise = np.random.normal(0, 0.02, (PREDICTION_HORIZON, n_features))
    
    # Tendance légèrement croissante
    trend = np.linspace(0, 0.05, PREDICTION_HORIZON)[:, np.newaxis]
    
    base = np.tile(last_24, (PREDICTION_HORIZON, 1))
    return base + trend + noise
