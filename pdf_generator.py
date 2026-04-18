"""
TRUSTFINANCE — Moteur de génération PDF
Design : fond beige, cadres blancs arrondis, accents dorés, badges colorés.
Supporte tous les types de rapports : hebdo, quotidien, mensuel, trimestriel, annuel.
"""

import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor

W, H = A4
MX   = 32    # margin x
MY   = 30    # margin y
CW   = W - 2 * MX
GAP  = 10    # gap inter-sections
LH   = 22    # line height standard dans les cards
ROW  = 16    # row height compact

# ── Palette ─────────────────────────────────────────────────────────────────
BG        = HexColor("#F5F4F0")
CARD_BG   = HexColor("#FFFFFF")
BORDER    = HexColor("#DDDCD6")
DARK      = HexColor("#1C1C1A")
GREY      = HexColor("#6A6A62")
GREY2     = HexColor("#9A9990")
GOLD      = HexColor("#B87A0A")
GOLD_L    = HexColor("#FEF4DC")
GOLD_BD   = HexColor("#E8B840")
GREEN     = HexColor("#356310")
GREEN_L   = HexColor("#E8F2DC")
RED       = HexColor("#962828")
RED_L     = HexColor("#FBEBEB")
AMBER     = HexColor("#7A4A08")
AMBER_L   = HexColor("#FAF0DC")
AMBER_BD  = HexColor("#E8C060")
BLUE      = HexColor("#145494")
BLUE_L    = HexColor("#E4EFF8")
SECTION_BG= HexColor("#28282A")

# ── Primitives ───────────────────────────────────────────────────────────────

def _bg(c):
    c.setFillColor(BG)
    c.rect(0, 0, W, H, fill=1, stroke=0)

def _rrect(c, x, y, w, h, r=7, fill=CARD_BG, stroke=BORDER, sw=0.6):
    c.setFillColor(fill); c.setStrokeColor(stroke); c.setLineWidth(sw)
    c.roundRect(x, y, w, h, r, fill=1, stroke=1)

def _sec(c, x, y, text, width=None):
    """Section title avec barre dorée gauche."""
    if width is None:
        width = CW
    c.setFillColor(GOLD)
    c.rect(x, y - 1, 3.5, 13, fill=1, stroke=0)
    c.setFillColor(GREY); c.setFont("Helvetica-Bold", 7.5)
    c.drawString(x + 10, y, text.upper())
    tx = x + 10 + c.stringWidth(text.upper(), "Helvetica-Bold", 7.5) + 8
    c.setStrokeColor(BORDER); c.setLineWidth(0.4)
    c.line(tx, y + 4, x + width, y + 4)

def _pill(c, x, y, text, bg, fg, fs=8):
    tw = c.stringWidth(text, "Helvetica-Bold", fs)
    pw = 9; bh = 14
    bw = tw + 2 * pw
    c.setFillColor(bg); c.roundRect(x, y - 2, bw, bh, 5, fill=1, stroke=0)
    c.setFillColor(fg); c.setFont("Helvetica-Bold", fs)
    c.drawString(x + pw, y + 2, text)
    return bw + 6

def _kv(c, x, y, key, val, kw=130, kcolor=GREY, vcolor=DARK, fs=8.5):
    c.setFont("Helvetica", fs); c.setFillColor(kcolor)
    c.drawString(x, y, key)
    c.setFont("Helvetica-Bold", fs); c.setFillColor(vcolor)
    c.drawString(x + kw, y, val)

def _dots(c, x, y, score, total=5, sz=8, gap=5):
    for i in range(total):
        c.setFillColor(GREEN if i < score else BORDER)
        c.circle(x + i * (sz + gap) + sz / 2, y + sz / 2, sz / 2, fill=1, stroke=0)

def _dir_pill(c, x, y, direction, fs=8.5):
    if "Long" in direction:   bg2, fg2 = GREEN_L, GREEN
    elif "Short" in direction: bg2, fg2 = RED_L, RED
    else:                      bg2, fg2 = AMBER_L, AMBER
    return _pill(c, x, y, direction, bg2, fg2, fs)

