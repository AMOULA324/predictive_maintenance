# 🚜 Système de Maintenance Prédictive OCP
## Diagnostic et Détection des Défaillances des Capteurs d'Engins Miniers

---

## 📁 Structure du Projet

```
projet_ocp/
├── backend/                   ← API Python (FastAPI)
│   ├── main.py                ← Point d'entrée de l'API
│   ├── requirements.txt       ← Dépendances Python
│   ├── routers/
│   │   ├── upload.py          ← Upload des fichiers Excel
│   │   ├── defaut.py          ← Détection des défauts et seuils
│   │   ├── prediction.py      ← Prédiction LSTM
│   │   ├── health.py          ← Indicateur santé de l'engin
│   │   └── sensors.py        ← Config capteurs + troubleshooting
│   └── utils/
│       ├── thresholds.py      ← Seuils Min/Max et base de pannes
│       ├── data_processing.py ← Nettoyage et traitement des données
│       └── lstm_model.py      ← Modèle LSTM TensorFlow
│
└── frontend/                  ← Interface React
    ├── index.html
    ├── vite.config.js
    ├── package.json
    └── src/
        ├── App.jsx            ← Routeur principal
        ├── main.jsx
        ├── services/
        │   └── api.js         ← Appels vers le backend
        ├── components/
        │   └── Navbar.jsx     ← Barre de navigation
        └── pages/
            ├── FilesPage.jsx            ← Upload fichiers (Fig. 26)
            ├── DefautPage.jsx           ← Détection défauts (Fig. 27-29)
            ├── PredictionFilesPage.jsx  ← Sélection prédiction (Fig. 30)
            ├── PredictionPage.jsx       ← Prédiction LSTM (Fig. 31-32)
            ├── HealthPage.jsx           ← Indicateur santé (Fig. 34)
            └── TroubleshootingPage.jsx  ← Root causes (Fig. 33)
```

---

## 🚀 Installation et Démarrage

### 1. Cloner / copier le projet

### 2. Démarrer le Backend (Python)

```bash
# Aller dans le dossier backend
cd projet_ocp/backend

# Créer un environnement virtuel (recommandé)
python -m venv venv

# Activer l'environnement
# Windows :
venv\Scripts\activate
# Mac / Linux :
source venv/bin/activate

# Installer les dépendances
pip install -r requirements.txt

# Démarrer le serveur API
uvicorn main:app --reload --port 8000
```

L'API sera disponible sur : http://localhost:8000
Documentation auto : http://localhost:8000/docs

### 3. Démarrer le Frontend (React)

```bash
# Dans un NOUVEAU terminal
cd projet_ocp/frontend

# Installer les dépendances Node.js
npm install

# Démarrer l'application
npm run dev
```

L'application sera disponible sur : http://localhost:3000

---

## 📊 Utilisation

### Étape 1 — Uploader des fichiers
- Page "Fichiers" → Sélectionner vos fichiers Excel (.xlsx)
- Le fichier doit contenir une colonne "Date" et les colonnes capteurs
- Cliquer "Uploader" puis "Défaut" ou "Visualiser"

### Étape 2 — Analyser les défauts
- Page "Défaut" → Affiche automatiquement les capteurs hors seuil
- Cliquer sur un capteur pour voir son graphique historique
- Les notifications apparaissent à droite pour les alertes critiques

### Étape 3 — Prédiction
- Page "Fichiers Prédiction" → Uploader les fichiers de prédiction
- Page "Prédiction" → Lance le modèle LSTM (ou simulation si TF non installé)
- Cliquer sur un capteur pour voir le graphique prédit vs réel

### Étape 4 — Santé de l'engin
- Page "Indicateur Santé" → Couleur du camion = état global
- Rouge = problème critique | Orange = attention | Vert = normal

---

## 🧠 Pour entraîner le modèle LSTM (optionnel)

```bash
# Dans Google Colab ou en local avec TensorFlow installé :
pip install tensorflow

# Dans Python :
from utils.data_processing import load_excel_file, normalize_data, prepare_sequences
from utils.lstm_model import train_model
import pandas as pd

df = load_excel_file("votre_fichier.xlsx")
columns = ["Régime moteur", "Pression huile moteur", ...]
data, params = normalize_data(df, columns)
X, y = prepare_sequences(data)

# Split 70/20/10
n = len(X)
X_train, y_train = X[:int(n*0.7)], y[:int(n*0.7)]

model, history = train_model(X_train, y_train, n_features=len(columns))
# Le modèle est sauvegardé automatiquement dans saved_model/lstm_model.h5
```

---

## ⚙️ Adapter les seuils des capteurs

Modifiez le fichier `backend/utils/thresholds.py` :

```python
SENSORS_CONFIG = {
    "Régime moteur": {
        "unit": "Tr/min",
        "min": 700,      # ← Seuil minimum
        "max": 1800,     # ← Seuil maximum
        "criticality": 1 # 1=rouge, 2=orange, 3=gris
    },
    ...
}
```

---

## 🔧 Technologies utilisées

| Composant   | Technologie           |
|-------------|----------------------|
| Backend API | Python + FastAPI      |
| ML / IA     | TensorFlow / Keras (LSTM) |
| Data        | Pandas + NumPy        |
| Frontend    | React + Vite          |
| Graphiques  | Recharts              |
| Navigation  | React Router v6       |
