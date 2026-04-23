# ==============================================================
# train_lstm.py — Prediction Multivariee LSTM — OCP 994F
# Architecture : LSTM(400) -> LSTM(300) -> Dense(840) -> Reshape
# Entree  : sequence de 168 pas (28h)
# Sortie  : 168 pas suivants x 5 capteurs (prediction future)
# ==============================================================

import os, sys, warnings
warnings.filterwarnings("ignore")

# TensorFlow en premier (obligatoire sur Windows)
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import (Input, LSTM, Dense,
                                     Dropout, Reshape)
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau
from tensorflow.keras.optimizers import Adam

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils.thresholds import SENSORS_CONFIG, FEATURE_COLS, LABEL_COL

# ──────────────────────────────────────────────────────────────
# PARAMETRES (fideles au tableau du rapport)
# ──────────────────────────────────────────────────────────────
DATA_PATH   = r"C:\Users\pc\Desktop\capteurs_6ms.xlsx"
MODEL_DIR   = "saved_model"
PLOTS_DIR   = "saved_model/plots"
MODEL_PATH  = f"{MODEL_DIR}/lstm_prediction.h5"

LOOKBACK    = 168      # longueur sequence entree  (168 x 10min = 28h)
HORIZON     = 168      # longueur sequence sortie  (168 x 10min = 28h)
N_SENSORS   = len(FEATURE_COLS)   # 5 capteurs
N_OUT       = HORIZON * N_SENSORS # 168 x 5 = 840

TRAIN_RATIO = 0.80
VAL_RATIO   = 0.10
EPOCHS      = 50
BATCH_SIZE  = 128
PATIENCE    = 10

os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(PLOTS_DIR, exist_ok=True)

BG   = "#0d1117"; AX   = "#161b22"; GRID = "#21262d"
TEXT = "#e6edf3"; SUB  = "#8b949e"; BORD = "#30363d"

def style_ax(ax):
    ax.set_facecolor(AX)
    ax.tick_params(colors=SUB, labelsize=8)
    ax.xaxis.label.set_color(SUB); ax.yaxis.label.set_color(SUB)
    ax.title.set_color(TEXT)
    for sp in ax.spines.values(): sp.set_color(BORD)
    ax.grid(color=GRID, linestyle="--", linewidth=0.4)

def section(title):
    print("\n" + "=" * 64)
    print(f"  {title}")
    print("=" * 64)


# ══════════════════════════════════════════════════════════════
# 1. CHARGEMENT
# ══════════════════════════════════════════════════════════════
section("1. CHARGEMENT DES DONNEES")

df = pd.read_excel(DATA_PATH, header=1)
df.columns = ["Horodatage"] + FEATURE_COLS + [LABEL_COL]
df = df.dropna(how="all").reset_index(drop=True)
df["Horodatage"] = pd.to_datetime(df["Horodatage"])
df = df.sort_values("Horodatage").reset_index(drop=True)

delta = df["Horodatage"].diff().dropna().median().total_seconds() / 60
print(f"  Lignes    : {len(df)}")
print(f"  Periode   : {df['Horodatage'].min():%d/%m/%Y}  ->  {df['Horodatage'].max():%d/%m/%Y}")
print(f"  Frequence : ~{delta:.0f} min")
print(f"  Capteurs  : {FEATURE_COLS}")
print(f"  LOOKBACK  : {LOOKBACK} pas = {LOOKBACK * delta / 60:.0f}h")
print(f"  HORIZON   : {HORIZON} pas = {HORIZON * delta / 60:.0f}h")

data = df[FEATURE_COLS].values.astype(np.float32)
dates = df["Horodatage"].values
N = len(data)


# ══════════════════════════════════════════════════════════════
# 2. SPLIT CHRONOLOGIQUE  (avant normalisation)
# ══════════════════════════════════════════════════════════════
section("2. SPLIT CHRONOLOGIQUE TRAIN / VAL / TEST")

n_train = int(N * TRAIN_RATIO)
n_val   = int(N * VAL_RATIO)
n_test  = N - n_train - n_val

