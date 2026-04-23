# ============================================================
# utils/thresholds.py
# Seuils officiels CHARGEUSE 994 F1
# Source : seuils_min_max.xlsx fourni par le responsable
# ============================================================

# ─────────────────────────────────────────────────────────────
# Noms de colonnes tels qu ils apparaissent dans capteurs.xlsx
# apres nettoyage (header=1, colonnes renommees)
# ─────────────────────────────────────────────────────────────
FEATURE_COLS = [
    "Regime_moteur",
    "Pression_huile",
    "Temp_ech_gauche",
    "Temp_ech_droit",
    "Temp_refroid",
]

LABEL_COL = "Label"

# ─────────────────────────────────────────────────────────────
# Labels
# ─────────────────────────────────────────────────────────────
LABEL_NAMES = {
    0: "Normal",
    1: "Pre-alerte",
    2: "Anomalie",
    3: "Critique",
}

LABEL_COLORS = {
    0: "#22c55e",   # vert
    1: "#f5a623",   # orange
    2: "#ef4444",   # rouge
    3: "#7c3aed",   # violet
}

# ─────────────────────────────────────────────────────────────
# Seuils officiels par capteur
#   min_abs    : valeur minimale physiquement possible
#   min_normal : limite basse zone normale (en dessous = pre-alerte)
#   max_normal : limite haute zone normale (au dessus = pre-alerte)
#   alarm      : seuil officiel declenchant une alarme
#   unit       : unite de mesure
# ─────────────────────────────────────────────────────────────
SENSORS_CONFIG = {
    "Regime_moteur": {
        "label":      "Regime moteur",
        "unit":       "Tr/min",
        "min_abs":    575,
        "min_normal": 750,
        "max_normal": 1730,
        "alarm":      1750,       # > 1750 : suregime
        "alarm_dir":  "max",      # alarme si valeur > alarm
        "criticality": 1,
    },
    "Pression_huile": {
        "label":      "Pression huile moteur",
        "unit":       "kPa",
        "min_abs":    1,
        "min_normal": 275,        # 275 kPa en charge (seuil le plus restrictif)
        "max_normal": 625,
        "alarm":      140,        # < 140 kPa au ralenti / < 275 kPa en charge
        "alarm_dir":  "min",      # alarme si valeur < alarm
        "criticality": 1,
    },
    "Temp_ech_gauche": {
        "label":      "Temperature echappement gauche",
        "unit":       "deg C",
        "min_abs":    30,
        "min_normal": 250,
        "max_normal": 540,
        "alarm":      600,        # > 600 deg C
        "alarm_dir":  "max",
        "criticality": 1,
    },
    "Temp_ech_droit": {
        "label":      "Temperature echappement droit",
        "unit":       "deg C",
        "min_abs":    30,
        "min_normal": 255,
        "max_normal": 555,
        "alarm":      600,        # > 600 deg C
        "alarm_dir":  "max",
        "criticality": 1,
    },
    "Temp_refroid": {
        "label":      "Temperature liquide refroidissement",
        "unit":       "deg C",
        "min_abs":    15,
        "min_normal": 75,
        "max_normal": 102,
        "alarm":      107,        # >= 107 deg C : signal principal echauffement
        "alarm_dir":  "max",
        "criticality": 1,
    },
}

# ─────────────────────────────────────────────────────────────
# Causes racines et recommandations par type de panne
# ─────────────────────────────────────────────────────────────
TROUBLESHOOTING_DB = {
    "echauffement moteur thermique": {
        "titre": "Echauffement Moteur Thermique — Chargeuse 994F",
        "causes": [
            {
                "id": 1,
                "titre": "Niveau bas liquide refroidissement",
                "causes_racines": ["Niveau bas de liquide de refroidissement"],
                "recommandations": ["Ajouter du liquide de refroidissement"],
                "outils": ["Indicateur niveau eau radiateur / visuel voyant"],
            },
            {
                "id": 2,
                "titre": "Qualite liquide refroidissement",
                "causes_racines": ["Liquide degrade ou contamine"],
                "recommandations": ["Verifier et remplacer le liquide"],
                "outils": ["Test liquide de refroidissement"],
            },
            {
                "id": 3,
                "titre": "Presence d air dans le circuit",
                "causes_racines": ["Air dans le circuit de refroidissement"],
                "recommandations": ["Purger le circuit"],
                "outils": ["Procedure de purge"],
            },
            {
                "id": 4,
                "titre": "Radiateur bouche ou endommage",
                "causes_racines": ["Radiateur obstrue"],
                "recommandations": ["Nettoyer ou remplacer le radiateur"],
                "outils": ["Inspection visuelle / nettoyage haute pression"],
            },
            {
                "id": 5,
                "titre": "Fuite dans le circuit",
                "causes_racines": ["Fuite liquide refroidissement"],
                "recommandations": ["Localiser et reparer la fuite"],
                "outils": ["Test de pression du circuit"],
            },
            {
                "id": 6,
                "titre": "Pompe a eau ou thermostat defaillant",
                "causes_racines": ["Pompe a eau usee", "Thermostat bloque"],
                "recommandations": ["Verifier la pompe a eau", "Remplacer le thermostat"],
                "outils": ["Controle debit pompe a eau"],
            },
        ],
    },
    "pression huile basse": {
        "titre": "Pression Huile Moteur Basse",
        "causes": [
            {
                "id": 1,
                "titre": "Niveau d huile bas",
                "causes_racines": ["Niveau d huile insuffisant"],
                "recommandations": ["Completer le niveau d huile"],
                "outils": ["Jauge d huile / visuel"],
            },
            {
                "id": 2,
                "titre": "Filtre a huile colmate",
                "causes_racines": ["Filtre a huile sature"],
                "recommandations": ["Remplacer le filtre a huile"],
                "outils": ["Cle filtre / pression differentielle"],
            },
            {
                "id": 3,
                "titre": "Pompe a huile defectueuse",
                "causes_racines": ["Pompe a huile usee ou endommagee"],
                "recommandations": ["Revision ou remplacement de la pompe"],
                "outils": ["Manometre de pression huile"],
            },
        ],
    },
}
