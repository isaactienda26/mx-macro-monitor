"""
MX Macro Monitor v5 — "revista económica de autor".

Six 1080×1350 px pages (LinkedIn 4:5 document):
  1. Portada: cabecera de marca, titular display, gráfica protagonista anotada, Dato·Lectura·Fuente
  2. Termómetro MX Macro (regla pública, 6 señales)
  3. México frente a sus pares (BIS) + ¿fue el peso o el dólar? (Fed H.10)
  4. Para tu empresa (traducción a pesos) + el cálculo de la semana
  5. En la mira (agenda) + nota firmada
  6. Contraportada: logo, siguiente número, contacto, método y fuentes

Every paragraph is justified (last line flush left). Charts carry no gridlines and
end with "Fuente: Elaboración propia con datos de …".
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Optional

import matplotlib.pyplot as plt
import numpy as np
import calendario
import typeset
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyArrowPatch, Rectangle

from brand import (AXIS, BLUE, BLUE_LT, BODY, DISPLAY, GREEN, GREEN_LT, INK, MUTED, OCHRE, PAPER, RED, RULE, SANS,
                   SERIF, SERIF_D, WHITE, draw_logo, draw_mark, pt)
from config import BASIS_WORD, AUTHOR

EMAIL = "isaac.tienda01@gmail.com"
W, H, M = 1080, 1350, 72
CW = W - 2 * M
CTX = "#8C8578"     # context marks (3.2:1 on paper)
PAPER_2 = "#EAE3D6"  # panel tint
ON_INK = "#CFC7B8"   # secondary text on ink (10.6:1)
STATE_COLOR = {"estable": GREEN, "vigilancia": OCHRE, "tension": RED}
TOTAL = 9
INFL_HI = 4.0  # upper bound of Banxico's variability interval
PAGE = 0  # current page, set by render()
NUM_ISSUE = 1

MES = {"es": ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
       "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]}
MES_L = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
MON_L = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
         "November", "December"]
NUM = {"es": ["NINGUNA", "UNA", "DOS", "TRES", "CUATRO", "CINCO", "SEIS"],
       "en": ["NONE", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX"]}
ORD = {"es": ["", "PRIMERO", "SEGUNDO", "TERCERO", "CUARTO", "QUINTO", "SEXTO"],
       "en": ["", "FIRST", "SECOND", "THIRD", "FOURTH", "FIFTH", "SIXTH"]}
EPISODES = {"2020-03": {"es": "COVID-19", "en": "COVID-19"}, "2024-06": {"es": "Elección", "en": "Election"}}


# --- formatting --------------------------------------------------------------------------------
def n(x: float, d: int = 1, sign: bool = False) -> str:
    s = f"{x:+,.{d}f}" if sign else f"{x:,.{d}f}"
    return s.replace("-", "−")


def dshort(iso: str, lang: str) -> str:
    t = pd.Timestamp(iso)
    return f"{t.day}-{MES[lang][t.month - 1]}" if lang == "es" else f"{MES[lang][t.month - 1]} {t.day}"


def mshort(iso: str, lang: str) -> str:
    t = pd.Timestamp(iso if len(iso) > 7 else iso + "-01")
    return f"{MES[lang][t.month - 1]}-{t.year}" if lang == "es" else f"{MES[lang][t.month - 1]} {t.year}"


def dlong(d: date, lang: str) -> str:
    return f"{d.day} de {MES_L[d.month - 1]} de {d.year}" if lang == "es" else f"{MON_L[d.month - 1]} {d.day}, {d.year}"


def track(s: str) -> str:
    return " ".join(s)


# --- page engine -------------------------------------------------------------------------------
class Page:
    def __init__(self, bg: str = PAPER):
        self.bg = bg
        self.fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
        self.fig.patch.set_facecolor(bg)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, W)
        self.ax.set_ylim(H, 0)
        self.ax.axis("off")


    def text(self, x, y, s, size=30, color=BODY, family=SANS, weight="regular", style="normal", ha="left",
             va="top", linespacing=1.0, track=0.0, **kw):
        """Shaped text (HarfBuzz kerning; optional tracking in em). A leading \x01 marks tracked caps."""
        if s.startswith("\x01"):
            s, track = s[1:], 0.12
        return typeset.draw(self.ax, x, y, s, size, color, family, weight, style, ha, va, track, linespacing)

    def width(self, s, size, family=SANS, weight="regular", style="normal") -> float:
        track = 0.0
        if s.startswith("\x01"):
            s, track = s[1:], 0.12
        return typeset.width(s, size, family, weight, style, track)

    def wrap(self, s, size, maxw, family=SANS, weight="regular", style="normal") -> List[List[str]]:
        lines, cur = [], []
        for word in s.split():
            trial = " ".join(cur + [word])
            if not cur or self.width(trial, size, family, weight, style) <= maxw:
                cur.append(word)
            else:
                lines.append(cur)
                cur = [word]
        return lines + ([cur] if cur else [])

    def justify(self, x, y, s, size=28, maxw=CW, lh=1.42, color=BODY, family=SERIF, weight="regular",
                style="normal", last_center=False) -> float:
        """Justified paragraph: inter-word space stretched so every line but the last meets both margins."""
        lines = self.wrap(s, size, maxw, family, weight, style)
        space = self.width("a a", size, family, weight, style) - self.width("aa", size, family, weight, style)
        for k, words in enumerate(lines):
            yy = y + k * size * lh + size * 0.80  # baseline: accented capitals must not shift a word
            last = k == len(lines) - 1
            ws = [self.width(w, size, family, weight, style) for w in words]
            gap = (maxw - sum(ws)) / (len(words) - 1) if len(words) > 1 else 0
            if last or gap > 3.2 * space:
                line = " ".join(words)
                if last and last_center:
                    self.text(x + maxw / 2, yy, line, size, color, family, weight, style, ha="center", va="baseline")
                else:
                    self.text(x, yy, line, size, color, family, weight, style, va="baseline")
                continue
            xx = x
            for w, wd in zip(words, ws):
                self.text(xx, yy, w, size, color, family, weight, style, va="baseline")
                xx += wd + gap
        return y + len(lines) * size * lh

    def even_size(self, s, sizes, maxw, family=SERIF, weight="regular", style="normal") -> float:
        """Font size whose justified lines need the smallest worst-case stretch of the word space."""
        best, score = None, 1e9
        for sz in sizes:
            lines = self.wrap(s, sz, maxw, family, weight, style)
            sp = self.width("a a", sz, family, weight, style) - self.width("aa", sz, family, weight, style)
            worst = 0.0
            for words in lines[:-1]:
                if len(words) > 1:
                    gap = (maxw - sum(self.width(w, sz, family, weight, style) for w in words)) / (len(words) - 1)
                    worst = max(worst, gap / sp)
            if len(lines[-1]) == 1 and len(lines) > 1:
                worst += 5  # avoid a single orphan word on the last line
            if worst < score:
                best, score = sz, worst
        return best

    def jheight(self, s, size, maxw, lh=1.42, family=SERIF, weight="regular", style="normal") -> float:
        return len(self.wrap(s, size, maxw, family, weight, style)) * size * lh

    def fit(self, lines: List[str], maxw: float, family=DISPLAY, weight="extra bold", cap=200) -> float:
        widest = max(self.width(l, 100, family, weight) for l in lines)
        return min(cap, 100 * maxw / widest)

    def rect(self, x, y, w, h, color, z=1):
        self.ax.add_patch(Rectangle((x, y), w, h, fc=color, ec="none", zorder=z))

    def hline(self, y, x0=M, x1=W - M, color=RULE, lw=1.0):
        self.ax.plot([x0, x1], [y, y], color=color, lw=lw, solid_capstyle="butt")

    def vline(self, x, y0, y1, color=RULE, lw=1.0):
        self.ax.plot([x, x], [y0, y1], color=color, lw=lw, solid_capstyle="butt")

    def axes(self, x, y, w, h):
        a = self.fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H])
        a.set_facecolor("none")
        for sp in a.spines.values():
            sp.set_visible(False)
        a.tick_params(length=0, labelsize=pt(21), colors=AXIS, labelfontfamily=SANS)
        a.grid(False)
        return a


# --- chrome ------------------------------------------------------------------------------------
def header(pg: Page, num: int, run: date, lang: str, page: int, dark: bool = False):
    fg, sub = (PAPER, ON_INK) if dark else (INK, MUTED)
    draw_mark(pg.ax, M, 44, 46)
    pg.text(M + 62, 47, "MX MACRO MONITOR", 19, fg, "Archivo Exp", "extra bold")
    pg.text(M + 62, 71, "Boletín semanal de economía mexicana" if lang == "es" else "Weekly briefing on Mexico’s economy",
            17, sub, SERIF_D, "medium", "italic")
    pg.text(W - M, 47, f"{'Nº' if lang == 'es' else 'No.'} {num}", 19, fg, SANS, "extra bold", ha="right")
    pg.text(W - M, 72, dlong(run, lang), 17, sub, SANS, ha="right")
    pg.hline(110, color=BLUE, lw=3.2)


def footer(pg: Page, page: int, lang: str, dark: bool = False, swipe: bool = True, hook: Optional[str] = None,
           email: bool = True):
    """Author + email on the left; progress segments (one per page) on the right."""
    page = PAGE or page
    fg, sub = (PAPER, ON_INK) if dark else (INK, MUTED)
    y = H - 66
    pg.hline(y - 18, color=ON_INK if dark else RULE, lw=0.8)
    pg.text(M, y, AUTHOR, 19, fg, SANS, "semibold")
    pg.text(M + pg.width(AUTHOR, 19, SANS, "semibold") + 12, y, f"·  MX Macro Monitor {'Nº' if lang == 'es' else 'No.'} {NUM_ISSUE}", 19, sub, SANS)
    sw, sg = 20, 6
    x0 = W - M - TOTAL * sw - (TOTAL - 1) * sg
    for k in range(TOTAL):
        on = k < page
        pg.rect(x0 + k * (sw + sg), y + 6, sw, 8, (BLUE_LT if dark else BLUE) if on else (MUTED if dark else RULE))
    if swipe and page < TOTAL:
        pg.text(x0 - 18, y, hook or ("Desliza  →" if lang == "es" else "Swipe  →"), 19 if not hook else 22,
                BLUE if (hook and not dark) else fg, SANS, "semibold" if not hook else "extra bold", ha="right")


def kicker(pg: Page, y: float, s: str, color=BLUE) -> float:
    pg.text(M, y, track(s.upper()), 22, color, SANS, "extra bold")
    return y + 40


def headline(pg: Page, y: float, lines: List[str], cap: float = 150, color=INK, maxw=CW) -> float:
    size = pg.fit(lines, maxw, cap=cap)
    for k, l in enumerate(lines):
        pg.text(M, y + k * size * 0.9, l, size, color, DISPLAY, "extra bold")
    return y + len(lines) * size * 0.9 + size * 0.12


def source(pg: Page, y: float, s: str, dark=False, x=M, maxw=CW) -> float:
    return pg.justify(x, y, s, 19, maxw, 1.35, ON_INK if dark else MUTED, SANS)


# --- copy --------------------------------------------------------------------------------------
LEAD = None  # editorial cover override for the issue (config/ediciones.yml, field 'portada')


def lead_of(t: dict) -> str:
    return LEAD or t["order"][0]


def next_event(key: str, run_iso: str):
    """Date (ISO) of the next agenda event with this key, or None."""
    import agenda as _ag
    run = date.fromisoformat(run_iso)
    evs, _ = _ag.load_events()
    nxt = [e["date"] for e in evs if e.get("key") == key and e["date"] > run]
    return nxt[0].isoformat() if nxt else None


def coming_up(run_iso: str, lang: str, days: int = 21) -> str:
    """One line with the key events of the next three weeks (US jobs, Fed, CPI, Banxico)."""
    import agenda as _ag
    run = date.fromisoformat(run_iso)
    evs, _ = _ag.load_events()
    lab = {"es": {"bls": "empleo de EE. UU.", "fomc": "Fed", "inpc_m": "inflación de noviembre", "banxico": "Banxico"},
           "en": {"bls": "US jobs", "fomc": "Fed", "inpc_m": "November CPI", "banxico": "Banxico"}}[lang]
    rows = {}
    for e in evs:
        if e.get("key") in lab and run < e["date"] <= run + timedelta(days=days) and not (e["key"] == "bls" and "JOLTS" in e.get("en", "")):
            rows.setdefault(e["date"], []).append(lab[e["key"]])
    if not rows:
        return ""
    parts = [f"{' and '.join(v) if lang == 'en' else ' e '.join(v)} ({dshort(d.isoformat(), lang)})" for d, v in sorted(rows.items())]
    return ("Coming up: " if lang == "en" else "Lo que viene: ") + ", ".join(parts) + "."


def year_high(f: dict):
    """When the peso barely moved between issues but sits at its 52-week high, the useful business figure is the
    cumulative cost versus the 52-week low (same official FIX series)."""
    if abs(f.get("chg_1w_pct") or 0) < 0.5 and (f.get("pos_52w") or 0) >= 90 and f.get("low_52w"):
        return {"low": f["low_52w"], "low_date": f["low_52w_date"], "diff": round((f["value"] - f["low_52w"]) * 100000, 0),
                "at_high": (f.get("pos_52w") or 0) >= 99.5, "high": f["high_52w"], "high_date": f["high_52w_date"],
                "off_high": round((f["value"] / f["high_52w"] - 1) * 100, 1)}
    return None


def since_label(f: dict, lang: str, num: int) -> str:
    """What the weekly FIX comparison is measured against."""
    if f.get("base") == "prev_issue":
        return (f"que el {dshort(f['base_date'], 'es')}" if lang == "es" else f"than on {dshort(f['base_date'], 'en')}")
    return "que hace una semana" if lang == "es" else "than a week ago"


def cover_copy(s: dict, v: dict, lead: str, lang: str) -> dict:
    """Cover copy. Headline = the fact with its figure; dek = how big it is."""
    f, i, a, p = s["fx"], s["inflation"], s.get("activity") or {}, s["policy"]
    es = lang == "es"
    if lead == "fx":
        up = f["chg_1w_pct"] > 0
        x = n(abs(f["chg_1w_pct"]))
        line = (f"EL PESO {'CAE' if up else 'SUBE'} {x}%") if es else (f"PESO {'FALLS' if up else 'GAINS'} {x}%")
        rk = v["fx_rank"]
        yr = rk["start"][:4]
        if es:
            short = (f"Solo {rk['n_larger']} de {rk['n_weeks']} semanas desde {yr} fueron peores." if up
                     else f"Solo {rk['n_larger']} de {rk['n_weeks']} semanas desde {yr} fueron mejores.")
        else:
            short = (f"Only {rk['n_larger']} of {rk['n_weeks']} weeks since {yr} were worse for the peso." if up
                     else f"Only {rk['n_larger']} of {rk['n_weeks']} weeks since {yr} were better for the peso.")
        kick, src = ("Tipo de cambio", "Fuente: Elaboración propia con datos de Banxico (FIX).") if es else (
            "Exchange rate", "Source: Author’s calculations based on Banxico FIX data.")
    elif lead == "inflation":
        line = f"INFLACIÓN: {n(i['yoy'], 2)}%" if es else f"INFLATION AT {n(i['yoy'], 2)}%"
        short = (f"La subyacente está en {n(i['core'], 2)}%; la meta de Banxico es 3%." if es
                 else f"Core inflation stands at {n(i['core'], 2)}%; Banxico's target is 3%.")
        kick, src = ("Inflación", "Fuente: Elaboración propia con datos de INEGI.") if es else (
            "Inflation", "Source: Author’s calculations based on INEGI data.")
    elif lead == "activity":
        down = a.get("mom", 0) < 0
        x = n(abs(a["mom"]))
        line = (f"LA ECONOMÍA {'CAE' if down else 'CRECE'} {x}%") if es else (f"ECONOMY {'SHRINKS' if down else 'GROWS'} {x}%")
        short = (f"Variación mensual del IGAE; a tasa anual, {n(a['yoy'], 1, True)}%." if es
                 else f"Monthly change in IGAE; {n(a['yoy'], 1, True)}% year on year.")
        kick, src = ("Actividad económica", "Fuente: Elaboración propia con datos de INEGI.") if es else (
            "Economic activity", "Source: Author’s calculations based on INEGI data.")
    elif lead == "expectations":
        e = s["expectations"]
        dn = e["exp_12m"] < e["exp_12m_prev"]
        line = (f"EXPECTATIVAS {'BAJAN' if dn else 'SUBEN'} A {n(e['exp_12m'], 2)}%" if es
                else f"EXPECTATIONS {'EASE' if dn else 'RISE'} TO {n(e['exp_12m'], 2)}%")
        hi = INFL_HI
        back_in = e["exp_12m_prev"] > hi >= e["exp_12m"]
        out_ = e["exp_12m_prev"] <= hi < e["exp_12m"]
        pm = (pd.Timestamp(e["period"] + "-01") - pd.DateOffset(months=1))
        q_ = s["inflation"].get("q")
        split = bool(q_ and dn and q_["yoy"] > s["inflation"]["yoy"])
        if split:
            line = "INFLACIÓN SUBE, EXPECTATIVAS BAJAN" if es else "INFLATION UP, EXPECTATIONS DOWN"
        if split and es:
            short = (f"La {BASIS_WORD['es']} de los analistas a 12 meses baja a {n(e['exp_12m'], 2)}% ({n(e['exp_12m_prev'], 2)}% en "
                     f"{MES_L[pm.month - 1]}) mientras la general sube a {n(q_['yoy'], 2)}% en la {'primera' if q_['half'] == 1 else 'segunda'} "
                     f"quincena de {MES_L[int(q_['period'][5:7]) - 1]}.")
        elif split:
            short = (f"Analysts’ {BASIS_WORD['en']} 12-month forecast fell to {n(e['exp_12m'], 2)}% ({n(e['exp_12m_prev'], 2)}% in "
                     f"{MON_L[pm.month - 1]}) as headline inflation rose to {n(q_['yoy'], 2)}% in {'early' if q_['half'] == 1 else 'late'} "
                     f"{MON_L[int(q_['period'][5:7]) - 1]}.")
        elif es:
            short = (f"{BASIS_WORD['es'].capitalize()} de la encuesta de Banxico a analistas"
                     + (", de vuelta dentro del intervalo de 2%–4%" if back_in else ", por encima del intervalo de 2%–4%" if out_ else "")
                     + f"; {n(e['exp_12m_prev'], 2)}% en {MES_L[pm.month - 1]}.")
        else:
            short = (f"{BASIS_WORD['en'].capitalize()} of Banxico’s survey of analysts"
                     + (", back inside the 2%–4% range" if back_in else ", now above the 2%–4% range" if out_ else "")
                     + f"; {n(e['exp_12m_prev'], 2)}% in {MON_L[pm.month - 1]}.")
        kick, src = ("Encuesta de Banxico", f"Fuente: Elaboración propia con datos de la Encuesta de Expectativas de Banxico ({BASIS_WORD['es']}).") if es else (
            "Banxico survey", f"Source: Author’s calculations based on Banxico’s private-sector expectations survey ({BASIS_WORD['en']}).")
    else:
        line = f"TASA EN {n(p['rate'], 2)}%" if es else f"POLICY RATE AT {n(p['rate'], 2)}%"
        short = (f"La tasa real ex ante está en {n(p['real_ex_ante'], 2)}%." if es
                 else f"The ex-ante real rate stands at {n(p['real_ex_ante'], 2)}%.")
        kick, src = ("Política monetaria", "Fuente: Elaboración propia con datos de Banxico.") if es else (
            "Monetary policy", "Source: Author’s calculations based on Banxico data.")
    title = ((("La expectativa de inflación a 12 meses baja a " if es else "12-month inflation expectations ease to ")
              + f"{n(s['expectations']['exp_12m'], 2)}%") if lead == "expectations" and not line.startswith("INFLA")
             else line.capitalize())
    return {"kicker": kick, "lines": [line], "short": short, "dek": short, "source": src, "title": title}


# --- charts ------------------------------------------------------------------------------------
def data_px(pg: Page, ax, xy):
    import matplotlib.dates as mdates
    xv = mdates.date2num(xy[0]) if isinstance(xy[0], (pd.Timestamp, date)) else xy[0]
    disp = ax.transData.transform((xv, float(xy[1])))
    return pg.ax.transData.inverted().transform(disp)


def annotate(pg: Page, ax, xy, offset, label, color=INK, rad=0.3, size=27, ha="left"):
    """Hand-style annotation: italic serif label placed at `offset` px from the point, curved arrow to it."""
    px, py = data_px(pg, ax, xy)
    tx, ty = px + offset[0], py + offset[1]
    first = label.split("\n")[0]
    pg.text(tx, ty, label, size, color, SERIF_D, "medium", "italic", ha=ha, va="top", linespacing=1.0)
    lw_ = pg.width(first, size, SERIF_D, "medium", "italic")
    sx = tx - 8 if ha == "left" else tx + 8
    if ha == "left" and offset[0] < 0:
        sx = tx + lw_ + 8
    if ha == "right" and offset[0] > 0:
        sx = tx - lw_ - 8
    arr = FancyArrowPatch((sx, ty + size * 0.55), (px, py - 8), connectionstyle=f"arc3,rad={rad}",
                          arrowstyle="-|>,head_length=9,head_width=4.5", color=color, lw=1.6, zorder=20,
                          shrinkA=0, shrinkB=0)
    pg.ax.add_patch(arr)


def chart_fx_weeks(pg: Page, s: dict, v: dict, lang: str, x, y, w, h, simple: bool = False):
    """Weekly change of the peso vs the dollar. Sign follows the peso: negative = weaker peso
    (magnitude = change in the FIX, the convention Banxico and the press use)."""
    wk = v["fx_rank"]["weeks"]
    dts = pd.to_datetime(wk["dates"])
    vals = -np.array(wk["values"])
    es = lang == "es"
    pg.text(x, y, ("Variación semanal del peso frente al dólar, % (FIX) · abajo = peso más débil" if es
                   else "Weekly change in the peso vs. the dollar, % (FIX) · down = weaker peso"), 22, MUTED, SANS)
    ax = pg.axes(x + 44, y + 44, w - 44, h - 44)
    ax.bar(dts[:-1], vals[:-1], width=5.2, color=CTX, linewidth=0)
    ax.bar(dts[-1:], vals[-1:], width=16, color=BLUE, linewidth=0, zorder=5)
    ax.axhline(0, color=INK, lw=1.0)
    lo, hi = min(vals.min(), -6) * 1.45, max(vals.max(), 4) * 1.15
    ax.set_ylim(lo, hi)
    ax.set_xlim(dts[0] - pd.Timedelta(days=20), dts[-1] + pd.Timedelta(days=40))
    ticks = [t for t in (-10, -5, 0, 5) if lo <= t <= hi]
    ax.set_yticks(ticks, [n(t, 0) if t else "0" for t in ticks])
    years = pd.date_range(f"{dts[0].year + 1}-01-01", dts[-1], freq="YS")
    ax.set_xticks(years, [str(t.year) for t in years])
    ax.tick_params(axis="x", pad=8)
    ax.tick_params(axis="y", pad=6)
    pg.fig.canvas.draw()
    cur = vals[-1]
    annotate_below(pg, ax, (dts[-1], cur), (-40, 70), ("Esta semana" if es else "This week"), BLUE, rad=0.35, size=32, ha="right")
    ser = pd.Series(vals, index=dts)
    for key, lab in EPISODES.items():
        sub = ser[ser.index.strftime("%Y-%m") == key]
        if sub.empty or sub.min() > cur:
            continue
        t = sub.idxmin()
        left = (t - dts[0]).days / (dts[-1] - dts[0]).days < 0.5
        annotate_below(pg, ax, (t, sub.min()), (60, 30) if left else (-60, 30), f"{lab[lang]}\n{mshort(key, lang)}", INK,
                       rad=-0.3 if left else 0.3, size=26, ha="left" if left else "right")
    return ax


def annotate_below(pg: Page, ax, xy, offset, label, color=INK, rad=0.3, size=27, ha="left"):
    """Like annotate(), for a bar that hangs below zero: the label sits under the bar end."""
    px, py = data_px(pg, ax, xy)
    tx, ty = px + offset[0], py + offset[1]
    pg.text(tx, ty, label, size, color, SERIF_D, "medium", "italic", ha=ha, va="top", linespacing=1.0)
    sx = tx - 8 if ha == "left" else tx + 8
    arr = FancyArrowPatch((sx, ty + size * 0.35), (px, py + 8), connectionstyle=f"arc3,rad={rad}",
                          arrowstyle="-|>,head_length=9,head_width=4.5", color=color, lw=1.6, zorder=20, shrinkA=0, shrinkB=0)
    pg.ax.add_patch(arr)


def chart_line(pg: Page, payload: dict, title: str, sub: str, x, y, w, h, band=None):
    dts = pd.to_datetime(payload["dates"])
    vals = np.array(payload["values"])
    pg.text(x, y, title, 22, INK, SANS, "semibold")
    pg.text(x, y + 32, sub, 19, MUTED, SANS)
    ax = pg.axes(x + 44, y + 74, w - 90, h - 74)
    if band:
        ax.axhspan(band[0], band[1], color=PAPER_2, lw=0)
    ax.plot(dts, vals, color=INK, lw=2.4)
    ax.plot(dts[-1:], vals[-1:], "o", ms=11, color=BLUE, mec=PAPER, mew=2)
    ax.text(dts[-1], vals[-1], f"  {n(vals[-1], 2)}", color=INK, fontsize=pt(26), family=SANS, fontweight="extra bold",
            va="center")
    import matplotlib.dates as mdates
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    return ax


# --- pages (v7: 6 páginas, títulos con el dato, firma de columnista) -----------------------------
HL = 124
Y_KICK = 168
Y_HEAD = 226
Y_SRC = H - 168
ROLE = {"es": "Economista Senior", "en": "Senior Economist"}


def head_lines(pg: Page, text: str, size: float = HL, maxw: float = CW) -> tuple:
    """One line if it fits; otherwise two balanced lines; shrink only if two lines still overflow."""
    if pg.width(text, size, DISPLAY, "extra bold") <= maxw:
        return [text], size
    words = text.split()
    best = None
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        wmax = max(pg.width(a, size, DISPLAY, "extra bold"), pg.width(b, size, DISPLAY, "extra bold"))
        if best is None or wmax < best[0]:
            best = (wmax, [a, b])
    wmax, lines = best
    return lines, (size if wmax <= maxw else size * maxw / wmax)


def inner(pg: Page, kick: str, title: str, dek: Optional[str], num, run, lang, page) -> float:
    header(pg, num, run, lang, page)
    kicker(pg, Y_KICK, kick)
    lines, size = head_lines(pg, title)
    y = Y_HEAD
    for k, l in enumerate(lines):
        pg.text(M, y + k * size * 1.0, l, size, INK, DISPLAY, "extra bold")
    y += len(lines) * size * 1.0 + 22
    if dek:
        y = pg.justify(M, y, dek, 36, CW, 1.25, INK, SERIF_D, "medium", "italic") + 10
    return y + 36


def short_event(what: str) -> str:
    """Agenda label for the back cover: drop the period; keep an acronym when the name has one (ENOE)."""
    w = what.split(" (")[0]
    if w.startswith("Quarterly Report"):
        return "Banxico " + w
    if ", " in w and w.split(", ")[-1].isupper():
        return w.split(", ")[-1]
    return w


def src_line(pg: Page, txt: str, dark=False):
    lines = pg.wrap(txt, 19, CW, SANS)
    y0 = Y_SRC - 24 * (len(lines) - 1)
    for k, ln in enumerate(lines):
        pg.text(M, y0 + 24 * k, " ".join(ln) if isinstance(ln, list) else ln, 19, ON_INK if dark else MUTED, SANS)


def byline(pg: Page, x: float, y: float, lang: str, dark: bool = False):
    """Columnist byline: 'Por' + name in bold sans + role in italic serif."""
    fg, sub = (PAPER, ON_INK) if dark else (INK, MUTED)
    por = "Por " if lang == "es" else "By "
    pg.text(x, y, por, 26, sub, SERIF_D, "medium", "italic", va="baseline")
    x += pg.width(por, 26, SERIF_D, "medium", "italic") + 4
    pg.text(x, y, AUTHOR, 26, fg, SANS, "extra bold", va="baseline")
    x += pg.width(AUTHOR, 26, SANS, "extra bold")
    pg.text(x, y, f", {ROLE[lang]}", 26, sub, SERIF_D, "medium", "italic", va="baseline")


def page_cover(s, v, t, lang, num, run) -> Page:
    es = lang == "es"
    pg = Page()
    lead = lead_of(t)
    cc = cover_copy(s, v, lead, lang)
    pg.rect(0, 0, W, 250, BLUE)
    draw_logo(pg.ax, M, 52, 104, PAPER, PAPER, BLUE, accent=PAPER)
    nw = pg.width(str(num), 170, DISPLAY, "extra bold")
    pg.text(W - M, 40, str(num), 170, PAPER, DISPLAY, "extra bold", ha="right")
    pg.text(W - M - nw - 12, 40, "Nº" if es else "No.", 34, PAPER, DISPLAY, "extra bold", ha="right")
    pg.text(M, 204, track((dlong(run, "es") + "  ·  Boletín semanal de economía mexicana" if es
                           else dlong(run, "en") + "  ·  Weekly briefing on Mexico’s economy").upper()), 16, PAPER, SANS, "semibold")
    kicker(pg, 292, cc["kicker"])
    size = pg.fit(cc["lines"], CW, cap=170)
    pg.text(M, 334, cc["lines"][0], size, INK, DISPLAY, "extra bold")
    y = 334 + size * 1.0 + 26
    y = pg.justify(M, y, cc["short"], 38, CW, 1.22, INK, SERIF_D, "medium", "italic") + 22
    byline(pg, M, y + 26, lang)
    y += 26 + 44
    pg.hline(y, color=RULE)
    y += 34
    bottom = Y_SRC - 70
    if lead == "fx":
        chart_fx_weeks(pg, s, v, lang, M, y, CW, bottom - y)
    elif lead == "inflation":
        chart_line(pg, s["inflation"]["chart"], "Inflación anual, %" if es else "Annual inflation, %",
                   "Franja: intervalo de variabilidad de Banxico (2%–4%) alrededor de la meta de 3%" if es else "Band: Banxico’s 2%–4% variability interval around the 3% target", M, y, CW, bottom - y, band=(2, 4))
    elif lead == "expectations":
        chart_line(pg, s["expectations"]["chart"], f"Expectativa de inflación a 12 meses, {BASIS_WORD['es']}, %" if es
                   else f"12-month inflation expectation, {BASIS_WORD['en']}, %",
                   "Franja: intervalo de variabilidad de Banxico (2%–4%) alrededor de la meta de 3%" if es else "Band: Banxico’s 2%–4% variability interval around the 3% target", M, y, CW, bottom - y, band=(2, 4))
    elif lead == "activity":
        chart_line(pg, s["activity"]["yoy_chart"], "IGAE, variación anual, %" if es else "IGAE, year-on-year change, %",
                   "Serie desestacionalizada" if es else "Seasonally adjusted", M, y, CW, bottom - y)
    else:
        chart_line(pg, s["policy"]["real_chart"], "Tasa real ex ante, %" if es else "Ex-ante real rate, %",
                   "Franja: rango neutral de Banxico" if es else "Band: Banxico's neutral range", M, y, CW, bottom - y,
                   band=tuple(s["policy"]["neutral_range"]))
    src_line(pg, cc["source"])
    footer(pg, 1, lang)
    return pg


def page_thermo(s, v, t, lang, num, run) -> Page:
    es = lang == "es"
    pg = Page()
    sc, rows = v["thermo_score"], v["thermometer"]
    names = {"es": {"inflation": "Inflación general", "core": "Inflación subyacente", "expectations": "Expectativas de inflación",
                    "real_rate": "Tasa real (ex ante)", "fx": "Peso frente al dólar (semanal)", "activity": "Actividad (mensual)"},
             "en": {"inflation": "Headline inflation", "core": "Core inflation", "expectations": "Inflation expectations",
                    "real_rate": "Real rate (ex ante)", "fx": "Peso vs. dollar (w/w)", "activity": "Economic activity (m/m)"}}[lang]
    word = {"es": {"estable": "Estable", "vigilancia": "Vigilancia", "tension": "Tensión", "na": "s. d."},
            "en": {"estable": "Stable", "vigilancia": "Watch", "tension": "Alert", "na": "n/a"}}[lang]
    mo = lambda iso: MES[lang][int(iso[5:7]) - 1]
    ip, ep = mo(s["inflation"]["period"]), mo((s.get("expectations") or {}).get("period", s["inflation"]["period"]))
    q = s["inflation"].get("q")
    if q:  # newer fortnightly print
        ip = (f"{q['half']}a qna. {mo(q['period'] + '-01')}" if es else f"{q['half']}H {mo(q['period'] + '-01')}")
        if es:
            names["core"] = "Subyacente"
    for k in ("inflation", "core"):
        names[k] += f" ({ip})"
    names["expectations"] += f" ({ep})"
    if s["fx"].get("base") == "prev_issue":
        names["fx"] = (f"Peso desde {dshort(s['fx']['base_date'], 'es')} (+ = fuerte)" if es
                       else f"Peso since {dshort(s['fx']['base_date'], 'en')} (+ = stronger)")
    if s.get("activity"):
        names["activity"] = (f"Actividad ({mo(s['activity']['period'])}, mensual)" if es
                             else f"Economic activity ({mo(s['activity']['period'])}, m/m)")
    red = [names[r["key"]].lower() for r in rows if r["state"] == "tension"]
    if es:
        title = (f"{sc['tension']} DE 6 SEÑALES EN ROJO" if sc["tension"] else
                 f"CERO EN ROJO, {sc['vigilancia']} EN VIGILANCIA" if sc["vigilancia"] else "NINGUNA SEÑAL EN ROJO")
        dek = (f"En tensión: {' y '.join(red)}." if red else "Ninguna de las seis señales está en tensión.")
        pv = v.get("thermo_prev")
        if pv and pv["tension"] != sc["tension"]:
            dek = (f"En el Nº {num - 1}: {pv['tension']} en rojo" + (f" ({' y '.join(pv['red_es'])})" if pv["red_es"] else "") + ".")
    else:
        title = (f"{sc['tension']} OF 6 SIGNALS FLASH RED" if sc["tension"] else
                 f"NO RED FLAGS, {sc['vigilancia']} ON WATCH" if sc["vigilancia"] else "NO RED FLAGS")
        red_en = [{"Exchange rate": "the exchange rate", "Economic activity": "economic activity"}.get(names[r["key"]], names[r["key"]].lower())
                  for r in rows if r["state"] == "tension"]
        dek = (f"On alert: {' and '.join(red_en)}." if red_en else "None of the six signals is on alert.")
        pv = v.get("thermo_prev")
        if pv and pv["tension"] != sc["tension"]:
            dek = (f"No. {num - 1} had {pv['tension']} in red" + (f" ({' and '.join(pv['red_en'])})" if pv["red_en"] else "") + ".")
    show_dek = bool(v.get("thermo_prev")) and v["thermo_prev"]["tension"] != sc["tension"]
    y = inner(pg, "Termómetro MX Macro" if es else "MX Macro thermometer", title, dek if show_dek else None, num, run, lang, 2)
    order = {"tension": 0, "vigilancia": 1, "estable": 2, "na": 3}
    rh = (Y_SRC - 40 - y) / 6
    pg.hline(y, color=INK, lw=1.4)
    for r in sorted(rows, key=lambda r: order[r["state"]]):
        cy = y + rh / 2
        pg.rect(M, cy - 14, 28, 28, STATE_COLOR.get(r["state"], MUTED))
        pg.text(M + 52, cy, names[r["key"]], 34, INK, SANS, "semibold", va="center")
        val = r["value"]
        if r["key"] == "fx" and val is not None:
            val = -val  # peso convention: negative = weaker peso
        vs = (n(val, 1 if r["key"] in ("fx", "activity") else 2, r["key"] in ("fx", "activity")) + "%") if val is not None else "–"
        pg.text(M + 720, cy, vs, 56, INK, DISPLAY, "extra bold", ha="right", va="center")
        pg.text(W - M, cy, word[r["state"]], 30, STATE_COLOR.get(r["state"], MUTED), SANS, "extra bold", ha="right", va="center")
        y += rh
        pg.hline(y)
    src_line(pg, "Fuente: Elaboración propia con datos de INEGI y Banxico. Tipo de cambio y actividad se califican por cambios, no por niveles. Reglas en el post." if es
             else "Source: Author’s calculations based on INEGI and Banxico data. FX and activity are scored on changes, not levels. Methodology in the post.")
    footer(pg, 2, lang)
    return pg


def page_peers(s, v, t, lang, num, run) -> Page:
    from valueadd import PEER_NAMES
    es = lang == "es"
    pg = Page()
    pr = v["peers"]
    mx = next(r for r in pr["rows"] if r["c"] == "MX")
    nm = PEER_NAMES[lang]
    above = [nm[r["c"]] for r in pr["rows"][: pr["mx_rank"] - 1]]
    ordn = {"es": ["", "PRIMERO", "SEGUNDO", "TERCERO", "CUARTO", "QUINTO", "SEXTO"],
            "en": ["", "1ST", "2ND", "3RD", "4TH", "5TH", "6TH"]}
    mp = pr.get("mx_prev")
    moved = mp and abs(mx["real"] - mp["real"]) >= 0.1
    if es:
        title = f"MÉXICO, {ordn['es'][pr['mx_rank']]} EN TASA REAL"
        dek = (f"Solo por debajo de {' y '.join(above)}." if above else "La más alta del grupo.")
        if moved:
            title = f"{'BAJA' if mx['real'] < mp['real'] else 'SUBE'} LA TASA REAL DE MÉXICO"
            dek = (f"{n(mx['real'])} pp con la inflación de {MES_L[int(mx['cpi_month'][5:7]) - 1]}, desde {n(mp['real'])} pp en "
                   f"{MES_L[int(mp['cpi_month'][5:7]) - 1]}. Sigue en el lugar {pr['mx_rank']} de {pr['n']}"
                   + (f", detrás de {' y '.join(above)}." if above else "."))
    else:
        title = f"MEXICO RANKS {ordn['en'][pr['mx_rank']]} IN REAL RATES"
        dek = (f"Behind only {' and '.join(above)}." if above else "The highest in the group.")
        if moved:
            title = f"MEXICO’S REAL RATE {'EASES' if mx['real'] < mp['real'] else 'RISES'}"
            dek = (f"{n(mx['real'])} pp with {MON_L[int(mx['cpi_month'][5:7]) - 1]} inflation, from {n(mp['real'])} pp in "
                   f"{MON_L[int(mp['cpi_month'][5:7]) - 1]}. Still {ordn['en'][pr['mx_rank']].lower()} of {pr['n']}"
                   + (f", behind {' and '.join(above)}." if above else "."))
    y = inner(pg, "México frente a LatAm y EE. UU." if es else "Mexico vs. LatAm and the US", title, dek, num, run, lang, 3)
    pg.text(M, y - 10, ("Tasa de política menos inflación anual más reciente (ex post), pp" if es
                        else "Policy rate minus latest annual CPI inflation (ex post), pp"), 22, MUTED, SANS)
    y += 34
    rows = pr["rows"]
    avail = Y_SRC - 60 - y
    bh = min(84, avail / len(rows) * 0.62)
    gap = (avail - bh * len(rows)) / max(len(rows) - 1, 1)
    bx0 = M + 260
    vmax = max(r["real"] for r in rows)
    vmin = min(0, min(r["real"] for r in rows))
    scale = (CW - 260 - 110) / (vmax - vmin)
    zero = bx0 + (-vmin) * scale
    for k, r in enumerate(rows):
        yy = y + k * (bh + gap)
        mxr = r["c"] == "MX"
        pg.text(M, yy + bh / 2, nm[r["c"]], 32, INK, SANS, "extra bold" if mxr else "regular", va="center")
        x0, x1 = sorted([zero, zero + r["real"] * scale])
        pg.rect(x0, yy, max(x1 - x0, 3), bh, BLUE if mxr else CTX, z=3)
        pg.text(max(x1, zero) + 14, yy + bh / 2, n(r["real"] if abs(r["real"]) >= 0.05 else 0.0), 44, INK, DISPLAY, "extra bold", va="center")
    pg.vline(zero, y - 6, y + len(rows) * (bh + gap) - gap + 6, INK, 1.4)
    lg = (pr.get("lagging") or {}).items()
    ab = {"es": {"US": "EE. UU."}, "en": {"US": "US"}}
    lag_es = (" (" + "; ".join(f"{ab['es'].get(c, nm[c])}: {mshort(m_, 'es')}" for c, m_ in lg) + ")") if lg else ""
    lag_en = (" (" + "; ".join(f"{ab['en'].get(c, nm[c])}: {mshort(m_, 'en')}" for c, m_ in lg) + ")") if lg else ""
    src_line(pg, f"Fuente: Elaboración propia con datos de BIS y Banxico. Inflación de {mshort(pr['cpi_month'], 'es')}{lag_es}." if es
             else f"Source: Author’s calculations based on BIS and Banxico data. CPI as of {mshort(pr['cpi_month'], 'en')}{lag_en}.")
    footer(pg, 3, lang)
    return pg


def page_dollar(s, v, t, lang, num, run) -> Page:
    """Was the peso's fall broad dollar strength? Currencies: negative = weaker vs the dollar;
    dollar index: positive = stronger dollar."""
    es = lang == "es"
    pg = Page()
    db = v["dollar"]
    peso_only = db["usd_broad"] < db["usd_mxn_h10"] / 2
    if es:
        title = "NO FUE UN DÓLAR FUERTE" if peso_only else "FUE UN DÓLAR FUERTE"
        dek = ("El real y el peso cayeron mucho más de lo que subió el dólar." if peso_only
               else "El dólar subió frente a casi todas las monedas.")
    else:
        title = "NOT DOLLAR STRENGTH" if peso_only else "IT WAS DOLLAR STRENGTH"
        dek = ("The real and the peso fell far more than the dollar rose." if peso_only
               else "The dollar rose against almost every currency.")
    y = inner(pg, "¿Por qué cayó el peso?" if es else "Why did the peso fall?", title, dek, num, run, lang, 4)
    st, en_ = pd.Timestamp(db["start"]), pd.Timestamp(db["end"])
    pg.text(M, y - 10, (f"Variación del {st.day} al {dshort(db['end'], 'es')}, % · datos de la Fed (otra semana que el FIX)" if es
                        else f"{MES['en'][st.month - 1]}. {st.day}–{en_.day}, % change · Fed data (differs from the FIX week)"), 22, MUTED, SANS)
    y += 40
    items = [("Real brasileño frente al dólar" if es else "Brazilian real vs. dollar", -db["usd_brl"], CTX, False),
             ("Peso mexicano frente al dólar" if es else "Mexican peso vs. dollar", -db["usd_mxn_h10"], BLUE, True),
             ("Dólar frente a una canasta amplia" if es else "Dollar vs. a broad basket", db["usd_broad"], INK, False)]
    lo = min(0, min(x for _, x, _, _ in items))
    hi = max(0, max(x for _, x, _, _ in items))
    lab_room = 150
    scale = (CW - 2 * lab_room) / (hi - lo)
    zero = M + lab_room + (-lo) * scale
    bh = 84
    step = (Y_SRC - 60 - y) / 3
    for k, (lab, val, col, bold) in enumerate(items):
        yy = y + k * step + (step - bh - 44) / 2
        pg.text(M, yy, lab, 30, INK, SANS, "extra bold" if bold else "regular")
        x0, x1 = sorted([zero, zero + val * scale])
        pg.rect(x0, yy + 44, max(x1 - x0, 3), bh, col, z=3)
        if val < 0:
            pg.text(x0 - 14, yy + 44 + bh / 2, f"{n(val, 1, True)}%", 40, INK, DISPLAY, "extra bold", ha="right", va="center")
        else:
            pg.text(x1 + 14, yy + 44 + bh / 2, f"{n(val, 1, True)}%", 40, INK, DISPLAY, "extra bold", va="center")
        pg.vline(zero, yy + 34, yy + 44 + bh + 10, INK, 1.4)
    src_line(pg, "Fuente: Elaboración propia con datos de la Reserva Federal (H.10). Negativo = la moneda se debilita." if es
             else "Source: Author’s calculations based on Federal Reserve H.10 data. Negative = weaker currency.")
    footer(pg, 4, lang)
    return pg


def page_business(s, v, t, lang, num, run) -> Page:
    es = lang == "es"
    pg = Page()
    ic = v["import_cost"]
    up = ic["diff"] >= 0
    title = ("IMPORTAR CUESTA MÁS" if up else "IMPORTAR CUESTA MENOS") if es else ("IMPORTS GOT PRICIER" if up else "IMPORTS GOT CHEAPER")
    if abs(s["fx"]["chg_1w_pct"] or 0) < 0.5:
        pc = n(abs(s["fx"]["chg_1w_pct"] or 0), 1)
        title = (f"EL COSTO {'SUBE' if up else 'BAJA'} {pc}%" if es else f"IMPORT COSTS {'UP' if up else 'DOWN'} {pc}%")
    yh = year_high(s["fx"])
    if yh:
        title = (("DÓLAR EN MÁXIMO DEL AÑO" if yh["at_high"] else "DÓLAR CERCA DEL MÁXIMO DEL AÑO") if es
                 else ("DOLLAR AT 1-YEAR HIGH" if yh["at_high"] else "DOLLAR NEAR 1-YEAR HIGH"))
    dek = "Por cada USD 100,000 importados pagas hoy:" if es else "For every US$100,000 in imports, you now pay:"
    y = inner(pg, "Para tu empresa" if es else "For your business", title, dek, num, run, lang, 5)
    big = f"{abs(yh['diff'] if yh else ic['diff']):,.0f}"
    size = pg.fit([big], CW, cap=280)
    block = size * 1.0 + 70
    y += max(0, (Y_SRC - 60 - y - block) / 2) - 20
    pg.text(M - 4, y, big, size, BLUE, DISPLAY, "extra bold")
    y += size * 1.0 + 30
    if yh:
        sub_ = (f"pesos más que en el mínimo del {dshort(yh['low_date'], 'es')} (FIX {n(yh['low'], 2)}→{n(s['fx']['value'], 2)})." if es
                else f"more pesos than at the {dshort(yh['low_date'], 'en')} low (FIX {n(yh['low'], 2)}→{n(s['fx']['value'], 2)}).")
    else:
        sub_ = (f"pesos {'más' if up else 'menos'} {since_label(s['fx'], 'es', num)}." if es
                else f"{'more' if up else 'fewer'} pesos {since_label(s['fx'], 'en', num)}.")
    for k, ln in enumerate(pg.wrap(sub_, 40, CW, SERIF_D, "medium", "italic")):
        pg.text(M, y + 50 * k, " ".join(ln) if isinstance(ln, list) else ln, 40, INK, SERIF_D, "medium", "italic")
    src_line(pg, "Fuente: Cálculo propio con el FIX de Banxico. La cuenta completa, en el texto del post." if es
             else "Source: Author’s calculation based on Banxico’s FIX rate. Full math in the post.")
    footer(pg, 5, lang)
    return pg


# back-cover priority for a senior reader (lower = first); unlisted keys go last
AGENDA_RANK = {"banxico": 0, "fomc": 0, "inpc_m": 1, "inpc_q": 1, "encuesta": 1, "bls": 2, "pib_o": 2, "igae": 3,
               "enoe": 3, "minutas": 3, "informe": 3, "ioae": 4, "imai": 4, "consumo": 5, "inversion": 5}


def page_back(s, v, t, lang, num, run) -> Page:
    """Back cover: what's next, next issue, author block with the email (only place it appears)."""
    es = lang == "es"
    pg = Page(INK)
    draw_logo(pg.ax, M, 76, 96, PAPER, BLUE, WHITE, None, ON_INK, accent=BLUE_LT)
    y = 230
    pg.hline(y, color=BLUE_LT, lw=3.2)
    pg.text(M, y + 40, track("LO QUE VIENE" if es else "COMING UP"), 22, BLUE_LT, SANS, "extra bold")
    y += 92
    days: Dict[str, List[dict]] = {}
    for r in t["agenda"]:
        days.setdefault(r["day"], []).append(r)
    rank = lambda e: AGENDA_RANK.get(e.get("key", ""), 9)  # noqa: E731
    for day in days:
        days[day] = sorted(days[day], key=rank)
    for day, evs in list(days.items())[:4]:
        d0 = day.split()
        pg.text(M, y, day.upper(), 30, PAPER, DISPLAY, "extra bold")
        pg.text(M + 230, y, " · ".join(short_event(e["what"]) for e in evs[:2]), 28, PAPER, SERIF)
        y += 56
    y += 30
    pg.hline(y, color=ON_INK, lw=0.8)
    nxt = calendario.issue_date(num + 1)
    pg.text(M, y + 40, track("SIGUIENTE NÚMERO" if es else "NEXT ISSUE"), 22, BLUE_LT, SANS, "extra bold")
    lines = ([f"Nº {num + 1}", f"{calendario.weekday(nxt, 'es').upper()} {nxt.day} DE {MES_L[nxt.month - 1].upper()}"] if es
             else [f"NO. {num + 1}", f"{calendario.weekday(nxt, 'en').upper()}, {MON_L[nxt.month - 1].upper()} {nxt.day}"])
    size = min(96, pg.fit(lines, CW))
    yy = y + 86
    for k, l in enumerate(lines):
        pg.text(M, yy + k * size, l, size, PAPER, DISPLAY, "extra bold")
    yy += len(lines) * size + 24
    pg.text(M, yy, "Sígueme para recibirlo." if es else "Follow me so you don’t miss it.", 40, PAPER, SERIF_D, "medium", "italic")
    # author block
    ay = H - 400
    pg.hline(ay, color=ON_INK, lw=0.8)
    pg.text(M, ay + 46, AUTHOR, 56, PAPER, DISPLAY, "extra bold")
    pg.text(M, ay + 122, ROLE[lang], 30, ON_INK, SERIF_D, "medium", "italic")
    pg.text(M, ay + 172, EMAIL, 30, BLUE_LT, SANS, "semibold")
    footer(pg, TOTAL, lang, dark=True, swipe=False)
    return pg


