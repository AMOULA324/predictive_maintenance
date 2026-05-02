# ============================================================
# train_lstm.py
# Pipeline complet d'entrainement du modele CNN-LSTM
#
# Usage :
#   python train_lstm.py --data data/Data_Capteurs_Panne_nettoyee.xlsx
#
# Sortie :
#   models/best_model.keras    (meilleur checkpoint Keras)
#   models/norm_params.json    (parametres de normalisation Min-Max)
#   models/model_info.json     (metadonnees + seuil de decision optimal)
#
# Le dossier models/ est cree automatiquement s'il n'existe pas.
# Ces artefacts sont lus au demarrage par utils/model_service.py.
# ============================================================

import argparse
import json
import os
import sys
import warnings

import numpy as np

warnings.filterwarnings("ignore")
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

# ─────────────────────────────────────────────────────────────
# HYPERPARAMETRES
# ─────────────────────────────────────────────────────────────
WINDOW_SIZE      = 96      # pas = 3h20
STRIDE_TRAIN     = 1       # stride agressif pour maximiser les sequences
STRIDE_EVAL      = 1
HORIZON_STEPS    = 30      # predire panne dans la prochaine heure (30 × 2min)
EPOCHS           = 80
BATCH_SIZE       = 256
LEARNING_RATE    = 1e-3

# Fractions chrono : 70 / 15 / 15
TRAIN_FRAC       = 0.70
VAL_FRAC         = 0.15

ANOMALY_LEVEL    = 2       # seuil labellisation : >= 2 → anomalie binaire
UNDERSAMPLE      = True    # sous-echantillonnage de la majorite (train only)
TARGET_RATIO     = 2.0     # max N_neg / N_pos apres sous-echantillonnage

BASE_DIR         = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR       = os.path.join(BASE_DIR, "models")  # Ensures model is saved in backend/models/
MODEL_FILENAME   = "best_model.keras"
NORM_FILENAME    = "norm_params.json"
INFO_FILENAME    = "model_info.json"

# ─────────────────────────────────────────────────────────────
# IMPORTS LOCAUX
# ─────────────────────────────────────────────────────────────
from utils.data_processing import (load_data, clean_data, label_points,
                                    clean_episodes, build_target,
                                    build_sequences)
from utils.features import engineer_features, normalize_features, feature_names
from utils.lstm_model import (build_model, get_callbacks,
                               find_optimal_threshold,
                               WINDOW_SIZE as WIN_DEFAULT,
                               HORIZON_STEPS as HOR_DEFAULT)


# ─────────────────────────────────────────────────────────────
# UTILITAIRES
# ─────────────────────────────────────────────────────────────

def print_sep(title: str = ""):
    print("\n" + "-" * 60)
    if title:
        print(f"  {title}")
        print("-" * 60)


def undersample_majority(X: np.ndarray,
                          y: np.ndarray,
                          target_ratio: float = TARGET_RATIO,
                          seed: int = 42) -> tuple:
    """
    Reduit les exemples negatifs pour equilibrer partiellement les classes.
    target_ratio : max ratio N_neg / N_pos apres sous-echantillonnage.
    """
    rng   = np.random.default_rng(seed)
    pos   = np.where(y == 1)[0]
    neg   = np.where(y == 0)[0]
    n_pos = len(pos)
    n_neg = min(len(neg), int(n_pos * target_ratio))
    neg_sampled = rng.choice(neg, size=n_neg, replace=False)
    idx = np.sort(np.concatenate([pos, neg_sampled]))
    return X[idx], y[idx]


# ─────────────────────────────────────────────────────────────
# PIPELINE PRINCIPAL
# ─────────────────────────────────────────────────────────────

