# =============================================================================
# MAINTENANCE PRÉDICTIVE — CHARGEUSE MINIÈRE CAT 994F
# Modèle CNN + LSTM pour prédiction multi-step des capteurs
# 
# Auteur : OCP — Système de Maintenance Prédictive
# Compatible : Google Colab / Python 3.8+
# =============================================================================

# ─────────────────────────────────────────────────────────────────────────────
# ÉTAPE 0 — Installation des dépendances (décommentez si nécessaire dans Colab)
# ─────────────────────────────────────────────────────────────────────────────
# !pip install tensorflow pandas numpy matplotlib scikit-learn openpyxl seaborn

import warnings
warnings.filterwarnings('ignore')

# ─────────────────────────────────────────────────────────────────────────────
# ÉTAPE 1 — Importation des bibliothèques
# ─────────────────────────────────────────────────────────────────────────────
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
from datetime import timedelta

# Machine Learning
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error

# Deep Learning
import tensorflow as tf
from tensorflow.keras.models import Sequential, Model
from tensorflow.keras.layers import (
    Conv1D, MaxPooling1D, LSTM, Dense, Dropout,
    Flatten, Reshape, Input, BatchNormalization
)
from tensorflow.keras.callbacks import (
    EarlyStopping, ReduceLROnPlateau, ModelCheckpoint
)
from tensorflow.keras.optimizers import Adam

# Style graphique
plt.rcParams.update({
    'figure.facecolor': '#0a0c10',
    'axes.facecolor':   '#111318',
    'axes.edgecolor':   '#2a2f3e',
    'axes.labelcolor':  '#8892a4',
    'xtick.color':      '#4a5568',
    'ytick.color':      '#4a5568',
    'text.color':       '#c9d1e0',
    'grid.color':       '#1c2030',
    'grid.linestyle':   '--',
    'grid.alpha':       0.5,
    'figure.figsize':   (16, 5),
    'font.size':        11,
})
COLORS = ['#f5a623', '#3b82f6', '#22c55e', '#ef4444', '#a855f7', '#06b6d4']

print("✅ Bibliothèques chargées")
print(f"   TensorFlow : {tf.__version__}")
print(f"   Numpy      : {np.__version__}")
print(f"   Pandas     : {pd.__version__}")


# =============================================================================
# SECTION 1 — CONFIGURATION GLOBALE
# =============================================================================
# ─── Paramètres du modèle ────────────────────────────────────────────────────
CONFIG = {
    # Données
    'file_path':   'capteurs10.xlsx',   # Chemin du fichier Excel
    'date_col':    'Date',              # Colonne date

    # Noms des colonnes dans votre fichier
    # Adaptez si vos colonnes ont des noms différents
    'sensor_cols': [
        'Régime moteur',
        'Pression huile moteur',
        'Température échappement gauche',
        'Température échappement Droit',
        'Température liquide refroidissement',
    ],

    # Aliasing — noms courts pour les graphiques
    'sensor_labels': [
        'Régime moteur (Tr/min)',
        'Pression huile (KPA)',
        'Temp. éch. gauche (°C)',
        'Temp. éch. droite (°C)',
        'Temp. refroidissement (°C)',
    ],

    # Seuils d'alerte (min, max) par capteur — ajustez selon specs machine
    'thresholds': {
        'Régime moteur':                       {'min': 700,  'max': 1800},
        'Pression huile moteur':               {'min': 350,  'max': 550},
        'Température échappement gauche':      {'min': 100,  'max': 500},
        'Température échappement Droit':       {'min': 100,  'max': 500},
        'Température liquide refroidissement': {'min': 70,   'max': 100},
    },

    # Séquence temporelle
    'window_size':    168,     # Fenêtre d'entrée : 168 × 10min = 28h
    'freq_minutes':   10,      # Fréquence d'échantillonnage en minutes

    # Prédiction 2 semaines
    # 2 semaines × 7 jours × 24h × 6 mesures/h = 2016 pas
    'horizon_weeks':  2,
    'horizon_steps':  2016,    # = 2 semaines × 7 × 24 × 6

    # Découpage des données
    'train_ratio': 0.70,
    'val_ratio':   0.15,
    'test_ratio':  0.15,

    # Entraînement
    'batch_size':  64,
    'epochs':      100,
    'lr':          0.001,
    'patience':    10,         # EarlyStopping patience

    # Prédiction récursive (pas par pas)
    'recursive_step': 1,       # Prédire 1 pas à la fois en récursif
}

N_FEATURES   = len(CONFIG['sensor_cols'])
HORIZON      = CONFIG['horizon_steps']
WINDOW       = CONFIG['window_size']
FREQ_MIN     = CONFIG['freq_minutes']