def render(s: dict, v: dict, t: dict, lang: str, out_dir: Path, num: int = 1) -> dict:
    global TOTAL, PAGE
    tl = t[lang]
    run = date.fromisoformat(s["run_date"])
    builders = [page_cover, page_thermo, page_peers, page_dollar, page_business, page_back]
    if not v.get("peers"):
        builders.remove(page_peers)
    if not v.get("dollar"):
        builders.remove(page_dollar)
    TOTAL = len(builders)
    global NUM_ISSUE
    NUM_ISSUE = num
    pages = []
    for k, b in enumerate(builders, 1):
        PAGE = k
        pages.append(b(s, v, tl, lang, num, run))
    PAGE = 0
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = out_dir / f"carousel_{lang}.pdf"
    png_dir = out_dir / f"slides_{lang}"
    png_dir.mkdir(exist_ok=True)
    for old in png_dir.glob("*.png"):
        old.unlink()
    meta = {"Title": f"MX Macro Monitor Nº {num}", "Author": f"{AUTHOR} <{EMAIL}>",
            "Subject": "Boletín semanal de economía mexicana" if lang == "es" else "Weekly briefing on Mexico’s economy"}
    with PdfPages(pdf_path, metadata=meta) as pdf:
        for k, pg in enumerate(pages, 1):
            pdf.savefig(pg.fig, facecolor=pg.bg)
            pg.fig.savefig(png_dir / f"{k:02d}.png", dpi=100, facecolor=pg.bg)
            plt.close(pg.fig)
    return {"pdf": pdf_path, "png_dir": png_dir, "n": len(pages)}