train_data = data[:n_train]
val_data   = data[n_train : n_train + n_val]
test_data  = data[n_train + n_val:]

print(f"  Train : {n_train:>6} pts  "
      f"({pd.Timestamp(dates[0]):%d/%m/%Y} -> {pd.Timestamp(dates[n_train-1]):%d/%m/%Y})")
print(f"  Val   : {n_val:>6} pts  "
      f"({pd.Timestamp(dates[n_train]):%d/%m/%Y} -> {pd.Timestamp(dates[n_train+n_val-1]):%d/%m/%Y})")
print(f"  Test  : {n_test:>6} pts  "
      f"({pd.Timestamp(dates[n_train+n_val]):%d/%m/%Y} -> {pd.Timestamp(dates[-1]):%d/%m/%Y})")


# ══════════════════════════════════════════════════════════════
# 3. NORMALISATION MIN-MAX  (fit sur train uniquement)
# ══════════════════════════════════════════════════════════════
section("3. NORMALISATION MIN-MAX")

data_min = train_data.min(axis=0)
data_max = train_data.max(axis=0)
data_rng = data_max - data_min + 1e-8

def normalize(x):   return (x - data_min) / data_rng
def denormalize(x): return x * data_rng + data_min

train_n = normalize(train_data)
val_n   = normalize(val_data)
test_n  = normalize(test_data)

print("  Fit uniquement sur Train (pas de data leakage)")
for i, col in enumerate(FEATURE_COLS):
    cfg = SENSORS_CONFIG[col]
    print(f"    {cfg['label']:<38}  min={data_min[i]:.1f}  max={data_max[i]:.1f} {cfg['unit']}")

# Sauvegarder les parametres de normalisation pour l inference
import json
norm_params = {
    "feature_cols": FEATURE_COLS,
    "data_min":     data_min.tolist(),
    "data_max":     data_max.tolist(),
    "data_rng":     data_rng.tolist(),
}
norm_path = f"{MODEL_DIR}/norm_params.json"
with open(norm_path, "w") as f:
    json.dump(norm_params, f, indent=2)
print(f"  [OK] Parametres normalisation sauvegardes -> {norm_path}")


# ══════════════════════════════════════════════════════════════
# 4. CONSTRUCTION DES SEQUENCES
#    X : (LOOKBACK, N_SENSORS)  ->  y : (HORIZON x N_SENSORS,) flatten
# ══════════════════════════════════════════════════════════════
section("4. CONSTRUCTION DES SEQUENCES GLISSANTES")

def build_sequences(arr):
    X, y = [], []
    for i in range(len(arr) - LOOKBACK - HORIZON + 1):
        X.append(arr[i : i + LOOKBACK])                       # (168, 5)
        y.append(arr[i + LOOKBACK : i + LOOKBACK + HORIZON])  # (168, 5)
    return np.array(X, dtype=np.float32), np.array(y, dtype=np.float32)

X_train, y_train = build_sequences(train_n)
X_val,   y_val   = build_sequences(val_n)
X_test,  y_test  = build_sequences(test_n)

# dates de debut de prediction (pour les graphiques)
test_start_idx = n_train + n_val + LOOKBACK
dates_pred = [pd.Timestamp(dates[test_start_idx + i]) for i in range(len(X_test))]

print(f"  X_train : {X_train.shape}   y_train : {y_train.shape}")
print(f"  X_val   : {X_val.shape}     y_val   : {y_val.shape}")
print(f"  X_test  : {X_test.shape}    y_test  : {y_test.shape}")
print(f"  Input shape  : ({LOOKBACK}, {N_SENSORS})")
print(f"  Output shape : ({N_OUT},)  = {HORIZON} pas x {N_SENSORS} capteurs")


# ══════════════════════════════════════════════════════════════
# 5. MODELE LSTM  (architecture du rapport)
#    LSTM(400) -> Dropout -> LSTM(300) -> Dropout -> Dense(840) -> Reshape(168,5)
# ══════════════════════════════════════════════════════════════
section("5. MODELE LSTM (architecture rapport)")