print(f"\n⚙️  Configuration :")
print(f"   Capteurs       : {N_FEATURES}")
print(f"   Fenêtre entrée : {WINDOW} pas ({WINDOW * FREQ_MIN // 60:.0f} heures)")
print(f"   Horizon prédit : {HORIZON} pas = {CONFIG['horizon_weeks']} semaines")
print(f"   Données        : {CONFIG['file_path']}")


# =============================================================================
# SECTION 2 — CHARGEMENT ET NETTOYAGE DES DONNÉES
# =============================================================================
def load_and_clean(file_path: str, date_col: str, sensor_cols: list) -> pd.DataFrame:
    """
    Charge le fichier Excel, nettoie et prépare les données.

    Args:
        file_path  : chemin vers le fichier Excel
        date_col   : nom de la colonne date
        sensor_cols: liste des colonnes capteurs à utiliser

    Returns:
        DataFrame propre indexé par la date
    """
    print(f"\n📂 Chargement : {file_path}")
    df = pd.read_excel(file_path, parse_dates=[date_col])

    # 1. Garder uniquement les colonnes nécessaires
    cols_to_keep = [date_col] + [c for c in sensor_cols if c in df.columns]
    df = df[cols_to_keep].copy()

    print(f"   Colonnes chargées    : {list(df.columns)}")
    print(f"   Lignes initiales     : {len(df):,}")

    # 2. Trier par date
    df = df.sort_values(date_col).reset_index(drop=True)

    # 3. Identifier les valeurs manquantes
    missing = df[sensor_cols].isnull().sum()
    if missing.sum() > 0:
        print(f"   ⚠️  Valeurs manquantes : {missing.to_dict()}")
        # Interpolation linéaire pour les petits gaps
        df[sensor_cols] = df[sensor_cols].interpolate(method='linear', limit=5)
        # Remplissage forward/backward pour les bords
        df[sensor_cols] = df[sensor_cols].ffill().bfill()
    else:
        print("   ✅ Aucune valeur manquante")

    # 4. Supprimer les doublons de date
    df = df.drop_duplicates(subset=[date_col])

    # 5. Indexer par la date
    df = df.set_index(date_col)

    # 6. Statistiques descriptives
    print(f"\n📊 Statistiques des capteurs :")
    print(df.describe().round(2))
    print(f"\n   Période : {df.index.min()} → {df.index.max()}")
    print(f"   Durée   : {(df.index.max() - df.index.min()).days} jours")
    print(f"   Total   : {len(df):,} mesures")

    return df


# ─── Chargement réel ────────────────────────────────────────────────────────
# ⬇️ Si dans Colab, uploadez d'abord votre fichier puis exécutez
# from google.colab import files
# uploaded = files.upload()  # Choisir capteurs10.xlsx

df = load_and_clean(
    file_path   = CONFIG['file_path'],
    date_col    = CONFIG['date_col'],
    sensor_cols = CONFIG['sensor_cols']
)


# =============================================================================
# SECTION 3 — VISUALISATION DES DONNÉES BRUTES
# =============================================================================
def plot_raw_data(df: pd.DataFrame, sensor_cols: list, labels: list,
                  thresholds: dict):
    """Affiche les séries temporelles brutes avec les seuils d'alerte."""
    n = len(sensor_cols)
    fig, axes = plt.subplots(n, 1, figsize=(18, 3.5 * n), sharex=True)
    fig.suptitle('📊 Données Historiques des Capteurs — CAT 994F',
                 fontsize=14, fontweight='bold', color='#f0f2f7', y=1.01)

    for i, (col, label) in enumerate(zip(sensor_cols, labels)):
        if col not in df.columns:
            continue
        ax = axes[i]
        ax.plot(df.index, df[col], color=COLORS[i % len(COLORS)],
                linewidth=0.8, alpha=0.9, label='Valeur réelle')

        # Seuils
        thr = thresholds.get(col, {})
        if 'max' in thr:
            ax.axhline(thr['max'], color='#ef4444', linestyle='--',
                       linewidth=1.2, alpha=0.7, label=f'Seuil MAX ({thr["max"]})')
            ax.fill_between(df.index, df[col], thr['max'],
                            where=df[col] > thr['max'],
                            color='#ef4444', alpha=0.15)
        if 'min' in thr:
            ax.axhline(thr['min'], color='#f97316', linestyle='--',
                       linewidth=1.2, alpha=0.7, label=f'Seuil MIN ({thr["min"]})')

        ax.set_ylabel(label, fontsize=9)
        ax.legend(fontsize=8, loc='upper right')
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
        ax.grid(True, alpha=0.4)

    plt.tight_layout()
    plt.savefig('01_donnees_brutes.png', dpi=120, bbox_inches='tight',
                facecolor='#0a0c10')
    plt.show()
    print("✅ Graphique sauvegardé : 01_donnees_brutes.png")