def _score_meta(score):
    if score >= 5: return "PRIORITAIRE", GREEN, GREEN_L
    if score == 4: return "FORT", BLUE, BLUE_L
    if score == 3: return "SECONDAIRE", AMBER, AMBER_L
    return "SKIP", RED, RED_L

def _footer(c, page, total):
    c.setStrokeColor(BORDER); c.setLineWidth(0.4)
    c.line(MX, 26, W - MX, 26)
    c.setFont("Helvetica", 7); c.setFillColor(GREY2)
    c.drawString(MX, 14, "TRUSTFINANCE  —  Brief institutionnel  |  Usage interne")
    c.drawRightString(W - MX, 14, f"Page {page} / {total}")

def _feu_colors(feu):
    if feu == "VERT":   return GREEN_L,  HexColor("#6AAE2A"), GREEN
    if feu == "ROUGE":  return RED_L,    HexColor("#D04040"), RED
    return AMBER_L, AMBER_BD, AMBER  # ORANGE

# ── Sections réutilisables ───────────────────────────────────────────────────

def _draw_filtre0(c, d, x, y):
    """Retourne le y après le bloc."""
    _sec(c, x, y, "Filtre 0 — Risk-On / Risk-Off")
    y -= 16
    card_h = 178
    _rrect(c, x, y - card_h, CW, card_h)
    cy = y - 20
    KW = 130

    for key, val in [
        ("VIX",            d["vix"]),
        ("Spreads HY",     d["hy_spreads"]),
        ("AUD/JPY",        d["audjpy"]),
        ("DXY",            d["dxy"]),
        ("Equités / Obli", d["equities"]),
    ]:
        _kv(c, x + 16, cy, key, val, kw=KW); cy -= LH

    cy -= 4
    c.setFont("Helvetica-Bold", 8.5); c.setFillColor(GREY)
    c.drawString(x + 16, cy, "Régime global :")
    bx = x + 16 + c.stringWidth("Régime global :", "Helvetica-Bold", 8.5) + 8

    regime_colors = {
        "risk-on":  (GREEN_L, GREEN),
        "risk-off": (RED_L, RED),
        "neutre":   (AMBER_L, AMBER),
    }
    bg2, fg2 = regime_colors.get(d.get("regime_type", "neutre"), (AMBER_L, AMBER))
    bw = _pill(c, bx, cy, d["regime"], bg2, fg2, 8.5)
    _pill(c, bx + bw, cy, d["conviction"], BLUE_L, BLUE, 8.5)
    y -= card_h + GAP

    # Corrélation cassée
    if d.get("correlation_title"):
        _rrect(c, x, y - 52, CW, 52, r=6, fill=GOLD_L, stroke=GOLD_BD, sw=0.8)
        c.setFont("Helvetica-Bold", 8.5); c.setFillColor(AMBER)
        c.drawString(x + 14, y - 14, d["correlation_title"])
        c.setFont("Helvetica", 8.5); c.setFillColor(DARK)
        c.drawString(x + 14, y - 28, d.get("correlation_body", ""))
        c.setFont("Helvetica", 8.5); c.setFillColor(GREY)
        c.drawString(x + 14, y - 42, d.get("correlation_note", ""))
        y -= 52 + GAP + 4

    return y


def _draw_macro(c, d, x, y):
    _sec(c, x, y, "Niveau 1 — Régime Macro")
    y -= 16
    card_h = 162
    _rrect(c, x, y - card_h, CW, card_h)
    cy = y - 20

    c.setFont("Helvetica", 8.5); c.setFillColor(GREY)
    c.drawString(x + 16, cy, "Quadrant")

    quad_color = AMBER_L
    if "Goldilocks" in d["quadrant"] and "→" not in d["quadrant"]:
        quad_color = GREEN_L
    elif "Récession" in d["quadrant"] or "Recession" in d["quadrant"]:
        quad_color = RED_L
    _pill(c, x + 16 + 130, cy, d["quadrant"], quad_color, AMBER, 8.5)
    cy -= LH

    for key, val in [
        ("CPI récent",    d["cpi"]),
        ("NFP récent",    d["nfp"]),
        ("Core PCE",      d["core_pce"]),
        ("Phase Juglar",  d["juglar"]),
        ("Transition",    d["transition"]),
    ]:
        _kv(c, x + 16, cy, key, val); cy -= LH

    return y - card_h - GAP


