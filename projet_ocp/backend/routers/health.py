# ============================================================
# routers/health.py
# Indicateur de santé global de l'engin
# ============================================================

from fastapi import APIRouter
from routers.defaut import analyze_defauts
from utils.thresholds import SENSORS_CONFIG

router = APIRouter()


@router.get("/")
def get_engine_health():
    """
    Calcule l'indicateur de santé global de l'engin.
    
    Logique de couleur (icône camion) :
      vert  : aucun dépassement de seuil
      rouge : dépassement par un capteur de criticité 1
      orange: dépassement par un capteur de criticité 2
      gris  : dépassement par un capteur de criticité 3
    
    Logique d'alerte (icône !) :
      vert  : aucun défaut capteur
      rouge : défaut capteur criticité 1
      orange: défaut capteur criticité 2
      gris  : défaut capteur criticité 3
    """
    analysis = analyze_defauts()

    # ── Couleur du camion (seuils) ──────────────────────────
    truck_color = "green"
    for sensor in analysis["exceeds_max"] + analysis["exceeds_min"]:
        crit = sensor.get("criticality", 3)
        if crit == 1:
            truck_color = "red"
            break
        elif crit == 2 and truck_color != "red":
            truck_color = "orange"
        elif crit == 3 and truck_color not in ("red", "orange"):
            truck_color = "gray"

    # ── Couleur du point d'exclamation (défauts) ───────────
    alert_color = "green"
    for fault in analysis["faulty_sensors"]:
        # detect_sensor_faults ne retourne pas la criticité — on la récupère depuis SENSORS_CONFIG
        crit = SENSORS_CONFIG.get(fault.get("sensor", ""), {}).get("criticality", 3)
        if crit == 1:
            alert_color = "red"
            break
        elif crit == 2 and alert_color != "red":
            alert_color = "orange"
        elif crit == 3 and alert_color not in ("red", "orange"):
            alert_color = "gray"

    return {
        "truck_color": truck_color,
        "alert_color": alert_color,
        "exceeds_max_count": len(analysis["exceeds_max"]),
        "exceeds_min_count": len(analysis["exceeds_min"]),
        "faulty_sensors_count": len(analysis["faulty_sensors"]),
        "details": analysis,
    }