plot_raw_data(df, CONFIG['sensor_cols'], CONFIG['sensor_labels'],
              CONFIG['thresholds'])


# ─── Matrice de corrélation ──────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(9, 7))
fig.patch.set_facecolor('#0a0c10')
corr = df[CONFIG['sensor_cols']].corr()
mask = np.triu(np.ones_like(corr, dtype=bool))
sns.heatmap(corr, annot=True, fmt='.2f', cmap='coolwarm',
            mask=mask, vmin=-1, vmax=1, ax=ax,
            linewidths=0.5, annot_kws={'size': 9})
ax.set_title('🔗 Corrélations entre capteurs', fontsize=12,
             color='#f0f2f7', pad=12)
ax.set_xticklabels(ax.get_xticklabels(), rotation=30, ha='right', fontsize=8)
ax.set_yticklabels(ax.get_yticklabels(), rotation=0, fontsize=8)
plt.tight_layout()
plt.savefig('02_correlations.png', dpi=120, bbox_inches='tight',
            facecolor='#0a0c10')
plt.show()
print("✅ Graphique sauvegardé : 02_correlations.png")


# =============================================================================
# SECTION 4 — PRÉTRAITEMENT : NORMALISATION + SÉQUENCES
# =============================================================================
def normalize(df: pd.DataFrame, sensor_cols: list):
    """
    Normalise les données entre 0 et 1 (MinMaxScaler).
    Retourne les données normalisées et le scaler (pour dénormaliser plus tard).
    """
    scaler = MinMaxScaler(feature_range=(0, 1))
    data   = df[sensor_cols].values
    scaled = scaler.fit_transform(data)
    print(f"\n🔢 Normalisation appliquée : {data.shape} → plage [0, 1]")
    return scaled, scaler


def create_sequences(data: np.ndarray, window: int, horizon: int,
                     step: int = 1):
    """
    Crée les paires (X, y) par fenêtre glissante.

    Args:
        data    : tableau normalisé (n_samples, n_features)
        window  : taille de la fenêtre d'entrée
        horizon : nombre de pas à prédire en sortie
        step    : pas de glissement de la fenêtre

    Returns:
        X : (n_seq, window, n_features)
        y : (n_seq, horizon, n_features)
    """
    X, y = [], []
    total = len(data) - window - horizon + 1
    for i in range(0, total, step):
        X.append(data[i : i + window])
        y.append(data[i + window : i + window + horizon])
    X = np.array(X)
    y = np.array(y)
    print(f"   Séquences créées : X{X.shape}  y{y.shape}")
    return X, y


def split_data(X: np.ndarray, y: np.ndarray,
               train_r: float, val_r: float):
    """Découpe X/y en train / validation / test."""
    n       = len(X)
    n_train = int(n * train_r)
    n_val   = int(n * val_r)

    X_train, y_train = X[:n_train],            y[:n_train]
    X_val,   y_val   = X[n_train:n_train+n_val], y[n_train:n_train+n_val]
    X_test,  y_test  = X[n_train+n_val:],      y[n_train+n_val:]

    print(f"\n✂️  Division des données :")
    print(f"   🟢 Train      : {len(X_train):,} séquences ({train_r*100:.0f}%)")
    print(f"   🟡 Validation : {len(X_val):,} séquences ({val_r*100:.0f}%)")
    print(f"   🔴 Test       : {len(X_test):,} séquences  (reste)")
    return X_train, y_train, X_val, y_val, X_test, y_test


# ─── Exécution du prétraitement ────────────────────────────────────────────
data_scaled, scaler = normalize(df, CONFIG['sensor_cols'])

# Horizon d'entraînement plus court pour accélérer (24h = 144 pas)
# On prédira 2 semaines en mode récursif à partir d'un modèle 1-pas
TRAIN_HORIZON = 144   # 24h — sortie du modèle pendant l'entraînement

X, y = create_sequences(data_scaled, WINDOW, TRAIN_HORIZON, step=1)

X_train, y_train, X_val, y_val, X_test, y_test = split_data(
    X, y, CONFIG['train_ratio'], CONFIG['val_ratio']
)


