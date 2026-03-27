# ============================================================
# utils/thresholds.py
# Configuration des seuils et capteurs
# ============================================================

# ──────────────────────────────────────────────────────────
# Définition des capteurs et leurs seuils (min / max)
# Adapte ces valeurs selon les spécifications de la machine
# ──────────────────────────────────────────────────────────
SENSORS_CONFIG = {
    "Régime moteur": {
        "unit": "Tr/min",
        "min": 700,
        "max": 1800,
        "criticality": 1,   # 1=rouge, 2=orange, 3=gris
        "description": "Vitesse de rotation du moteur",
    },
    "Pression huile moteur": {
        "unit": "KPA",
        "min": 350,
        "max": 520,
        "criticality": 1,
        "description": "Pression de l'huile moteur",
    },
    "Température échappement gauche": {
        "unit": "°C",
        "min": 100,
        "max": 480,
        "criticality": 2,
        "description": "Température gaz d'échappement côté gauche",
    },
    "Température échappement Droit": {
        "unit": "°C",
        "min": 100,
        "max": 480,
        "criticality": 2,
        "description": "Température gaz d'échappement côté droit",
    },
    "Température liquide refroidissement": {
        "unit": "°C",
        "min": 70,
        "max": 100,
        "criticality": 1,
        "description": "Température du liquide de refroidissement moteur",
    },
    "Température sortie convertisseur": {
        "unit": "°C",
        "min": 80,
        "max": 120,
        "criticality": 2,
        "description": "Température à la sortie du convertisseur de couple",
    },
    "Régime sortie convertisseur": {
        "unit": "Tr/min",
        "min": 500,
        "max": 2000,
        "criticality": 2,
        "description": "Régime (vitesse de rotation) à la sortie du convertisseur",
    },
    "Température huile direction": {
        "unit": "°C",
        "min": 40,
        "max": 90,
        "criticality": 2,
        "description": "Température de l'huile du circuit de direction",
    },
}

# ──────────────────────────────────────────────────────────
# Causes racines et recommandations par type de panne
# ──────────────────────────────────────────────────────────
TROUBLESHOOTING_DB = {
    "échauffement moteur thermique": {
        "titre": "Échauffement Moteur Thermique de la Chargeuse 994F",
        "causes": [
            {
                "id": 1,
                "titre": "Niveau Bas de Liquide Refroidissement",
                "causes_racines": ["Niveau bas de liquide de refroidissement"],
                "recommandations": ["Ajouter du liquide de refroidissement si nécessaire"],
                "outils": ["MANO INDICATEUR NIVEAU EAU RADIATEUR / Visuel au niveau voyant"],
            },
            {
                "id": 2,
                "titre": "Qualité de Liquide Refroidissement",
                "causes_racines": ["Liquide de refroidissement dégradé ou contaminé"],
                "recommandations": ["Vérifier et remplacer le liquide de refroidissement"],
                "outils": ["Test liquide de refroidissement"],
            },
            {
                "id": 3,
                "titre": "Présence d'Air au Circuit Refroidissement Moteur",
                "causes_racines": ["Présence d'air dans le circuit de refroidissement"],
                "recommandations": ["Purger le circuit de refroidissement"],
                "outils": ["Procédure de purge circuit refroidissement"],
            },
            {
                "id": 4,
                "titre": "Radiateur",
                "causes_racines": ["Radiateur bouché ou endommagé"],
                "recommandations": ["Nettoyer ou remplacer le radiateur"],
                "outils": ["Inspection visuelle / nettoyage haute pression"],
            },
            {
                "id": 5,
                "titre": "Fuite d'Eau",
                "causes_racines": ["Fuite dans le circuit de refroidissement"],
                "recommandations": ["Localiser et réparer la fuite"],
                "outils": ["Test de pression du circuit refroidissement"],
            },
            {
                "id": 6,
                "titre": "Mauvais Fonctionnement du Circuit Refroidissement",
                "causes_racines": ["Pompe à eau défectueuse", "Thermostat bloqué"],
                "recommandations": ["Vérifier la pompe à eau", "Remplacer le thermostat si nécessaire"],
                "outils": ["Contrôle débit pompe à eau"],
            },
        ],
    },
    "pression huile basse": {
        "titre": "Pression Huile Moteur Basse",
        "causes": [
            {
                "id": 1,
                "titre": "Niveau d'Huile Bas",
                "causes_racines": ["Niveau d'huile moteur insuffisant"],
                "recommandations": ["Vérifier et compléter le niveau d'huile"],
                "outils": ["Jauge d'huile / visuel"],
            },
            {
                "id": 2,
                "titre": "Filtre à Huile Colmaté",
                "causes_racines": ["Filtre à huile saturé"],
                "recommandations": ["Remplacer le filtre à huile"],
                "outils": ["Clé filtre / pression différentielle"],
            },
            {
                "id": 3,
                "titre": "Pompe à Huile Défectueuse",
                "causes_racines": ["Pompe à huile usée ou endommagée"],
                "recommandations": ["Révision ou remplacement de la pompe à huile"],
                "outils": ["Manomètre de pression huile"],
            },
        ],
    },
}