def _draw_monetary(c, d, x, y):
    _sec(c, x, y, "Niveau 2 — Politique Monétaire & STIR")
    y -= 16
    card_h = 192
    _rrect(c, x, y - card_h, CW, card_h)
    cy = y - 20

    c.setFont("Helvetica", 8.5); c.setFillColor(GREY)
    c.drawString(x + 16, cy, "Fed posture")
    pos = d["fed_posture"]
    if "Hawkish" in pos:   pc, pf = RED_L, RED
    elif "Dovish" in pos:  pc, pf = GREEN_L, GREEN
    else:                  pc, pf = AMBER_L, AMBER
    _pill(c, x + 16 + 130, cy, pos, pc, pf, 8.5)
    cy -= LH

    for key, val in [
        ("Taux Fed actuel",   d["fed_rate"]),
        ("FOMC prochain",     d["fomc_next"]),
        ("Baisses 2026",      d["cuts_2026"]),
        ("Risque hawkish",    d["hawkish_risk"]),
        ("Taux réels TIPS",   d["tips"]),
        ("10Y Treasury",      d["treasury_10y"]),
        ("BoJ",               d["boj"]),
    ]:
        _kv(c, x + 16, cy, key, val); cy -= LH

    return y - card_h - GAP


def _draw_financial(c, d, x, y):
    _sec(c, x, y, "Niveau 3 — Conditions Financières")
    y -= 16
    card_h = 110
    _rrect(c, x, y - card_h, CW, card_h)
    cy = y - 20
    for key, val in [
        ("MOVE Index",    d["move"]),
        ("Goldman FCI",   d["fci"]),
        ("Signal crédit", d["credit_signal"]),
        ("Pétrole WTI",   d["wti"]),
    ]:
        _kv(c, x + 16, cy, key, val); cy -= LH
    return y - card_h - GAP


def _draw_positioning(c, d, x, y):
    _sec(c, x, y, "Niveau 4 — Positionnement Institutionnel")
    y -= 16
    card_h = 132
    _rrect(c, x, y - card_h, CW, card_h)
    cy = y - 20
    for key, val in [
        ("COT Or",         d["cot_gold"]),
        ("Or vs ATH",      d["gold_vs_ath"]),
        ("Goldman target", d["goldman_target"]),
        ("BTC/USD",        d["btc"]),
        ("Fear & Greed",   d["fear_greed"]),
    ]:
        _kv(c, x + 16, cy, key, val); cy -= LH
    return y - card_h - GAP


def _draw_calendar(c, d, x, y):
    _sec(c, x, y, "Niveau 5 — Calendrier de la Semaine")
    y -= 16
    events = d.get("calendar", [])
    card_h = 30 + len(events) * LH + (36 if d.get("next_week_critical") else 0)
    _rrect(c, x, y - card_h, CW, card_h)
    cy = y - 20

    for evt in events:
        c.setFont("Helvetica-Bold", 9)
        c.setFillColor(RED if evt.get("is_danger") else DARK)
        c.drawString(x + 16, cy, evt["day"])
        c.setFont("Helvetica", 8.5); c.setFillColor(DARK)
        c.drawString(x + 16 + 62, cy, evt["event"])
        cy -= LH

    if d.get("next_week_critical"):
        c.setStrokeColor(BORDER); c.setLineWidth(0.4)
        c.line(x + 16, cy + 10, x + CW - 16, cy + 10)
        cy -= 6
        c.setFont("Helvetica-Bold", 8); c.setFillColor(RED)
        c.drawString(x + 16, cy, "Semaine suivante :")
        c.setFont("Helvetica-Bold", 8); c.setFillColor(DARK)
        c.drawString(x + 16 + 114, cy, d["next_week_critical"])
        cy -= LH
        c.setFont("Helvetica", 8); c.setFillColor(GREY)
        c.drawString(x + 16, cy, "→  Réduire les tailles en fin de semaine avant les events critiques.")

    return y - card_h - GAP