# =============================================================================
# SECTION 5 — CONSTRUCTION DU MODÈLE CNN + LSTM
# =============================================================================
def build_cnn_lstm(window: int, n_features: int, horizon: int,
                   cnn_filters: int = 64,
                   cnn_kernel: int  = 3,
                   lstm_units_1: int = 128,
                   lstm_units_2: int = 64,
                   dropout_rate: float = 0.2) -> tf.keras.Model:
    """
    Modèle hybride CNN + LSTM pour prédiction multi-step multivariée.

    Architecture :
        Input (window, n_features)
          ↓
        Conv1D(filters, kernel) + BatchNorm + MaxPooling1D
          ↓  Extraction de motifs locaux (features spatiales)
        Conv1D(filters*2, kernel) + BatchNorm + MaxPooling1D
          ↓  Abstraction de niveau supérieur
        LSTM(units_1, return_sequences=True) + Dropout
          ↓  Mémoire longue courte durée
        LSTM(units_2) + Dropout
          ↓  Compression temporelle
        Dense(horizon * n_features) → Reshape(horizon, n_features)
          ↓  Sortie multi-step multi-varié

    Args:
        window       : longueur de la fenêtre temporelle
        n_features   : nombre de capteurs (variables)
        horizon      : nombre de pas à prédire
        cnn_filters  : filtres Conv1D première couche
        cnn_kernel   : taille du kernel convolutif
        lstm_units_1 : neurones du premier LSTM
        lstm_units_2 : neurones du deuxième LSTM
        dropout_rate : taux de dropout

    Returns:
        model compilé (Adam, MSE)
    """
    model = Sequential([
        # ── Bloc CNN 1 : détection de motifs courts ──────────────────────
        Conv1D(
            filters     = cnn_filters,
            kernel_size = cnn_kernel,
            activation  = 'relu',
            padding     = 'same',
            input_shape = (window, n_features),
            name        = 'conv1d_1'
        ),
        BatchNormalization(name='bn_1'),
        MaxPooling1D(pool_size=2, name='maxpool_1'),
        Dropout(dropout_rate, name='dropout_conv1'),

        # ── Bloc CNN 2 : abstraction de niveau supérieur ─────────────────
        Conv1D(
            filters     = cnn_filters * 2,
            kernel_size = cnn_kernel,
            activation  = 'relu',
            padding     = 'same',
            name        = 'conv1d_2'
        ),
        BatchNormalization(name='bn_2'),
        MaxPooling1D(pool_size=2, name='maxpool_2'),
        Dropout(dropout_rate, name='dropout_conv2'),

        # ── Bloc LSTM 1 : capture des dépendances temporelles longues ────
        LSTM(
            units            = lstm_units_1,
            return_sequences = True,   # Transmet toute la séquence au LSTM suivant
            name             = 'lstm_1'
        ),
        Dropout(dropout_rate, name='dropout_lstm1'),

        # ── Bloc LSTM 2 : compression en vecteur contextuel ──────────────
        LSTM(
            units            = lstm_units_2,
            return_sequences = False,  # Retourne uniquement le dernier état
            name             = 'lstm_2'
        ),
        Dropout(dropout_rate, name='dropout_lstm2'),

        # ── Sortie : horizon × n_features valeurs prédites ───────────────
        Dense(
            units      = horizon * n_features,
            activation = 'linear',
            name       = 'dense_output'
        ),
        Reshape(
            (horizon, n_features),
            name = 'reshape_output'
        ),
    ], name='CNN_LSTM_Predictive')

    model.compile(
        optimizer = Adam(learning_rate=CONFIG['lr']),
        loss      = 'mse',
        metrics   = ['mae']
    )
    return model


# ─── Construction du modèle ─────────────────────────────────────────────────
model = build_cnn_lstm(
    window       = WINDOW,
    n_features   = N_FEATURES,
    horizon      = TRAIN_HORIZON,
    cnn_filters  = 64,
    cnn_kernel   = 3,
    lstm_units_1 = 128,
    lstm_units_2 = 64,
    dropout_rate = 0.2
)

print("\n🧠 Architecture du modèle :")
model.summary()

# Paramètres totaux
total_params = model.count_params()
print(f"\n   Paramètres totaux : {total_params:,}")


# =============================================================================
# SECTION 6 — ENTRAÎNEMENT
# =============================================================================
print("\n🎯 Démarrage de l'entraînement...")

# ─── Callbacks ──────────────────────────────────────────────────────────────
callbacks = [
    # Arrêt si pas d'amélioration depuis 'patience' époques
    EarlyStopping(
        monitor              = 'val_loss',
        patience             = CONFIG['patience'],
        restore_best_weights = True,
        verbose              = 1
    ),
    # Réduction du learning rate si plateau
    ReduceLROnPlateau(
        monitor  = 'val_loss',
        factor   = 0.5,
        patience = 5,
        min_lr   = 1e-6,
        verbose  = 1
    ),
    # Sauvegarde du meilleur modèle
    ModelCheckpoint(
        filepath         = 'best_cnn_lstm_994f.keras',
        monitor          = 'val_loss',
        save_best_only   = True,
        verbose          = 0
    ),
]

