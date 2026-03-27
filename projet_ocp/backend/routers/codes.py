# ============================================================
# routers/codes.py
# Analyse des codes d'anomalies réels 994F1 et 994F2
# Source : fichiers VIMS exportés depuis Caterpillar VisionLink
# ============================================================

import os
import pandas as pd
from fastapi import APIRouter, HTTPException
from typing import Optional

router = APIRouter()

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')

FMI_DESC = {
    0: "Au-dessus de la plage normale", 1: "En dessous de la plage normale",
    2: "Données erratiques/incorrectes", 3: "Tension supérieure (court-circuit haut)",
    4: "Tension inférieure (court-circuit bas)", 5: "Courant inférieur / circuit ouvert",
    6: "Courant supérieur / circuit à la masse", 7: "Système mécanique ne répond pas",
    8: "Fréquence/largeur d'impulsion anormale", 9: "Taux de mise à jour anormal",
    12: "Composant défectueux", 13: "Hors calibration"
}

SEVERITY_LABEL = {1: "Critique", 2: "Avertissement", 3: "Information"}
SEVERITY_COLOR = {1: "#ef4444", 2: "#f97316", 3: "#3b82f6"}


def load_codes_df(engin: str) -> pd.DataFrame:
    """Charge le fichier Excel de codes pour un engin donné."""
    fname = f"{engin}_codes.xlsx"
    path = os.path.join(DATA_DIR, fname)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail=f"Données non trouvées pour {engin}")
    df = pd.read_excel(path)
    df["Date de l'anomalie"] = pd.to_datetime(df["Date de l'anomalie"], errors='coerce')
    df = df.dropna(subset=["Date de l'anomalie"])
    return df


@router.get("/summary")
def get_summary():
    """Résumé global des deux engins : totaux, top codes, par gravité."""
    result = {}
    for engin in ["994F1", "994F2"]:
        try:
            df = load_codes_df(engin)
            # Top 10 codes par occurrences
            top_codes = (
                df.groupby("Code d'anomalie")["Occurrences"]
                .sum().sort_values(ascending=False).head(10)
            )
            # Par gravité
            by_severity = df.groupby("Gravité").size().to_dict()
            # Par source
            by_source = df.groupby("Source").size().sort_values(ascending=False).head(5).to_dict()
            # Par type
            by_type = df.groupby("Type").size().to_dict()

            result[engin] = {
                "total_events": int(len(df)),
                "total_occurrences": int(df["Occurrences"].sum()),
                "period_start": str(df["Date de l'anomalie"].min().date()),
                "period_end": str(df["Date de l'anomalie"].max().date()),
                "by_severity": {
                    SEVERITY_LABEL.get(int(k), str(k)): int(v)
                    for k, v in by_severity.items()
                },
                "by_source": {str(k): int(v) for k, v in by_source.items()},
                "by_type": {str(k): int(v) for k, v in by_type.items()},
                "top_codes": [
                    {"code": str(k), "occurrences": int(v)}
                    for k, v in top_codes.items()
                ],
            }
        except Exception as e:
            result[engin] = {"error": str(e)}
    return result


@router.get("/{engin}")
def get_codes(
    engin: str,
    severity: Optional[int] = None,
    source: Optional[str] = None,
    limit: int = 100
):
    """Liste des codes d'anomalies filtrés pour un engin."""
    if engin not in ["994F1", "994F2"]:
        raise HTTPException(status_code=400, detail="Engin doit être 994F1 ou 994F2")

    df = load_codes_df(engin)

    if severity:
        df = df[df["Gravité"] == severity]
    if source:
        df = df[df["Source"].str.contains(source, case=False, na=False)]

    df = df.sort_values("Date de l'anomalie", ascending=False).head(limit)

    records = []
    for _, row in df.iterrows():
        cid = row.get("CID du code d'anomalie")
        fmi = row.get("FMI du code d'anomalie")
        eid = row.get("EID du code d'anomalie")
        sev = int(row.get("Gravité", 2))

        records.append({
            "code": str(row.get("Code d'anomalie", "")),
            "cid": int(cid) if pd.notna(cid) else None,
            "fmi": int(fmi) if pd.notna(fmi) else None,
            "eid": int(eid) if pd.notna(eid) else None,
            "fmi_desc": FMI_DESC.get(int(fmi), "") if pd.notna(fmi) else "",
            "date": str(row.get("Date de l'anomalie", ""))[:19],
            "severity": sev,
            "severity_label": SEVERITY_LABEL.get(sev, "Inconnu"),
            "severity_color": SEVERITY_COLOR.get(sev, "#6b7280"),
            "source": str(row.get("Source", "")),
            "type": str(row.get("Type", "")),
            "occurrences": int(row.get("Occurrences", 1)),
            "hours": round(float(row.get("Heures Valeur", 0)), 1) if pd.notna(row.get("Heures Valeur")) else None,
            "location": str(row.get("Emplacement de l'anomalie", "")),
        })

    return {
        "engin": engin,
        "total": len(df),
        "records": records,
    }


@router.get("/{engin}/timeline")
def get_timeline(engin: str):
    """Évolution mensuelle des anomalies dans le temps."""
    if engin not in ["994F1", "994F2"]:
        raise HTTPException(status_code=400, detail="Engin doit être 994F1 ou 994F2")
    df = load_codes_df(engin)
    df["month"] = df["Date de l'anomalie"].dt.to_period("M").astype(str)
    timeline = df.groupby(["month", "Gravité"]).size().reset_index(name="count")
    result = []
    for month in timeline["month"].unique():
        m_data = timeline[timeline["month"] == month]
        entry = {"month": month}
        for _, row in m_data.iterrows():
            sev = int(row["Gravité"])
            entry[SEVERITY_LABEL.get(sev, str(sev))] = int(row["count"])
        result.append(entry)
    return sorted(result, key=lambda x: x["month"])