# --- post copy -----------------------------------------------------------------------------------
def edition_number(run: date) -> int:
    return calendario.edition_number(run)


def _story(s: dict, v: dict, lang: str, num: int) -> dict:
    """Shared facts for the post and the comment, so both carry the same figures."""
    es = lang == "es"
    e, i, f, p = s.get("expectations") or {}, s["inflation"], s["fx"], s["policy"]
    q, sc, pr, pv, ic = i.get("q"), v["thermo_score"], v.get("peers"), v.get("thermo_prev"), v["import_cost"]
    nm = PEER_NAMES_ES if es else PEER_EN
    out = {}
    pm = MES_L if es else MON_L
    # hook: survey vs. the newest CPI print, when the issue leads with the survey
    if lead_of_lang(lang) == "expectations" and e:
        back_in = e["exp_12m_prev"] > INFL_HI >= e["exp_12m"]
        prev_m = pm[(pd.Timestamp(e["period"] + "-01") - pd.DateOffset(months=1)).month - 1]
        cut = e["exp_12m"] < e["exp_12m_prev"]
        if es:
            hook = (f"Los analistas {'bajaron' if cut else 'subieron'} a {n(e['exp_12m'], 2)}% su inflación esperada a 12 meses"
                    + (", de vuelta dentro del intervalo de 2%–4% de Banxico" if back_in else ""))
            ctx = f"{BASIS_WORD['es'].capitalize()} de la encuesta de Banxico publicada el {dshort(s['run_date'], 'es')} ({n(e['exp_12m_prev'], 2)}% en {prev_m})."
        else:
            hook = (f"Analysts {'cut' if cut else 'raise'} their 12-month inflation forecast to {n(e['exp_12m'], 2)}%"
                    + (", back inside Banxico’s 2%–4% range" if back_in else ""))
            ctx = f"{BASIS_WORD['en'].capitalize()} of Banxico’s survey, released {dshort(s['run_date'], 'en')} ({n(e['exp_12m_prev'], 2)}% in {prev_m})."
        if q and q["yoy"] > i["yoy"]:
            hook += (f", aunque la inflación general subió a {n(q['yoy'], 2)}%" if es
                     else f", even as headline inflation rose to {n(q['yoy'], 2)}%")
            ctx += (f" Inflación: INEGI, {'primera' if q['half'] == 1 else 'segunda'} quincena de {pm[int(q['period'][5:7]) - 1]} "
                    f"({n(i['yoy'], 2)}% en {pm[int(i['period'][5:7]) - 1]})." if es else
                    f" CPI: INEGI, {'first' if q['half'] == 1 else 'second'} half of {pm[int(q['period'][5:7]) - 1]} "
                    f"({n(i['yoy'], 2)}% in {pm[int(i['period'][5:7]) - 1]}).")
        out["hook"], out["ctx"] = hook + ".", ctx
        if q and cut and q["yoy"] > i["yoy"]:
            nb = next_event("banxico", s["run_date"])
            weak = year_high(f)
            mq = pm[int(q["period"][5:7]) - 1]
            if es:
                out["hook"] = (f"México: la inflación general subió a {n(q['yoy'], 2)}% en la {'primera' if q['half'] == 1 else 'segunda'} quincena de {mq}, "
                               f"pero los analistas bajaron su pronóstico a 12 meses a {n(e['exp_12m'], 2)}%. La subyacente baja ({n(q['core'], 2)}%)."
                               + (f" ¿Puede Banxico ver a través del alza el {dshort(nb, 'es')}" + (" con el peso cerca de su mínimo del año?" if weak else "?") if nb else ""))
            else:
                out["hook"] = (f"Mexico: headline inflation rose to {n(q['yoy'], 2)}% in {'early' if q['half'] == 1 else 'late'} {mq}, yet analysts cut "
                               f"their 12-month forecast to {n(e['exp_12m'], 2)}%. Core is easing ({n(q['core'], 2)}%)."
                               + (f" Can Banxico look through it on {dshort(nb, 'en')}" + (" with the peso near a 1-year low?" if weak else "?") if nb else ""))
            out["brand_ctx"] = True
    else:
        cc = cover_copy(s, v, lead_of_lang(lang), lang)
        out["hook"], out["ctx"] = " ".join(cc["lines"]).capitalize() + ".", cc["short"]
    lines = []
    if q:
        half = ("primera" if q["half"] == 1 else "segunda") if es else ("first" if q["half"] == 1 else "second")
        mq, mi = pm[int(q["period"][5:7]) - 1], pm[int(i["period"][5:7]) - 1]
        if es:
            l = (f"Precios: la subyacente {'baja' if q['core'] < i['core'] else 'sube'} a {n(q['core'], 2)}% anual en la {half} quincena "
                 f"de {mq} ({n(i['core'], 2)}% en {mi})")
            if q.get("noncore") is not None:
                l += f"; la no subyacente llega a {n(q['noncore'], 2)}%"
            if q.get("drivers_es") and q.get("chg") is not None:
                d_ = q["drivers_es"]
                l += f". {d_[0].upper() + d_[1:]} explican la mayor parte del alza quincenal de {n(q['chg'], 2)}%"
        else:
            l = (f"Prices: core {'eased' if q['core'] < i['core'] else 'rose'} to {n(q['core'], 2)}% y/y in the {half} half of {mq} "
                 f"({n(i['core'], 2)}% in {mi})")
            if q.get("noncore") is not None:
                l += f"; non-core reached {n(q['noncore'], 2)}%"
            if q.get("drivers_en") and q.get("chg") is not None:
                d_ = q["drivers_en"]
                l += f". {d_[0].upper() + d_[1:]} account for most of the {n(q['chg'], 2)}% fortnightly rise"
        lines.append(l + ".")
    if es:
        l = f"Termómetro MX Macro: {sc['tension']} de 6 señales en rojo"
        if pv and pv["tension"] != sc["tension"]:
            l += f" ({pv['tension']} en el Nº {num - 1}" + (f": {' y '.join(pv['red_es'])}" if pv["red_es"] else "") + ")"
        l += f", {sc['vigilancia']} en vigilancia y {sc['estable']} estable" + ("s" if sc["estable"] != 1 else "") + "."
    else:
        l = f"MX Macro thermometer: {sc['tension']} of 6 signals in tension"
        if pv and pv["tension"] != sc["tension"]:
            l += f" ({pv['tension']} in No. {num - 1}" + (f": {' and '.join(pv['red_en'])}" if pv["red_en"] else "") + ")"
        l += f", {sc['vigilancia']} on watch and {sc['estable']} stable."
    lines.append(l)
    if pr:
        mx = next(r for r in pr["rows"] if r["c"] == "MX")
        above = [nm[r["c"]] for r in pr["rows"][: pr["mx_rank"] - 1]]
        mp = pr.get("mx_prev")
        mm = pm[int(mx["cpi_month"][5:7]) - 1]
        if es:
            l = f"Tasa real ex post: {n(mx['real'])} pp con la inflación de {mm}"
            if mp:
                l += f" ({n(mp['real'])} pp con la de {pm[int(mp['cpi_month'][5:7]) - 1]})"
            l += f"; México {'sigue en' if mp else 'ocupa'} el lugar {pr['mx_rank']} de {pr['n']} pares" + (f", detrás de {' y '.join(above)}." if above else ".")
        else:
            l = f"Ex-post real rate: {n(mx['real'])} pp with {mm} CPI"
            if mp:
                l += f" ({n(mp['real'])} pp with {pm[int(mp['cpi_month'][5:7]) - 1]})"
            l += (f"; Mexico {'still ' if mp else ''}ranks #{pr['mx_rank']} of {pr['n']} peers"
                  + (f", behind {' and '.join(above)}." if above else "."))
        lines.append(l)
    up = ic["diff"] >= 0
    yh = year_high(f)
    if yh:
        if es:
            lines.append(f"Peso: FIX de {n(f['value'], 2)} el {dshort(f['date'], 'es')}, "
                         + ("máximo de 52 semanas" if yh["at_high"] else f"{n(abs(yh['off_high']), 1)}% abajo de su máximo de 52 semanas ({n(yh['high'], 2)}, {dshort(yh['high_date'], 'es')})")
                         + f"; {n(f['value_1w_ago'], 2)} en el Nº {num - 1}. "
                         f"Importar USD 100,000 cuesta {yh['diff']:,.0f} pesos más que en el mínimo del {dshort(yh['low_date'], 'es')} ({n(yh['low'], 2)}).")
        else:
            lines.append(f"Peso: FIX at {n(f['value'], 2)} on {dshort(f['date'], 'en')}, "
                         + ("a 52-week high" if yh["at_high"] else f"{n(abs(yh['off_high']), 1)}% below its 52-week high ({n(yh['high'], 2)}, {dshort(yh['high_date'], 'en')})")
                         + f"; {n(f['value_1w_ago'], 2)} in No. {num - 1}. "
                         f"A USD 100,000 import costs MXN {yh['diff']:,.0f} more than at the {dshort(yh['low_date'], 'en')} low ({n(yh['low'], 2)}).")
    elif f.get("base") == "prev_issue":
        if es:
            lines.append(f"Peso: FIX de {n(f['value'], 2)} el {dshort(f['date'], 'es')} frente a {n(f['value_1w_ago'], 2)} en el Nº {num - 1}; "
                         f"importar USD 100,000 cuesta {abs(ic['diff']):,.0f} pesos {'más' if up else 'menos'}.")
        else:
            lines.append(f"Peso: FIX at {n(f['value'], 2)} on {dshort(f['date'], 'en')} vs. {n(f['value_1w_ago'], 2)} in No. {num - 1}; "
                         f"a USD 100,000 import costs MXN {abs(ic['diff']):,.0f} {'more' if up else 'less'}.")
    else:
        lines.append(f"Importar USD 100,000 cuesta {abs(ic['diff']):,.0f} pesos {'más' if up else 'menos'} {since_label(f, 'es', num)}." if es
                     else f"A USD 100,000 import costs MXN {abs(ic['diff']):,.0f} {'more' if up else 'less'} {since_label(f, 'en', num)}.")
    out["lines"] = lines
    return out