def _draw_assets(c, d, x, y):
    _sec(c, x, y, "Sélection d'Actifs")
    y -= 12

    for a in d.get("assets", []):
        card_h = 88
        _rrect(c, x, y - card_h, CW, card_h)

        lbl, lfg, lbg = _score_meta(a["score"])
        c.setFont("Helvetica-Bold", 12); c.setFillColor(DARK)
        c.drawString(x + 16, y - 20, a["name"])
        nw = c.stringWidth(a["name"], "Helvetica-Bold", 12)
        _pill(c, x + 16 + nw + 10, y - 22, f"{a['score']}/5  —  {lbl}", lbg, lfg, 8.5)
        _dots(c, W - MX - 78, y - 18, a["score"])

        dw = _dir_pill(c, x + 16, y - 40, a["direction"])
        c.setFont("Helvetica", 8.5); c.setFillColor(GREY)
        c.drawString(x + 16 + dw + 4, y - 37, a["size"])

        for i, line_key in enumerate(["reason1", "reason2", "reason3"]):
            c.setFont("Helvetica", 8); c.setFillColor(GREY)
            c.drawString(x + 16, y - 54 - i * 12, a.get(line_key, ""))

        y -= card_h + 8

    return y - 4


def _draw_synthesis(c, d, x, y):
    _sec(c, x, y, "Synthèse Finale")
    y -= 16
    card_h = 166
    _rrect(c, x, y - card_h, CW, card_h)
    cy = y - 22

    for lbl, val, vc in [
        ("Actif principal  :", d["asset_main"],       GOLD),
        ("Actif secondaire :", d["asset_secondary"],  DARK),
        ("A éviter :",         d["assets_avoid"],     RED),
    ]:
        c.setFont("Helvetica", 8.5); c.setFillColor(GREY)
        c.drawString(x + 16, cy, lbl)
        c.setFont("Helvetica-Bold", 8.5); c.setFillColor(vc)
        c.drawString(x + 16 + 120, cy, val)
        cy -= 20

    cy -= 6
    feu = d.get("feu", "ORANGE")
    fbg, fbd, ffg = _feu_colors(feu)
    _rrect(c, x + 12, cy - 30, CW - 24, 32, r=6, fill=fbg, stroke=fbd, sw=0.8)
    c.setFont("Helvetica-Bold", 11); c.setFillColor(ffg)
    c.drawString(x + 24, cy - 14, f"FEU {feu}")
    c.setFont("Helvetica-Bold", 8.5); c.setFillColor(DARK)
    c.drawString(x + 24 + 72, cy - 14, d.get("feu_detail", ""))
    cy -= 42

    c.setFont("Helvetica-Bold", 8.5); c.setFillColor(DARK)
    c.drawString(x + 16, cy, "Narratif dominant :")
    c.setFont("Helvetica", 8.5); c.setFillColor(GREY)
    c.drawString(x + 16 + 122, cy, d.get("narratif", ""))
    cy -= 16

    c.setFont("Helvetica-Bold", 8.5); c.setFillColor(RED)
    c.drawString(x + 16, cy, "Risque principal :")
    c.setFont("Helvetica", 8.5); c.setFillColor(DARK)
    c.drawString(x + 16 + 122, cy, d.get("risk_principal", ""))

    return y - card_h - GAP


def _draw_rappels(c, x, y):
    _sec(c, x, y, "Rappels")
    y -= 16
    card_h = 94
    _rrect(c, x, y - card_h, CW, card_h)
    c.setFillColor(GOLD)
    c.roundRect(x, y - card_h, 4, card_h, 2, fill=1, stroke=0)
    cy = y - 18
    for txt in [
        "Feu ROUGE = zéro trade peu importe la qualité du setup SMC",
        "Score actif < 3/5  =  skip, même si le chart est parfait",
        "News dans 30 min = attendre   ·   3 conditions SMC : Sweep + CHoCH M15 + OB non mitigé",
        "T1 atteint = break-even IMMÉDIAT   ·   2 pertes/jour = arrêt de la session",
        "PCR > 85% en permanence",
    ]:
        c.setFont("Helvetica", 8.5); c.setFillColor(GREY)
        c.drawString(x + 18, cy, txt); cy -= 16
    return y - card_h