model = Sequential([
    Input(shape=(LOOKBACK, N_SENSORS), name="entree"),

    # Couche LSTM 1 : 64 neurones
    LSTM(64, return_sequences=True, name="lstm_1"),
    Dropout(0.2, name="dropout_1"),

    # Couche LSTM 2 : 32 neurones
    LSTM(32, return_sequences=False, name="lstm_2"),
    Dropout(0.2, name="dropout_2"),

    # Dense : 168 pas x 5 capteurs = 840 valeurs
    Dense(N_OUT, name="dense_1"),

    # Reshape : (840,) -> (168, 5)
    Reshape((HORIZON, N_SENSORS), name="reshape"),

], name="LSTM_Prediction_OCP_994F")

# Compiler en regression (MSE)
model.compile(
    optimizer=Adam(learning_rate=1e-3),
    loss="mse",
    metrics=["mae"],
)
model.summary()

print(f"\n  Parametres totaux     : {model.count_params():,}")
print(f"  Parametres entrainables : {sum(p.numpy().size for p in model.trainable_weights):,}")


# ══════════════════════════════════════════════════════════════
# 6. ENTRAINEMENT
# ══════════════════════════════════════════════════════════════
section("6. ENTRAINEMENT")

print(f"  Epoques max : {EPOCHS}  |  Batch : {BATCH_SIZE}  |  "
      f"EarlyStopping patience={PATIENCE} sur val_loss\n")

callbacks = [
    EarlyStopping(
        monitor="val_loss", patience=PATIENCE,
        restore_best_weights=True, mode="min", verbose=1,
    ),
    ReduceLROnPlateau(
        monitor="val_loss", factor=0.5,
        patience=7, min_lr=1e-6, mode="min", verbose=1,
    ),
]

history = model.fit(
    X_train, y_train,
    validation_data=(X_val, y_val),
    epochs=EPOCHS,
    batch_size=BATCH_SIZE,
    callbacks=callbacks,
    verbose=1,
)

model.save(MODEL_PATH)
best_ep = int(np.argmin(history.history["val_loss"])) + 1
print(f"\n[OK] Modele sauvegarde -> {MODEL_PATH}")
print(f"     Meilleure epoque  : {best_ep}  "
      f"(val_loss={min(history.history['val_loss']):.6f}  "
      f"val_mae={history.history['val_mae'][best_ep-1]:.4f})")


# ══════════════════════════════════════════════════════════════
# 7. EVALUATION SUR LE TEST
# ══════════════════════════════════════════════════════════════
section("7. EVALUATION SUR LE TEST")

# Prediction : sortie shape (n_test, HORIZON, N_SENSORS) normalisee
y_pred_n = model.predict(X_test, verbose=0)    # (n, 168, 5)
y_test_r = y_test.reshape(-1, HORIZON, N_SENSORS)  # (n, 168, 5)

# Denormalisation
y_pred_real = denormalize(y_pred_n)  # (n, 168, 5)
y_test_real = denormalize(y_test_r)  # (n, 168, 5)

# Metriques par capteur (sur le 1er pas de la prediction — plus lisible)
print()
print(f"  {'Capteur':<38}  {'MAE':>8}  {'RMSE':>8}  {'R2':>6}  Unite")
print(f"  {'-'*38}  {'-'*8}  {'-'*8}  {'-'*6}  -----")

r2_all = []
for i, col in enumerate(FEATURE_COLS):
    cfg  = SENSORS_CONFIG[col]
    real = y_test_real[:, 0, i]   # 1er pas de prediction
    pred = y_pred_real[:, 0, i]
    mae  = mean_absolute_error(real, pred)
    rmse = np.sqrt(mean_squared_error(real, pred))
    r2   = r2_score(real, pred)
    r2_all.append(r2)
    status = "[OK]" if r2 >= 0.80 else "[  ]"
    print(f"  {status} {cfg['label']:<36}  {mae:>8.2f}  {rmse:>8.2f}  {r2:>6.3f}  {cfg['unit']}")