# ─── Entraînement ───────────────────────────────────────────────────────────
history = model.fit(
    X_train, y_train,
    validation_data = (X_val, y_val),
    epochs          = CONFIG['epochs'],
    batch_size      = CONFIG['batch_size'],
    callbacks       = callbacks,
    verbose         = 1
)

print(f"\n✅ Entraînement terminé — {len(history.history['loss'])} époques")


# ─── Courbes d'apprentissage ─────────────────────────────────────────────────
def plot_training_history(history):
    """Trace les courbes Loss et MAE pendant l'entraînement."""
    fig, axes = plt.subplots(1, 2, figsize=(16, 5))
    fig.suptitle('📉 Courbes d\'Entraînement — CNN + LSTM',
                 fontsize=13, color='#f0f2f7', fontweight='bold')

    metrics = [('loss', 'MSE Loss', COLORS[0]), ('mae', 'MAE', COLORS[1])]
    for ax, (metric, title, color) in zip(axes, metrics):
        ax.plot(history.history[metric],
                color=color, linewidth=1.8, label=f'Train {title}')
        ax.plot(history.history[f'val_{metric}'],
                color='#ef4444', linewidth=1.8, linestyle='--',
                label=f'Validation {title}')
        ax.set_title(title, color='#f0f2f7')
        ax.set_xlabel('Époque')
        ax.set_ylabel(title)
        ax.legend()
        ax.grid(True, alpha=0.3)
        # Marquer le minimum
        best_epoch = np.argmin(history.history[f'val_{metric}'])
        best_val   = history.history[f'val_{metric}'][best_epoch]
        ax.axvline(best_epoch, color='#22c55e', linestyle=':', alpha=0.6)
        ax.scatter([best_epoch], [best_val], color='#22c55e', s=60, zorder=5)
        ax.annotate(f'  Min val: {best_val:.5f} (ep.{best_epoch})',
                    (best_epoch, best_val),
                    fontsize=8, color='#22c55e')

    plt.tight_layout()
    plt.savefig('03_courbes_entrainement.png', dpi=120, bbox_inches='tight',
                facecolor='#0a0c10')
    plt.show()
    print("✅ Graphique sauvegardé : 03_courbes_entrainement.png")


plot_training_history(history)


# =============================================================================
# SECTION 7 — ÉVALUATION DU MODÈLE SUR LES DONNÉES DE TEST
# =============================================================================
def evaluate_model(model, X_test, y_test, scaler, sensor_cols, labels):
    """
    Évalue le modèle sur le jeu de test :
    - Prédit les valeurs
    - Dénormalise (retour aux vraies unités)
    - Calcule RMSE et MAE par capteur
    - Affiche un tableau récapitulatif

    Returns:
        pred_real : prédictions dénormalisées
        true_real : valeurs réelles dénormalisées
        metrics   : dict {capteur: {RMSE, MAE}}
    """
    print("\n📏 Évaluation sur les données de test...")
    pred_scaled = model.predict(X_test, verbose=0)   # (n, horizon, n_features)

    # Dénormalisation
    n, h, f = pred_scaled.shape
    pred_flat = pred_scaled.reshape(-1, f)
    true_flat = y_test.reshape(-1, f)
    pred_real = scaler.inverse_transform(pred_flat).reshape(n, h, f)
    true_real = scaler.inverse_transform(true_flat).reshape(n, h, f)

    # Métriques par capteur
    metrics = {}
    print(f"\n{'Capteur':<42} {'RMSE':>10} {'MAE':>10}")
    print("─" * 64)
    for i, (col, label) in enumerate(zip(sensor_cols, labels)):
        p = pred_real[:, :, i].flatten()
        t = true_real[:, :, i].flatten()
        rmse = np.sqrt(mean_squared_error(t, p))
        mae  = mean_absolute_error(t, p)
        metrics[col] = {'RMSE': round(rmse, 4), 'MAE': round(mae, 4)}
        print(f"  {label:<40} {rmse:>10.3f} {mae:>10.3f}")

    # RMSE global
    p_all = pred_real.reshape(-1, f)
    t_all = true_real.reshape(-1, f)
    global_rmse = np.sqrt(mean_squared_error(t_all, p_all))
    global_mae  = mean_absolute_error(t_all, p_all)
    print("─" * 64)
    print(f"  {'GLOBAL':<40} {global_rmse:>10.3f} {global_mae:>10.3f}")

    return pred_real, true_real, metrics


pred_real, true_real, eval_metrics = evaluate_model(
    model, X_test, y_test, scaler,
    CONFIG['sensor_cols'], CONFIG['sensor_labels']
)