# ── Entrée principale ─────────────────────────────────────────────────────────

def generate_brief_pdf(d: dict) -> bytes:
    """
    Génère le PDF complet selon d["report_type"].
    Retourne les bytes du PDF.
    """
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(d.get("title", "Brief TRUSTFINANCE"))

    report_type = d.get("report_type", "hebdo")

    if report_type in ("hebdo", "mensuel_debut", "trimestriel", "annuel"):
        _build_full_brief(c, d)
    elif report_type in ("quotidien_matin", "quotidien_soir", "recaps_hebdo", "mensuel_fin"):
        _build_compact_brief(c, d)
    else:
        _build_full_brief(c, d)

    c.save()
    buf.seek(0)
    return buf.read()


def _header(c, d):
    """Header commun à toutes les pages 1."""
    y = H - MY
    _rrect(c, MX, y - 72, CW, 72, r=9, fill=SECTION_BG, stroke=SECTION_BG)
    c.setFillColor(GOLD); c.setFont("Helvetica-Bold", 13)
    c.drawString(MX + 18, y - 30, d.get("title", "Brief TRUSTFINANCE"))
    c.setFillColor(HexColor("#CCCCCC")); c.setFont("Helvetica", 8.5)
    c.drawString(MX + 18, y - 48, d.get("subtitle", ""))
    # badge type
    type_labels = {
        "hebdo":           "Hebdomadaire",
        "quotidien_matin": "Brief Matin",
        "quotidien_soir":  "Récap Soir",
        "recaps_hebdo":    "Récap Semaine",
        "mensuel_debut":   "Brief Mensuel",
        "mensuel_fin":     "Récap Mensuel",
        "trimestriel":     "Rapport Trimestriel",
        "annuel":          "Rapport Annuel",
    }
    lbl = type_labels.get(d.get("report_type", ""), "Brief")
    tw = c.stringWidth(lbl, "Helvetica-Bold", 8)
    bw = tw + 18
    c.setFillColor(GOLD); c.roundRect(MX + CW - bw - 6, y - 44, bw, 16, 4, fill=1, stroke=0)
    c.setFillColor(HexColor("#1C1C1A")); c.setFont("Helvetica-Bold", 8)
    c.drawString(MX + CW - tw - 15, y - 35, lbl)
    return y - 72 - GAP - 4


def _build_full_brief(c, d):
    """Brief complet 3 pages : macro | positionnement | actifs + synthèse."""
    total_pages = 3

    # ── Page 1 ──
    _bg(c)
    y = _header(c, d)
    y = _draw_filtre0(c, d, MX, y)
    y = _draw_macro(c, d, MX, y)
    _footer(c, 1, total_pages)
    c.showPage()

    # ── Page 2 ──
    _bg(c)
    y = H - MY
    y = _draw_monetary(c, d, MX, y)
    y = _draw_financial(c, d, MX, y)
    y = _draw_positioning(c, d, MX, y)
    y = _draw_calendar(c, d, MX, y)
    _footer(c, 2, total_pages)
    c.showPage()

    # ── Page 3 ──
    _bg(c)
    y = H - MY
    y = _draw_assets(c, d, MX, y)
    y = _draw_synthesis(c, d, MX, y)
    _draw_rappels(c, MX, y)
    _footer(c, 3, total_pages)
    c.showPage()


def _build_compact_brief(c, d):
    """Brief compact 1-2 pages : actifs + synthèse + rappels."""
    total_pages = 2

    # ── Page 1 ──
    _bg(c)
    y = _header(c, d)
    y = _draw_filtre0(c, d, MX, y)
    y = _draw_assets(c, d, MX, y)
    _footer(c, 1, total_pages)
    c.showPage()

    # ── Page 2 ──
    _bg(c)
    y = H - MY
    y = _draw_synthesis(c, d, MX, y)
    _draw_rappels(c, MX, y)
    _footer(c, 2, total_pages)
    c.showPage()