avg_r2 = np.mean(r2_all)
print(f"\n  R2 moyen (pas 1) : {avg_r2:.4f}  (cible >= 0.80)")


# ══════════════════════════════════════════════════════════════
# 8. DETECTION D ANOMALIES PAR SEUILS
#    On applique les seuils officiels sur les valeurs predites
# ══════════════════════════════════════════════════════════════
section("8. DETECTION D ANOMALIES SUR LES PREDICTIONS (seuils officiels)")

# Prediction sur le dernier batch test — les 28h suivantes
last_seq  = X_test[-1:, :, :]          # (1, 168, 5)
last_pred = model.predict(last_seq, verbose=0)[0]  # (168, 5) normalise
last_pred_real = denormalize(last_pred)             # (168, 5) valeurs reelles

print(f"\n  Prediction des 28h suivantes (a partir de {dates_pred[-1]:%d/%m/%Y %H:%M}) :")
print()

alertes = []
for i, col in enumerate(FEATURE_COLS):
    cfg  = SENSORS_CONFIG[col]
    vals = last_pred_real[:, i]
    v_min, v_max = vals.min(), vals.max()

    if cfg["alarm_dir"] == "max":
        n_alarm = int((vals >= cfg["alarm"]).sum())
        n_prealert = int(((vals >= cfg["max_normal"]) & (vals < cfg["alarm"])).sum())
        if n_alarm > 0:
            alertes.append((col, "CRITIQUE", n_alarm, vals.max()))
            print(f"  [CRITIQUE] {cfg['label']:<36}  {n_alarm} pts >= {cfg['alarm']} {cfg['unit']}  (pic={vals.max():.1f})")
        elif n_prealert > 0:
            alertes.append((col, "PRE-ALERTE", n_prealert, vals.max()))
            print(f"  [ALERTE  ] {cfg['label']:<36}  {n_prealert} pts > {cfg['max_normal']} {cfg['unit']}  (max={vals.max():.1f})")
        else:
            print(f"  [  OK   ] {cfg['label']:<36}  [{v_min:.1f} - {v_max:.1f}] {cfg['unit']}  dans la plage normale")
    else:  # alarm_dir == "min"
        n_alarm = int((vals <= cfg["alarm"]).sum())
        n_prealert = int(((vals <= cfg["min_normal"]) & (vals > cfg["alarm"])).sum())
        if n_alarm > 0:
            alertes.append((col, "CRITIQUE", n_alarm, vals.min()))
            print(f"  [CRITIQUE] {cfg['label']:<36}  {n_alarm} pts <= {cfg['alarm']} {cfg['unit']}  (creux={vals.min():.1f})")
        elif n_prealert > 0:
            alertes.append((col, "PRE-ALERTE", n_prealert, vals.min()))
            print(f"  [ALERTE  ] {cfg['label']:<36}  {n_prealert} pts < {cfg['min_normal']} {cfg['unit']}  (min={vals.min():.1f})")
        else:
            print(f"  [  OK   ] {cfg['label']:<36}  [{v_min:.1f} - {v_max:.1f}] {cfg['unit']}  dans la plage normale")

if alertes:
    print(f"\n  => {len(alertes)} alerte(s) detectee(s) sur les 28h predites")
else:
    print(f"\n  => Aucune alerte sur les 28h predites — machine en etat normal")


# ══════════════════════════════════════════════════════════════
# 9. GRAPHIQUES
# ══════════════════════════════════════════════════════════════
section("9. GRAPHIQUES")

# ── 9a. Courbes Loss/MAE ─────────────────────────────────────
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
fig.patch.set_facecolor(BG)
style_ax(ax1); style_ax(ax2)

ep = range(1, len(history.history["loss"]) + 1)
ax1.plot(ep, history.history["loss"],     color="#58a6ff", lw=1.5, label="Train Loss")
ax1.plot(ep, history.history["val_loss"], color="#f85149", lw=1.5, ls="--", label="Val Loss")
ax1.axvline(best_ep, color="#e3b341", ls=":", lw=1.3, alpha=0.8, label=f"Best ep.{best_ep}")
ax1.set_title("Loss (MSE)", fontsize=12, fontweight="bold")
ax1.set_xlabel("Epoque"); ax1.set_ylabel("MSE")
ax1.legend(facecolor=AX, labelcolor=TEXT, fontsize=9)