# ─── Graphique : Réel vs Prédit (sur le test set) ─────────────────────────────
def plot_predictions_vs_real(pred_real, true_real, sensor_cols, labels,
                             n_samples: int = 200):
    """Compare les prédictions aux valeurs réelles sur les n_samples premiers pas."""
    n = len(sensor_cols)
    fig, axes = plt.subplots(n, 1, figsize=(18, 3.8 * n), sharex=True)
    fig.suptitle('📈 Prédictions vs Valeurs Réelles — Jeu de Test',
                 fontsize=13, color='#f0f2f7', fontweight='bold', y=1.01)

    for i, (col, label) in enumerate(zip(sensor_cols, labels)):
        ax  = axes[i]
        # On prend le premier horizon de chaque séquence = prediction 1-step ahead
        t   = true_real[:n_samples, 0, i]
        p   = pred_real[:n_samples, 0, i]
        x   = np.arange(len(t))

        ax.plot(x, t, color=COLORS[i % len(COLORS)],
                linewidth=1.2, alpha=0.9, label='Réel')
        ax.plot(x, p, color='#f5a623',
                linewidth=1.2, linestyle='--', alpha=0.85, label='Prédit')

        # Zone d'erreur
        ax.fill_between(x, t, p, alpha=0.12, color='#f5a623')

        # RMSE sur la fenêtre
        rmse = eval_metrics[col]['RMSE']
        ax.set_title(f"{label}  ·  RMSE={rmse:.3f}",
                     color='#f0f2f7', fontsize=10)
        ax.legend(fontsize=8, loc='upper right')
        ax.grid(True, alpha=0.3)

    plt.xlabel('Pas de temps (test set)')
    plt.tight_layout()
    plt.savefig('04_predictions_vs_reel.png', dpi=120, bbox_inches='tight',
                facecolor='#0a0c10')
    plt.show()
    print("✅ Graphique sauvegardé : 04_predictions_vs_reel.png")


plot_predictions_vs_real(pred_real, true_real,
                         CONFIG['sensor_cols'], CONFIG['sensor_labels'])


# =============================================================================
# SECTION 8 — PRÉDICTION SUR 2 SEMAINES (MÉTHODE RÉCURSIVE)
# =============================================================================
def predict_recursive(model, last_window: np.ndarray, scaler,
                      n_steps: int, n_features: int,
                      train_horizon: int) -> np.ndarray:
    """
    Prédiction récursive sur n_steps pas.

    Principe :
        t=0  : modèle(window[0:W])   → prédictions[0:H]
        t=H  : modèle(window[H:W+H]) → prédictions[H:2H]
        ...

    On glisse la fenêtre en ajoutant les prédictions précédentes.

    Args:
        model        : modèle CNN+LSTM entraîné
        last_window  : (window_size, n_features) — dernière fenêtre normalisée
        scaler       : MinMaxScaler pour dénormaliser
        n_steps      : nombre total de pas à prédire (2 semaines)
        n_features   : nombre de capteurs
        train_horizon: horizon utilisé à l'entraînement (sortie du modèle)

    Returns:
        predictions  : (n_steps, n_features) dénormalisées
    """
    print(f"\n🔮 Prédiction récursive : {n_steps} pas "
          f"({n_steps * FREQ_MIN // 60 / 24:.0f} jours)...")

    current_window = last_window.copy()   # (W, F)
    all_preds = []

    steps_done = 0
    while steps_done < n_steps:
        # Prédire train_horizon pas
        X_in  = current_window[np.newaxis, :, :]  # (1, W, F)
        pred  = model.predict(X_in, verbose=0)    # (1, H, F)
        chunk = pred[0]                            # (H, F)

        # Combien de pas prendre de ce chunk
        remaining = n_steps - steps_done
        take      = min(train_horizon, remaining)
        all_preds.append(chunk[:take])

        # Mettre à jour la fenêtre : enlever les take premiers, ajouter les prédictions
        current_window = np.vstack([current_window[take:], chunk[:take]])
        steps_done += take

        if steps_done % (train_horizon * 4) == 0:
            pct = steps_done / n_steps * 100
            print(f"   → {steps_done}/{n_steps} pas ({pct:.0f}%)")

    # Concaténer toutes les prédictions normalisées
    preds_scaled = np.vstack(all_preds)  # (n_steps, F)

    # Dénormaliser
    preds_real = scaler.inverse_transform(preds_scaled)  # (n_steps, F)

    print(f"   ✅ Prédiction terminée : {preds_real.shape}")
    return preds_real


# ─── Récupérer la dernière fenêtre des données ───────────────────────────────
last_window = data_scaled[-WINDOW:]   # (168, 5) — les 28 dernières heures

# ─── Prédire 2 semaines ─────────────────────────────────────────────────────
future_preds = predict_recursive(
    model        = model,
    last_window  = last_window,
    scaler       = scaler,
    n_steps      = HORIZON,
    n_features   = N_FEATURES,
    train_horizon= TRAIN_HORIZON
)