PEER_NAMES_ES = {"BR": "Brasil", "CO": "Colombia", "CL": "Chile", "PE": "Perú", "US": "Estados Unidos", "MX": "México"}
_LEADS: Dict[str, str] = {}


def lead_of_lang(lang: str) -> str:
    return _LEADS.get(lang) or LEAD or "fx"


def _mine(t: dict, lang: str) -> str:
    note = t[lang].get("note")
    if not note:
        return ""
    draft = note.get("estado") != "final"
    txt = note["text"]
    if lang == "es":
        return ("[BORRADOR, pendiente de Isaac] " if draft else "") + f"Mi lectura: {txt[0].lower() + txt[1:]}"
    return ("[BORRADOR, pendiente de Isaac] " if draft else "") + f"My take: {txt}"


def _how(s: dict, v: dict, lang: str, num: int) -> List[str]:
    es = lang == "es"
    f, p, e, pr, rk = s["fx"], s["policy"], s.get("expectations") or {}, v.get("peers"), v["fx_rank"]
    q = s["inflation"].get("q")
    basis_es = "mediana" if p.get("real_basis") == "median" else "media"
    basis_en = "median" if p.get("real_basis") == "median" else "mean"
    lead = lead_of_lang(lang)
    from valueadd import PEER_NAMES
    lg = ((pr or {}).get("lagging") or {}).items()
    lag = (" (" + "; ".join(f"{PEER_NAMES[lang][c]}: {mshort(m_, lang)}" for c, m_ in lg) + ")") if lg else ""
    if es:
        how = ["Cómo lo calculo:",
               f"• Expectativas y tasa real ex ante: {basis_es} de la Encuesta de Banxico ({mshort(e.get('period', s['run_date'][:7]), 'es')}); "
               f"tasa real = tasa objetivo ({n(p['rate'], 2)}%) menos esa {basis_es} = {n(p.get('real_ex_ante'), 2)}%.",
               (f"• Importación: USD 100,000 × (FIX del {dshort(f['date'], 'es')}, {n(f['value'], 4)}, menos el mínimo de 52 semanas, "
                f"{n(f['low_52w'], 4)}, del {dshort(f['low_52w_date'], 'es')})." if year_high(f) else
                f"• Importación: USD 100,000 × FIX del {dshort(f['date'], 'es')} ({n(f['value'], 2)}) menos USD 100,000 × FIX "
                + (f"del Nº {num - 1} ({dshort(f['base_date'], 'es')}, {n(f['value_1w_ago'], 2)})." if f.get("base") == "prev_issue"
                   else f"de hace 7 días ({n(f['value_1w_ago'], 2)}).")),
               *([f"• Ranking: {rk['n_weeks']} cambios semanales del FIX desde {mshort(rk['start'], 'es')} (cierre del viernes)."] if lead == "fx" else []),
               "• Termómetro: inflación general y subyacente"
               + (f" ({'primera' if q['half'] == 1 else 'segunda'} quincena de {MES_L[int(q['period'][5:7]) - 1]}, INEGI)" if q else "")
               + " y expectativas son estables a ±0.5 pp de la meta de 3% y entran en tensión fuera de 2%–4%; la tasa real, frente al rango "
               "neutral de Banxico (1.8%–3.6%); tipo de cambio y actividad, por desviaciones estándar frente a su historia (tensión desde 2).",
               *([f"• Tasa real de pares: tasa de política (BIS, {dshort(pr['rate_date'], 'es')}) menos inflación anual de "
                  f"{mshort(pr['cpi_month'], 'es')}{lag}, ex post."] if pr else [])]
        src = "Fuentes: Banxico, INEGI y BIS." if not v.get("dollar") else "Fuentes: Banxico, INEGI, BIS y Reserva Federal (H.10)."
    else:
        how = ["How I calculate it:",
               f"• Expectations and ex-ante real rate: {basis_en} of Banxico’s private-sector survey ({mshort(e.get('period', s['run_date'][:7]), 'en')}); "
               f"real rate = policy rate ({n(p['rate'], 2)}%) minus that {basis_en} = {n(p.get('real_ex_ante'), 2)}%.",
               (f"• Import cost: USD 100,000 × (the {dshort(f['date'], 'en')} FIX, {n(f['value'], 4)}, minus the 52-week low, "
                f"{n(f['low_52w'], 4)}, on {dshort(f['low_52w_date'], 'en')})." if year_high(f) else
                f"• Import cost: USD 100,000 × the {dshort(f['date'], 'en')} FIX ({n(f['value'], 2)}) minus USD 100,000 × the FIX "
                + (f"used in No. {num - 1} ({dshort(f['base_date'], 'en')}, {n(f['value_1w_ago'], 2)})." if f.get("base") == "prev_issue"
                   else f"7 days earlier ({n(f['value_1w_ago'], 2)}).")),
               *([f"• Ranking: {rk['n_weeks']} weekly changes in the FIX since {mshort(rk['start'], 'en')} (Friday close)."] if lead == "fx" else []),
               "• Thermometer: headline and core"
               + (f" ({'first' if q['half'] == 1 else 'second'} half of {MON_L[int(q['period'][5:7]) - 1]}, INEGI)" if q else "")
               + " and expectations are stable within ±0.5 pp of the 3% target and in tension outside 2%–4%; the real rate is read against "
               "Banxico’s neutral range (1.8%–3.6%); FX and activity by standard deviations versus their own history (tension from 2σ).",
               *([f"• Peer real rates: policy rate (BIS, {dshort(pr['rate_date'], 'en')}) minus annual CPI for "
                  f"{mshort(pr['cpi_month'], 'en')}{lag}, ex post."] if pr else [])]
        src = "Sources: Banco de México, INEGI and BIS." if not v.get("dollar") else "Sources: Banco de México, INEGI, BIS and Federal Reserve (H.10)."
    return how + [src]