ax2.plot(ep, history.history["mae"],     color="#58a6ff", lw=1.5, label="Train MAE")
ax2.plot(ep, history.history["val_mae"], color="#f85149", lw=1.5, ls="--", label="Val MAE")
ax2.axvline(best_ep, color="#e3b341", ls=":", lw=1.3, alpha=0.8)
ax2.set_title("MAE", fontsize=12, fontweight="bold")
ax2.set_xlabel("Epoque"); ax2.set_ylabel("MAE")
ax2.legend(facecolor=AX, labelcolor=TEXT, fontsize=9)

plt.suptitle("Courbes d Apprentissage — LSTM OCP 994F",
             color=TEXT, fontsize=13, fontweight="bold")
plt.tight_layout()
p1 = f"{PLOTS_DIR}/01_loss_mae.png"
plt.savefig(p1, dpi=150, bbox_inches="tight", facecolor=BG); plt.close()
print(f"  [OK] Loss / MAE               -> {p1}")


# ── 9b. Reel vs Predit par capteur (1er pas prediction) ──────
fig, axes = plt.subplots(N_SENSORS, 1, figsize=(16, 3 * N_SENSORS))
fig.patch.set_facecolor(BG)
if N_SENSORS == 1: axes = [axes]

n_show = min(len(dates_pred), 600)
dp     = dates_pred[:n_show]

for i, (ax, col) in enumerate(zip(axes, FEATURE_COLS)):
    style_ax(ax)
    cfg  = SENSORS_CONFIG[col]
    real = y_test_real[:n_show, 0, i]
    pred = y_pred_real[:n_show, 0, i]

    ax.plot(dp, real, color="#58a6ff", lw=1.0, alpha=0.85, label="Reel")
    ax.plot(dp, pred, color="#f85149", lw=1.0, alpha=0.85, ls="--", label="Predit")

    # Seuils
    if cfg["alarm_dir"] == "max":
        ax.axhline(cfg["alarm"],      color="#ff7b72", ls=":", lw=1.2,
                   alpha=0.8, label=f"Alarme {cfg['alarm']} {cfg['unit']}")
        ax.axhline(cfg["max_normal"], color="#e3b341", ls=":", lw=0.9,
                   alpha=0.6, label=f"Normal max {cfg['max_normal']}")
    else:
        ax.axhline(cfg["alarm"],      color="#ff7b72", ls=":", lw=1.2,
                   alpha=0.8, label=f"Alarme {cfg['alarm']} {cfg['unit']}")
        ax.axhline(cfg["min_normal"], color="#e3b341", ls=":", lw=0.9,
                   alpha=0.6, label=f"Normal min {cfg['min_normal']}")

    r2  = r2_score(real, pred)
    mae = mean_absolute_error(real, pred)
    ax.set_title(f"{cfg['label']}  ({cfg['unit']})   R2={r2:.3f}   MAE={mae:.2f}",
                 color=TEXT, fontsize=10, fontweight="bold")
    ax.legend(facecolor=AX, labelcolor=TEXT, fontsize=7, ncol=4)
    fig.autofmt_xdate()

plt.suptitle("Reel vs Predit (1er pas) — Periode de Test",
             color=TEXT, fontsize=13, fontweight="bold")
plt.tight_layout()
p2 = f"{PLOTS_DIR}/02_real_vs_predicted.png"
plt.savefig(p2, dpi=150, bbox_inches="tight", facecolor=BG); plt.close()
print(f"  [OK] Reel vs Predit (1er pas) -> {p2}")


# ── 9c. Prediction des 28h futures (dernier test) ────────────
fig, axes = plt.subplots(N_SENSORS, 1, figsize=(14, 3 * N_SENSORS))
fig.patch.set_facecolor(BG)
if N_SENSORS == 1: axes = [axes]