# ─── Construire l'axe temporel futur ─────────────────────────────────────────
last_date   = df.index[-1]
freq_str    = f"{FREQ_MIN}min"
future_dates = pd.date_range(
    start  = last_date + timedelta(minutes=FREQ_MIN),
    periods= HORIZON,
    freq   = freq_str
)
print(f"\n   Période prédite : {future_dates[0]} → {future_dates[-1]}")


# =============================================================================
# SECTION 9 — VISUALISATION DES PRÉDICTIONS 2 SEMAINES
# =============================================================================
def plot_future_predictions(df, future_dates, future_preds,
                            sensor_cols, labels, thresholds,
                            history_days: int = 7):
    """
    Affiche les prédictions 2 semaines avec :
    - Historique récent (history_days jours)
    - Prédictions (zones colorées)
    - Seuils d'alerte
    - Zones d'anomalie prédite

    Args:
        history_days : nombre de jours d'historique à afficher avant la prédiction
    """
    history_steps = history_days * 24 * (60 // FREQ_MIN)
    hist_df       = df[sensor_cols].iloc[-history_steps:]

    n   = len(sensor_cols)
    fig = plt.figure(figsize=(20, 4 * n))
    fig.suptitle(f'🔮 Prédiction 2 Semaines — {future_dates[0].strftime("%d/%m/%Y")} '
                 f'→ {future_dates[-1].strftime("%d/%m/%Y")}',
                 fontsize=14, color='#f0f2f7', fontweight='bold', y=1.01)

    anomalies_detected = {}

    for i, (col, label) in enumerate(zip(sensor_cols, labels)):
        ax = fig.add_subplot(n, 1, i + 1)

        # Historique
        ax.plot(hist_df.index, hist_df[col],
                color=COLORS[i % len(COLORS)], linewidth=1.2,
                alpha=0.9, label='Historique réel')

        # Ligne de séparation présent/futur
        ax.axvline(future_dates[0], color='#f5a623',
                   linestyle='--', linewidth=1.5, alpha=0.7, label='Maintenant')

        # Prédictions
        pv = future_preds[:, i]
        ax.plot(future_dates, pv, color='#f5a623',
                linewidth=1.5, alpha=0.9, label='Prédiction')

        # Bande de confiance (±5% de l'écart-type)
        std   = np.std(pv) * 0.5
        ax.fill_between(future_dates, pv - std, pv + std,
                        color='#f5a623', alpha=0.1)

        # Seuils
        thr = thresholds.get(col, {})
        anomaly_steps = []
        if 'max' in thr:
            ax.axhline(thr['max'], color='#ef4444', linestyle='--',
                       linewidth=1.2, alpha=0.7,
                       label=f'Seuil MAX = {thr["max"]}')
            # Zone de dépassement
            over = pv > thr['max']
            if over.any():
                ax.fill_between(future_dates, pv, thr['max'],
                                where=over, color='#ef4444', alpha=0.25,
                                label='⚠ Dépassement MAX')
                anomaly_steps.extend(np.where(over)[0].tolist())

        if 'min' in thr:
            ax.axhline(thr['min'], color='#f97316', linestyle=':',
                       linewidth=1.2, alpha=0.7,
                       label=f'Seuil MIN = {thr["min"]}')
            under = pv < thr['min']
            if under.any():
                ax.fill_between(future_dates, thr['min'], pv,
                                where=under, color='#f97316', alpha=0.25,
                                label='⚠ Dépassement MIN')
                anomaly_steps.extend(np.where(under)[0].tolist())

        anomalies_detected[col] = len(set(anomaly_steps))

        ax.set_ylabel(label, fontsize=9)
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m\n%H:%M'))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=2))
        ax.legend(fontsize=8, loc='upper right', ncol=3)
        ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig('05_prediction_2semaines.png', dpi=120, bbox_inches='tight',
                facecolor='#0a0c10')
    plt.show()
    print("✅ Graphique sauvegardé : 05_prediction_2semaines.png")

    return anomalies_detected


anomalies = plot_future_predictions(
    df, future_dates, future_preds,
    CONFIG['sensor_cols'], CONFIG['sensor_labels'],
    CONFIG['thresholds'],
    history_days=7
)


# =============================================================================
# SECTION 10 — RAPPORT DE DÉTECTION D'ANOMALIES
# =============================================================================
def print_anomaly_report(anomalies, future_preds, future_dates,
                         sensor_cols, labels, thresholds):
    """Génère un rapport texte des anomalies prédites."""
    print("\n" + "═" * 65)
    print("  📋 RAPPORT D'ANOMALIES PRÉDITES — 2 SEMAINES")
    print("═" * 65)
    print(f"  Période : {future_dates[0].strftime('%d/%m/%Y %H:%M')} "
          f"→ {future_dates[-1].strftime('%d/%m/%Y %H:%M')}")
    print("─" * 65)

    has_anomaly = False
    for i, (col, label) in enumerate(zip(sensor_cols, labels)):
        pv  = future_preds[:, i]
        thr = thresholds.get(col, {})
        issues = []

        if 'max' in thr:
            over_idx = np.where(pv > thr['max'])[0]
            if len(over_idx) > 0:
                first_dt = future_dates[over_idx[0]].strftime('%d/%m/%Y %H:%M')
                pct      = len(over_idx) / len(pv) * 100
                issues.append(f"⚠️  SEUIL MAX ({thr['max']}) dépassé "
                               f": {len(over_idx)} pas ({pct:.1f}%) "
                               f"— Premier : {first_dt}")
                has_anomaly = True

        if 'min' in thr:
            under_idx = np.where(pv < thr['min'])[0]
            if len(under_idx) > 0:
                first_dt = future_dates[under_idx[0]].strftime('%d/%m/%Y %H:%M')
                pct      = len(under_idx) / len(pv) * 100
                issues.append(f"⚠️  SEUIL MIN ({thr['min']}) dépassé "
                               f": {len(under_idx)} pas ({pct:.1f}%) "
                               f"— Premier : {first_dt}")
                has_anomaly = True

        print(f"\n  📡 {label}")
        print(f"     Min prédit : {pv.min():.2f}  |  "
              f"Max prédit : {pv.max():.2f}  |  "
              f"Moy. : {pv.mean():.2f}")
        if issues:
            for issue in issues:
                print(f"     {issue}")
        else:
            print(f"     ✅ Aucun dépassement de seuil prévu")

    print("\n" + "═" * 65)
    if has_anomaly:
        print("  🔴 CONCLUSION : Des anomalies sont prévues — Inspection recommandée")
    else:
        print("  🟢 CONCLUSION : Aucune anomalie prévue sur les 2 semaines")
    print("═" * 65)


print_anomaly_report(
    anomalies, future_preds, future_dates,
    CONFIG['sensor_cols'], CONFIG['sensor_labels'],
    CONFIG['thresholds']
)


# =============================================================================
# SECTION 11 — RÉSUMÉ FINAL DES PERFORMANCES
# =============================================================================
print("\n" + "═" * 65)
print("  🏁 RÉSUMÉ FINAL — PERFORMANCES DU MODÈLE CNN+LSTM")
print("═" * 65)
print(f"  Architecture    : Conv1D × 2  +  LSTM × 2  +  Dense")
print(f"  Paramètres      : {model.count_params():,}")
print(f"  Fenêtre entrée  : {WINDOW} pas ({WINDOW * FREQ_MIN // 60}h)")
print(f"  Horizon entraîn.: {TRAIN_HORIZON} pas ({TRAIN_HORIZON * FREQ_MIN // 60}h)")
print(f"  Horizon prédit  : {HORIZON} pas ({CONFIG['horizon_weeks']} semaines)")
print(f"  Méthode prédict : Récursive (glissement de fenêtre)")
print()
print(f"  {'Capteur':<42} {'RMSE':>8} {'MAE':>8}")
print("  " + "─" * 60)
for col, label in zip(CONFIG['sensor_cols'], CONFIG['sensor_labels']):
    m = eval_metrics.get(col, {})
    print(f"  {label:<42} {m.get('RMSE',0):>8.3f} {m.get('MAE',0):>8.3f}")
print("═" * 65)


# =============================================================================
# SECTION 12 — SAUVEGARDE
# =============================================================================
# Modèle
model.save('cnn_lstm_994f_final.keras')
print("\n💾 Modèle sauvegardé : cnn_lstm_994f_final.keras")

# Prédictions en CSV
pred_df = pd.DataFrame(
    future_preds,
    index   = future_dates,
    columns = CONFIG['sensor_cols']
)
pred_df.index.name = 'Datetime'
pred_df.to_csv('predictions_2semaines.csv')
print("📄 Prédictions sauvegardées : predictions_2semaines.csv")

# Métriques en CSV
metrics_df = pd.DataFrame(eval_metrics).T
metrics_df.to_csv('metriques_evaluation.csv')
print("📊 Métriques sauvegardées : metriques_evaluation.csv")

# Téléchargement depuis Colab (décommentez si nécessaire)
# from google.colab import files
# files.download('cnn_lstm_994f_final.keras')
# files.download('predictions_2semaines.csv')
# files.download('metriques_evaluation.csv')

print("\n🎉 Script terminé avec succès !")