def post_es(s: dict, v: dict, t: dict, num: int) -> str:
    """Spanish post (backup; the English one is published). Same facts and order as post_en."""
    _LEADS["es"] = lead_of(t["es"])
    st = _story(s, v, "es", num)
    mine = _mine(t, "es")
    nm = calendario.issue_date(num + 1)
    return (f"MX Macro Monitor Nº {num} · {st['hook']}\n\n{st['ctx']}\n\n" + "\n".join("→ " + l for l in st["lines"])
            + ("\n\n" + mine if mine else "") + "\n\n" + "\n".join(_how(s, v, "es", num)) + "\n\n"
            f"Cada semana, un número nuevo. Sígueme para recibir el Nº {num + 1} el {calendario.weekday(nm, 'es')} {nm.day} de {MES_L[nm.month - 1]}.\n"
            f"Contacto: {EMAIL}\n\n#EconomíaMexicana #Banxico #Inflación")


def comment_en(s: dict, v: dict, t: dict, num: int) -> str:
    _LEADS["en"] = lead_of(t["en"])
    st = _story(s, v, "en", num)
    mine = _mine(t, "en")
    return (f"English version · MX Macro Monitor No. {num}: {st['hook']} {st['ctx']} " + " ".join(st["lines"])
            + ("\n\n" + mine if mine else "") + "\n\nOfficial data from Banxico, INEGI and the BIS.")