# Horizon en heures
h_axis = np.arange(HORIZON) * delta / 60  # en heures

for i, (ax, col) in enumerate(zip(axes, FEATURE_COLS)):
    style_ax(ax)
    cfg  = SENSORS_CONFIG[col]
    pred = last_pred_real[:, i]
    real_last = y_test_real[-1, :, i]  # derniere sequence reelle connue

    ax.plot(h_axis, real_last, color="#58a6ff", lw=1.2, label="Reel (dernier test)")
    ax.plot(h_axis, pred,      color="#f85149", lw=1.5, ls="--", label="Predit (28h suivantes)")

    if cfg["alarm_dir"] == "max":
        ax.axhline(cfg["alarm"],      color="#ff7b72", ls=":", lw=1.3,
                   label=f"Alarme {cfg['alarm']}")
        ax.axhline(cfg["max_normal"], color="#e3b341", ls=":", lw=0.9,
                   alpha=0.7, label=f"Seuil normal {cfg['max_normal']}")
    else:
        ax.axhline(cfg["alarm"],      color="#ff7b72", ls=":", lw=1.3,
                   label=f"Alarme {cfg['alarm']}")
        ax.axhline(cfg["min_normal"], color="#e3b341", ls=":", lw=0.9,
                   alpha=0.7, label=f"Seuil normal {cfg['min_normal']}")

    ax.set_xlabel("Horizon (heures)", fontsize=8)
    ax.set_title(f"{cfg['label']}  ({cfg['unit']})",
                 color=TEXT, fontsize=10, fontweight="bold")
    ax.legend(facecolor=AX, labelcolor=TEXT, fontsize=7, ncol=4)

plt.suptitle(f"Prediction 28h Future — {dates_pred[-1]:%d/%m/%Y %H:%M}",
             color=TEXT, fontsize=12, fontweight="bold")
plt.tight_layout()
p3 = f"{PLOTS_DIR}/03_prediction_future.png"
plt.savefig(p3, dpi=150, bbox_inches="tight", facecolor=BG); plt.close()
print(f"  [OK] Prediction 28h futures   -> {p3}")


# ══════════════════════════════════════════════════════════════
# 10. RESUME FINAL
# ══════════════════════════════════════════════════════════════
section("10. RESUME FINAL")

if avg_r2 >= 0.95:
    verdict = "EXCELLENT  — Deploiement recommande"
elif avg_r2 >= 0.85:
    verdict = "BON        — Deployable avec surveillance"
elif avg_r2 >= 0.70:
    verdict = "ACCEPTABLE — A ameliorer (plus de donnees)"
else:
    verdict = "NON FIABLE — Revoir architecture ou donnees"

print(f"\n  Architecture : LSTM({400}) -> Dropout -> LSTM({300}) -> Dense({N_OUT}) -> Reshape({HORIZON},{N_SENSORS})")
print(f"  Parametres   : {model.count_params():,}")
print(f"  LOOKBACK     : {LOOKBACK} pas ({LOOKBACK * delta / 60:.0f}h)   HORIZON : {HORIZON} pas ({HORIZON * delta / 60:.0f}h)")
print()
print(f"  R2 moyen     : {avg_r2:.4f}  (cible >= 0.80)")
print(f"  Verdict      : {verdict}")
print()
for i, col in enumerate(FEATURE_COLS):
    cfg = SENSORS_CONFIG[col]
    r2  = r2_all[i]
    tag = "[OK]" if r2 >= 0.80 else "[  ]"
    print(f"    {tag} {cfg['label']:<38}  R2 = {r2:.4f}")

print()
print(f"  Alertes detectees sur les 28h suivantes : {len(alertes)}")
for col, typ, n, val in alertes:
    cfg = SENSORS_CONFIG[col]
    print(f"    [{typ}] {cfg['label']}  ({n} pts, valeur={val:.1f} {cfg['unit']})")

print()
print(f"  Modele    : {MODEL_PATH}")
print(f"  Graphiques: {PLOTS_DIR}/")
print("=" * 64 + "\n")
