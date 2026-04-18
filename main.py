"""
TRUSTFINANCE — PDF Generation Service
Hébergé sur Railway. Reçoit un JSON de Make.com, génère le PDF, le renvoie.

Endpoints :
  POST /generate-pdf   → génère et renvoie le PDF en binaire
  GET  /health         → health check Railway
"""

import os
import io
import logging
from datetime import datetime
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import Response
from pydantic import BaseModel
from typing import Optional, List

from pdf_generator import generate_brief_pdf

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="TRUSTFINANCE PDF Service", version="1.0.0")

# ── Clé secrète pour sécuriser l'endpoint (définie dans Railway env vars) ──
API_SECRET = os.environ.get("PDF_API_SECRET", "changeme")


# ── Modèles de données ─────────────────────────────────────────────────────

class Asset(BaseModel):
    name: str                    # "XAU/USD"
    score: int                   # 0-5
    direction: str               # "Long" / "Short" / "Neutre"
    size: str                    # "Taille 1%"
    reason1: str
    reason2: str
    reason3: str

class CalendarEvent(BaseModel):
    day: str                     # "Lun 21"
    event: str                   # description
    is_danger: bool = False      # True = rouge

class BriefData(BaseModel):
    # Méta
    report_type: str             # "hebdo" | "quotidien_matin" | "quotidien_soir"
                                 # | "recaps_hebdo" | "mensuel_debut" | "mensuel_fin"
                                 # | "trimestriel" | "annuel"
    title: str                   # "Brief Hebdomadaire — Semaine du 21 avril 2026"
    subtitle: str                # "Vendredi 17 avril 2026 · Conflit US-Iran"

    # Filtre 0
    vix: str
    hy_spreads: str
    audjpy: str
    dxy: str
    equities: str
    regime: str                  # "NEUTRE → RISK-ON partiel"
    regime_type: str             # "risk-on" | "risk-off" | "neutre"
    conviction: str              # "Modérée 3/5"

    # Corrélation cassée (optionnel)
    correlation_title: Optional[str] = None
    correlation_body: Optional[str] = None
    correlation_note: Optional[str] = None

    # Macro
    quadrant: str
    cpi: str
    nfp: str
    core_pce: str
    juglar: str
    transition: str

    # Monétaire
    fed_posture: str             # "Hawkish / Wait & See"
    fed_rate: str
    fomc_next: str
    cuts_2026: str
    hawkish_risk: str
    tips: str
    treasury_10y: str
    boj: str

    # Conditions financières
    move: str
    fci: str
    credit_signal: str
    wti: str

    # Positionnement
    cot_gold: str
    gold_vs_ath: str
    goldman_target: str
    btc: str
    fear_greed: str

    # Calendrier
    calendar: List[CalendarEvent]
    next_week_critical: Optional[str] = None

    # Actifs
    assets: List[Asset]

    # Synthèse
    asset_main: str
    asset_secondary: str
    assets_avoid: str
    feu: str                     # "VERT" | "ORANGE" | "ROUGE"
    feu_detail: str
    narratif: str
    risk_principal: str


# ── Endpoints ──────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "service": "trustfinance-pdf", "time": datetime.utcnow().isoformat()}


@app.post("/generate-pdf")
async def generate_pdf(
    data: BriefData,
    x_api_secret: Optional[str] = Header(None)
):
    # Vérification de la clé secrète
    if x_api_secret != API_SECRET:
        raise HTTPException(status_code=401, detail="Invalid API secret")

    try:
        logger.info(f"Génération PDF : {data.report_type} — {data.title}")
        pdf_bytes = generate_brief_pdf(data.dict())
        logger.info(f"PDF généré : {len(pdf_bytes)} bytes")

        filename = _build_filename(data)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "X-Report-Type": data.report_type,
            }
        )
    except Exception as e:
        logger.error(f"Erreur génération PDF : {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


def _build_filename(data: BriefData) -> str:
    """Génère un nom de fichier propre pour le PDF."""
    now = datetime.utcnow()
    type_map = {
        "hebdo":           "Brief_Hebdo",
        "quotidien_matin": "Brief_Matin",
        "quotidien_soir":  "Recap_Soir",
        "recaps_hebdo":    "Recap_Hebdo",
        "mensuel_debut":   "Brief_Mensuel",
        "mensuel_fin":     "Recap_Mensuel",
        "trimestriel":     "Rapport_Trimestriel",
        "annuel":          "Rapport_Annuel",
    }
    prefix = type_map.get(data.report_type, "Brief")
    date_str = now.strftime("%Y-%m-%d")
    return f"TRUSTFINANCE_{prefix}_{date_str}.pdf"