COMMENT_MAX = 1250  # LinkedIn comment limit (characters)
PEER_EN = {"BR": "Brazil", "CO": "Colombia", "CL": "Chile", "PE": "Peru", "US": "the United States", "MX": "Mexico"}


def post_en(s: dict, v: dict, t: dict, num: int) -> str:
    """Main post (English first). The audience is mostly senior economists at multilaterals and banks:
    pages stay light; method, assumptions and sources live here."""
    _LEADS["en"] = lead_of(t["en"])
    st = _story(s, v, "en", num)
    mine = _mine(t, "en")
    nm = calendario.issue_date(num + 1)
    top = (f"{st['hook']}\n\nMX Macro Monitor No. {num} · {st['ctx']}" if st.get("brand_ctx")
           else f"MX Macro Monitor No. {num} · {st['hook']}\n\n{st['ctx']}")
    cu = coming_up(s["run_date"], "en")
    return (top + "\n\n" + "\n".join("→ " + l for l in st["lines"])
            + ("\n\n" + mine if mine else "") + "\n\n" + "\n".join(_how(s, v, "en", num)) + "\n\n"
            + (cu + "\n" if cu else "") +
            f"A new issue every week. Follow for No. {num + 1} on {calendario.weekday(nm, 'en')}, {MON_L[nm.month - 1]} {nm.day}.\n"
            f"Contact: {EMAIL}\n\nVersión en español en el primer comentario.\n\n#Mexico #MonetaryPolicy #EmergingMarkets")