def run_training(data_path: str):

    # Ensure the models directory exists (Task: Create models/ directory if it does not exist)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    model_path = os.path.join(OUTPUT_DIR, MODEL_FILENAME)
    norm_path  = os.path.join(OUTPUT_DIR, NORM_FILENAME)
    info_path  = os.path.join(OUTPUT_DIR, INFO_FILENAME)

    # ── 1. Chargement
    print_sep("1. Chargement des donnees")
    df = load_data(data_path)
    print(f"   Lignes chargees : {len(df):,}")
    print(f"   Periode : {df['Date'].min()} → {df['Date'].max()}")

    # ── 2. Nettoyage
    print_sep("2. Nettoyage")
    df = clean_data(df)
    print(f"   Donnees nettoyees : {len(df):,} points")

    # ── 3. Labels binaires
    print_sep("3. Labellisation")
    from utils.thresholds import LABEL_COL
    if LABEL_COL in df.columns:
        # Utiliser les labels existants du fichier (colonne 'panne')
        binary_labels = df[LABEL_COL].values.astype(np.int32)
        binary_labels = np.clip(binary_labels, 0, 1)
        print(f"   Labels lus depuis colonne '{LABEL_COL}' du fichier.")
    else:
        # Recalculer depuis les seuils
        raw_labels    = label_points(df)
        binary_labels = clean_episodes(raw_labels, anomaly_level=ANOMALY_LEVEL)
        print(f"   Labels calcules depuis les seuils officiels.")

    targets = build_target(binary_labels, horizon_steps=HORIZON_STEPS)

    n_pos = int(targets.sum())
    n_neg = int((targets == 0).sum())
    pct   = 100 * n_pos / len(targets)
    print(f"   Points total    : {len(targets):,}")
    print(f"   Positifs (y=1)  : {n_pos:,}  ({pct:.1f}%)")
    print(f"   Negatifs (y=0)  : {n_neg:,}")

    if n_pos < 50:
        print("   [ATTENTION] Tres peu de points positifs — verifier les seuils.")

    # ── 4. Feature engineering
    print_sep("4. Feature Engineering (54 features)")
    feats_raw = engineer_features(df)
    print(f"   Shape features : {feats_raw.shape}")

    # ── 5. Split chronologique AVANT normalisation
    print_sep("5. Split chronologique 70/15/15")
    N        = len(feats_raw)
    n_train  = int(N * TRAIN_FRAC)
    n_val    = int(N * VAL_FRAC)

    feats_train = feats_raw[:n_train]
    feats_val   = feats_raw[n_train : n_train + n_val]
    feats_test  = feats_raw[n_train + n_val :]
    tgt_train   = targets[:n_train]
    tgt_val     = targets[n_train : n_train + n_val]
    tgt_test    = targets[n_train + n_val :]

    print(f"   Train : {len(feats_train):,} | Val : {len(feats_val):,} | Test : {len(feats_test):,}")

    # ── 6. Normalisation (fit sur train uniquement)
    print_sep("6. Normalisation Min-Max (fit sur train)")
    feats_train_n, norm_params = normalize_features(feats_train,
                                                     fit_data=feats_train)
    feats_val_n,  _            = normalize_features(feats_val,   params=norm_params)
    feats_test_n, _            = normalize_features(feats_test,  params=norm_params)

    # Sauvegarder les parametres de normalisation
    with open(norm_path, "w") as f:
        json.dump({
            "feature_cols":   feature_names(),
            "window_size":    WINDOW_SIZE,
            "horizon_steps":  HORIZON_STEPS,
            "norm_min":       norm_params["min"],
            "norm_rng":       norm_params["rng"],
        }, f, indent=2)
    print(f"   Parametres sauvegardes → {norm_path}")

    # ── 7. Construction des sequences
    print_sep("7. Construction des sequences")
    X_train, y_train = build_sequences(feats_train_n, tgt_train,
                                        WINDOW_SIZE, STRIDE_TRAIN)
    X_val,   y_val   = build_sequences(feats_val_n,   tgt_val,
                                        WINDOW_SIZE, STRIDE_EVAL)
    X_test,  y_test  = build_sequences(feats_test_n,  tgt_test,
                                        WINDOW_SIZE, STRIDE_EVAL)

    print(f"   X_train : {X_train.shape}  |  pos : {y_train.sum():,}")
    print(f"   X_val   : {X_val.shape}  |  pos : {y_val.sum():,}")
    print(f"   X_test  : {X_test.shape}  |  pos : {y_test.sum():,}")

    # ── 8. Sous-echantillonnage (train seulement)
    if UNDERSAMPLE and y_train.sum() > 0:
        print_sep("8. Sous-echantillonnage train")
        X_train, y_train = undersample_majority(X_train, y_train, TARGET_RATIO)
        print(f"   Apres sous-echantillonnage : {X_train.shape}  |  pos : {y_train.sum():,}")
    else:
        print_sep("8. (Pas de sous-echantillonnage)")

    # ── 9. Construction du modele
    print_sep("9. Construction du modele CNN-LSTM")
    model = build_model(
        window=WINDOW_SIZE,
        n_features=feats_raw.shape[1],
        learning_rate=LEARNING_RATE,
    )
    model.summary()

    # ── 10. Entrainement
    print_sep("10. Entrainement")
    callbacks = get_callbacks(model_path)
    history = model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val),
        epochs=EPOCHS,
        batch_size=BATCH_SIZE,
        callbacks=callbacks,
        class_weight=None,   # on utilise Focal Loss + undersampling
        verbose=1,
    )

    # ── 11. Evaluation sur test
    print_sep("11. Evaluation sur test")
    from tensorflow import keras as K
    best_model = K.models.load_model(
        model_path,
        custom_objects={"loss_fn": __import__("utils.lstm_model",
                                               fromlist=["focal_loss"]).focal_loss(),
                        "F2Score": __import__("utils.lstm_model",
                                               fromlist=["F2Score"]).F2Score},
        compile=False,
    )

    y_prob_val  = best_model.predict(X_val,  batch_size=512, verbose=0).ravel()
    y_prob_test = best_model.predict(X_test, batch_size=512, verbose=0).ravel()

    opt_thr, best_f2 = find_optimal_threshold(y_val, y_prob_val, beta=2.0)
    print(f"   Seuil optimal (val F2) : {opt_thr:.4f}  (F2={best_f2:.4f})")

    # Metriques test avec seuil optimal
    from sklearn.metrics import (classification_report, roc_auc_score,
                                  confusion_matrix)
    y_pred_test = (y_prob_test >= opt_thr).astype(int)
    auc = roc_auc_score(y_test, y_prob_test) if y_test.sum() > 0 else 0.0
    print(f"\n   AUC-ROC test : {auc:.4f}")
    print(f"\n{classification_report(y_test, y_pred_test, digits=4)}")
    cm = confusion_matrix(y_test, y_pred_test)
    print(f"   Matrice de confusion :\n{cm}")

    # ── 12. Sauvegarde des metadonnees
    info = {
        "window_size":     WINDOW_SIZE,
        "horizon_steps":   HORIZON_STEPS,
        "n_features":      int(feats_raw.shape[1]),
        "anomaly_level":   ANOMALY_LEVEL,
        "optimal_threshold": float(opt_thr),
        "val_f2_max":      float(best_f2),
        "test_auc":        float(auc),
        "model_path":      model_path,
        "norm_path":       norm_path,
        "feature_names":   feature_names(),
        "epochs_trained":  len(history.history["loss"]),
    }
    with open(info_path, "w") as f:
        json.dump(info, f, indent=2)

    print_sep("Termine")
    print(f"   Modele      → {model_path}")
    print(f"   Normalisation → {norm_path}")
    print(f"   Info         → {info_path}")
    print(f"   AUC test     : {auc:.4f}")
    print(f"   Seuil optimal: {opt_thr:.4f}")


# ─────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Entrainement CNN-LSTM predictif — Chargeuse 994F"
    )
    parser.add_argument(
        "--data",
        default="data/Data_Capteurs_Panne_nettoyee.xlsx",
        help="Chemin vers le fichier Excel de capteurs",
    )
    args = parser.parse_args()

    if not os.path.isfile(args.data):
        print(f"[ERREUR] Fichier introuvable : {args.data}")
        sys.exit(1)

    run_training(args.data)