def comment_es(s: dict, v: dict, t: dict, num: int) -> str:
    """Spanish first comment: condensed (not a translation), all four facts, method stays in the post. ≤ COMMENT_MAX."""
    _LEADS["es"] = lead_of(t["es"])
    e, i, f, ic = s.get("expectations") or {}, s["inflation"], s["fx"], v["import_cost"]
    q, sc, pr, pv = i.get("q"), v["thermo_score"], v.get("peers"), v.get("thermo_prev")
    st = _story(s, v, "es", num)
    head = st["hook"]
    if lead_of_lang("es") == "expectations" and e:
        pm = MES_L[(pd.Timestamp(e["period"] + "-01") - pd.DateOffset(months=1)).month - 1]
        head = (f"Los analistas {'bajaron' if e['exp_12m'] < e['exp_12m_prev'] else 'subieron'} a {n(e['exp_12m'], 2)}% su inflación "
                f"esperada a 12 meses ({BASIS_WORD['es']} de la encuesta de Banxico; {n(e['exp_12m_prev'], 2)}% en {pm})")
        head += (f", mientras la inflación general subió a {n(q['yoy'], 2)}% en la {'primera' if q['half'] == 1 else 'segunda'} quincena de "
                 f"{MES_L[int(q['period'][5:7]) - 1]}." if q and q["yoy"] > i["yoy"] else ".")
    lines = []
    if q:
        l = (f"La subyacente (sin agropecuarios ni energéticos) {'bajó' if q['core'] < i['core'] else 'subió'} a {n(q['core'], 2)}%")
        if q.get("noncore") is not None:
            l += f" y la no subyacente llegó a {n(q['noncore'], 2)}%"
        if q.get("drivers_es"):
            l += ". La luz y el jitomate explican la mayor parte del alza de la quincena" if "jitomate" in q["drivers_es"] else ""
        lines.append(l + ".")
    l = f"Termómetro: {sc['tension']} de 6 señales en rojo"
    if pv and pv["tension"] != sc["tension"]:
        l += f" ({pv['tension']} en el Nº {num - 1})"
    lines.append(l + f", {sc['vigilancia']} en vigilancia y {sc['estable']} estable" + ("s." if sc["estable"] != 1 else "."))
    if pr:
        mx = next(r for r in pr["rows"] if r["c"] == "MX")
        mp = pr.get("mx_prev")
        l = f"Tasa real ex post de {n(mx['real'])} pp con la inflación de {MES_L[int(mx['cpi_month'][5:7]) - 1]}"
        if mp:
            l += f" ({n(mp['real'])} pp con {MES_L[int(mp['cpi_month'][5:7]) - 1]})"
        lines.append(l + f". México {'sigue' if mp else 'queda'} en el lugar {pr['mx_rank']} de {pr['n']} pares.")
    yh = year_high(f)
    lines.append(f"El FIX ({n(f['value'], 2)}) está {'en' if yh and yh['at_high'] else 'cerca de'} su máximo de 52 semanas: importar USD 100,000 cuesta {yh['diff']:,.0f} pesos más que en el mínimo del {dshort(yh['low_date'], 'es')}." if yh
                 else f"Importar USD 100,000 cuesta {abs(ic['diff']):,.0f} pesos {'más' if ic['diff'] >= 0 else 'menos'} {since_label(f, 'es', num)}.")
    mine = _mine(t, "es")
    tail = ("\n\n" + mine if mine else "") + "\n\nDatos oficiales de Banxico, INEGI y BIS; método en el post."
    while True:
        body = f"Versión en español · MX Macro Monitor Nº {num}\n\n{head}\n\n" + "\n".join("→ " + l for l in lines) + tail
        if len(body) <= COMMENT_MAX or len(lines) <= 1:
            return body
        lines.pop()


def alt_text_en(s: dict, v: dict, t: dict, num: int) -> str:
    cc = cover_copy(s, v, lead_of(t["en"]), "en")
    sc, ic = v["thermo_score"], v["import_cost"]
    inside = [f"{sc['tension']} of 6 thermometer signals in tension",
              "Mexico's real rate versus Brazil, Colombia, Chile, the United States and Peru" if v.get("peers") else None,
              "whether the move came from the peso or the dollar" if v.get("dollar") else None,
              (f"the dollar near its 1-year high: a USD 100,000 import costs MXN {year_high(s['fx'])['diff']:,.0f} more than at the "
               f"{dshort(year_high(s['fx'])['low_date'], 'en')} low" if year_high(s["fx"]) else
               f"a USD 100,000 import costs MXN {abs(ic['diff']):,.0f} {'more' if ic['diff'] >= 0 else 'less'} {since_label(s['fx'], 'en', num)}"),
              "the week ahead and contact"]
    return (f"{TOTAL}-page document, MX Macro Monitor No. {num}, by Isaac Tienda. Cover: {cc['lines'][0].lower()}; {cc['short']} "
            "Inside: " + "; ".join(x for x in inside if x) + ".")


def alt_text(s: dict, v: dict, t: dict, num: int) -> str:
    cc = cover_copy(s, v, lead_of(t["es"]), "es")
    sc, ic = v["thermo_score"], v["import_cost"]
    pages = [f"{sc['tension']} de 6 señales del termómetro en rojo",
             "tasa real de México frente a Brasil, Colombia, Chile, Estados Unidos y Perú" if v.get("peers") else None,
             "el real y el peso frente al dólar" if v.get("dollar") else None,
             (f"dólar cerca de su máximo del año: importar USD 100,000 cuesta {year_high(s['fx'])['diff']:,.0f} pesos más que en el mínimo del "
              f"{dshort(year_high(s['fx'])['low_date'], 'es')}" if year_high(s["fx"]) else
              f"importar USD 100,000 cuesta {abs(ic['diff']):,.0f} pesos {'más' if ic['diff'] >= 0 else 'menos'} {since_label(s['fx'], 'es', num)}"),
             "agenda, siguiente número y contacto"]
    pages = [x for x in pages if x]
    return (f"Documento de {TOTAL} páginas, MX Macro Monitor Nº {num}, por Isaac Tienda. Portada: {cc['lines'][0].lower()}; {cc['short']} "
            + " ".join(f"Página {k}: {x}." for k, x in enumerate(pages, 2)))
