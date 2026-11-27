"""
P01 · LinkedIn carousel (4:5, 1080 x 1350), English, MX Macro Monitor design system v6, project series.

Reuses the repository's page engine (src/magazine.py: HarfBuzz typesetting, justified paragraphs) and brand
tokens (src/brand.py). Reads ../output/results.json and ../output/tables/*.csv written by model.py.

Usage:  python src/carousel.py      (writes ../output/carousel_en.pdf and ../output/slides/NN.png)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyArrowPatch

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))

from brand import (AXIS, BLUE, BLUE_LT, BODY, DISPLAY, INK, MUTED, PAPER, RULE, SANS, SERIF, SERIF_D,  # noqa: E402
                   WHITE, draw_logo, draw_mark, pt)
from magazine import CTX, CW, H, M, ON_INK, PAPER_2, W, Page, data_px, track  # noqa: E402

OUT = HERE / "output"
EMAIL = "isaac.tienda01@gmail.com"
AUTHOR = "Isaac Tienda"
ROLE = "Senior Economist"
PROJECT = "01"
PUB = "Dec 3, 2026"
TOTAL = 8
Y_KICK, Y_HEAD, HL = 168, 226, 124
Y_SRC = H - 150

plt.rcParams.update({"mathtext.fontset": "custom", "mathtext.rm": "Newsreader Text",
                     "mathtext.it": "Newsreader Text:italic", "mathtext.bf": "Newsreader Text:bold"})


def num(x: float, d: int = 2, sign: bool = False) -> str:
    s = f"{x:+,.{d}f}" if sign else f"{x:,.{d}f}"
    return s.replace("-", "−")


def bp(x: float) -> str:
    return f"{int(round(x)):+d}".replace("-", "−")


# --- chrome -----------------------------------------------------------------------------------
def header(pg: Page):
    draw_mark(pg.ax, M, 44, 46)
    pg.text(M + 62, 47, "MX MACRO MONITOR", 19, INK, "Archivo Exp", "extra bold")
    pg.text(M + 62, 71, "MX Macro Series · portfolio projects", 17, MUTED, SERIF_D, "medium", "italic")
    pg.text(W - M, 47, f"PROJECT {PROJECT}", 19, INK, SANS, "extra bold", ha="right")
    pg.text(W - M, 72, PUB, 17, MUTED, SANS, ha="right")
    pg.hline(110, color=INK, lw=3.2)


def footer(pg: Page, page: int, dark: bool = False, hook: str | None = None, sign: bool = True):
    fg, sub = (PAPER, ON_INK) if dark else (INK, MUTED)
    y = H - 66
    pg.hline(y - 18, color=ON_INK if dark else RULE, lw=0.8)
    if sign:
        pg.text(M, y, AUTHOR, 19, fg, SANS, "semibold")
        pg.text(M + pg.width(AUTHOR, 19, SANS, "semibold") + 12, y, f"·  {EMAIL}", 19, sub, SANS)
    else:
        pg.text(M, y, "MX Macro Series · Project 01 of 12", 19, sub, SANS)
    sw, sg = 20, 6
    x0 = W - M - TOTAL * sw - (TOTAL - 1) * sg
    for k in range(TOTAL):
        on = k < page
        pg.rect(x0 + k * (sw + sg), y + 6, sw, 8, (BLUE_LT if dark else BLUE) if on else (MUTED if dark else RULE))
    if page < TOTAL:
        pg.text(x0 - 18, y, hook or "Swipe  →", 22 if hook else 19, BLUE if hook else fg, SANS,
                "extra bold" if hook else "semibold", ha="right")


def kicker(pg: Page, y: float, s: str, color=BLUE):
    pg.text(M, y, track(s.upper()), 22, color, SANS, "extra bold")


def inner(pg: Page, kick: str, title: str, dek: str | None) -> float:
    header(pg)
    kicker(pg, Y_KICK, kick)
    size = min(HL, HL * CW / pg.width(title, HL, DISPLAY, "extra bold"))
    pg.text(M, Y_HEAD, title, size, INK, DISPLAY, "extra bold")
    y = Y_HEAD + size + 26
    if dek:
        sz = pg.even_size(dek, [34, 35, 36, 37, 38], CW, SERIF_D, "medium", "italic")
        y = pg.justify(M, y, dek, sz, CW, 1.25, INK, SERIF_D, "medium", "italic") + 10
    return y + 30


def src_line(pg: Page, txt: str, dark: bool = False):
    pg.justify(M, Y_SRC, txt, 19, CW, 1.35, ON_INK if dark else MUTED, SANS)


def chart_title(pg: Page, x, y, title, sub):
    pg.text(x, y, title, 22, INK, SANS, "semibold")
    pg.text(x, y + 32, sub, 19, MUTED, SANS)
    return y + 74


def note(pg: Page, ax, xy, offset, label, color=INK, rad=0.3, size=25, ha="left", below=False):
    """Hand-style annotation (Newsreader italic + curved arrow); xy in data units, offset in px."""
    px, py = data_px(pg, ax, xy)
    tx, ty = px + offset[0], py + offset[1]
    pg.text(tx, ty, label, size, color, SERIF_D, "medium", "italic", ha=ha, va="top", linespacing=1.0)
    first = label.split("\n")[0]
    lw_ = pg.width(first, size, SERIF_D, "medium", "italic")
    nlines = label.count("\n") + 1
    sx = (tx - 8) if ha == "left" else (tx + 8)
    if ha == "left" and offset[0] < 0:
        sx = tx + lw_ + 8
    if ha == "right" and offset[0] > 0:
        sx = tx - lw_ - 8
    sy = ty + size * 0.55 if not below else ty + size * 0.35
    if offset[1] > 0 and not below:
        sy = ty + size * 0.4
    end = (px, py + (8 if below or offset[1] > 0 else -8))
    pg.ax.add_patch(FancyArrowPatch((sx, sy), end, connectionstyle=f"arc3,rad={rad}",
                                    arrowstyle="-|>,head_length=9,head_width=4.5", color=color, lw=1.6, zorder=20,
                                    shrinkA=0, shrinkB=0))
    return nlines


def qdates(idx) -> pd.DatetimeIndex:
    return pd.PeriodIndex(idx, freq="Q").to_timestamp(how="end").normalize() - pd.Timedelta(days=45)


def style_axis(ax, ylim, yticks, fmt="{:.0f}"):
    ax.set_ylim(*ylim)
    ax.set_yticks(yticks)
    ax.set_yticklabels([fmt.format(t).replace("-", "−") for t in yticks])
    ax.tick_params(axis="x", labelsize=pt(21), colors=AXIS)
    ax.tick_params(axis="y", labelsize=pt(21), colors=AXIS)


# --- pages ------------------------------------------------------------------------------------
def page_cover(R, rule) -> Page:
    pg = Page()
    b = R["baseline"]
    pg.rect(0, 0, W, 250, INK)
    draw_mark(pg.ax, M, 52, 104)
    pg.text(M + 134, 66, track(f"PROJECT {PROJECT} · MX MACRO SERIES"), 24, BLUE_LT, SANS, "extra bold")
    pg.text(M + 134, 108, "Output gap and Taylor rule for Mexico", 30, PAPER, SERIF_D, "medium", "italic")
    pg.text(W - M, 52, PROJECT, 104, PAPER, DISPLAY, "extra bold", ha="right")
    pg.text(M, 204, track(f"{PUB.upper()}  ·  BY {AUTHOR.upper()}, {ROLE.upper()}"), 16, PAPER, SANS, "semibold")
    kicker(pg, 292, "Monetary policy")
    title = "INSIDE THE BAND"
    size = min(176, 100 * CW / pg.width(title, 100, DISPLAY, "extra bold"))
    pg.text(M, 334, title, size, INK, DISPLAY, "extra bold")
    y = 334 + size + 28
    dek = f"In Q3 2026, Banxico’s rate sat {bp(b['latest_dist_fitted_bp'])} bp from what its own Taylor rule implies."
    sz = pg.even_size(dek, [36, 37, 38, 39, 40], CW, SERIF_D, "medium", "italic")
    y = pg.justify(M, y, dek, sz, CW, 1.22, INK, SERIF_D, "medium", "italic") + 26
    pg.hline(y, color=RULE)
    y += 30
    y = chart_title(pg, M, y, "Policy rate, observed vs. rule-implied, %",
                    "Quarterly averages. Band: implied ±50 bp")
    r = rule.loc["2015Q1":]
    dts = qdates(r.index)
    ax = pg.axes(M + 46, y + 6, CW - 200, Y_SRC - 64 - y)
    ax.fill_between(dts, r["fitted"] - 0.5, r["fitted"] + 0.5, color=PAPER_2, lw=0, zorder=1)
    ax.plot(dts, r["fitted"], color=INK, lw=1.8, ls=(0, (4, 3)), zorder=3)
    ax.plot(dts, r["observed"], color=BLUE, lw=3.6, zorder=4)
    ax.plot(dts[-1:], r["observed"].iloc[-1:], "o", ms=11, color=BLUE, mec=PAPER, mew=2, zorder=5)
    style_axis(ax, (0, 12.5), [0, 3, 6, 9, 12])
    ax.set_xlim(dts[0], dts[-1] + pd.Timedelta(days=60))
    ax.xaxis.set_major_locator(plt.matplotlib.dates.YearLocator(2))
    ax.xaxis.set_major_formatter(plt.matplotlib.dates.DateFormatter("%Y"))
    ax.axhline(0, color=AXIS, lw=1)
    px, py = data_px(pg, ax, (dts[-1], r["observed"].iloc[-1]))
    pg.text(px + 22, py - 46, "Observed", 22, BLUE, SANS, "semibold")
    pg.text(px + 22, py - 18, f"{num(r['observed'].iloc[-1])}%", 40, BLUE, DISPLAY, "extra bold")
    px2, py2 = data_px(pg, ax, (dts[-1], r["fitted"].iloc[-1]))
    pg.text(px2 + 22, py2 + 34, "Implied", 22, INK, SANS, "semibold")
    pg.text(px2 + 22, py2 + 62, f"{num(r['fitted'].iloc[-1])}%", 40, INK, DISPLAY, "extra bold")
    i23 = list(r.index).index("2023Q2")
    note(pg, ax, (dts[i23], r["observed"].iloc[i23] + 0.15), (-110, -14), f"Peak: {num(r['observed'].max())}%",
         rad=-0.25, ha="right")
    src_line(pg, "Source: Own elaboration with Banxico data (SIE: target rate SF61745; INPC y/y SP30578) "
                 "and INEGI data (quarterly GDP, seasonally adjusted).")
    footer(pg, 1, hook="See the rule  →")
    return pg


def page_question(R) -> Page:
    pg = Page()
    inner(pg, "The question", "RULE VS. RATE", None)
    q = "Is Banxico’s policy rate where its own reaction function says it should be?"
    y = 500
    sz = pg.even_size(q, list(range(56, 73)), CW, SERIF_D, "medium", "italic")
    y = pg.justify(M, y, q, sz, CW, 1.18, INK, SERIF_D, "medium", "italic") + 90
    pg.hline(y, color=INK, lw=1.4)
    b = R["baseline"]
    cells = [(str(b["n_obs"]), "quarters"), ("2", "output-gap filters"), ("8", "specifications")]
    cw = CW / 3
    for k, (big, small) in enumerate(cells):
        x = M + k * cw
        pg.text(x + (24 if k else 0), y + 44, big, 104, INK, DISPLAY, "extra bold")
        pg.text(x + (24 if k else 0), y + 160, small, 28, MUTED, SANS, "semibold")
        if k:
            pg.vline(x - 24, y + 36, y + 210, RULE, 1)
    pg.hline(y + 240, color=RULE)
    src_line(pg, "Sample: Q1 2005–Q3 2026, quarterly averages. Specifications: two output-gap filters × three "
                 "inflation measures, plus two runs with pandemic dummies.")
    footer(pg, 2)
    return pg


def page_method(R) -> Page:
    pg = Page()
    y = inner(pg, "The method", "TWO GAPS, ONE RULE", None)
    y = 440
    eq = r"$i_t = c + \rho\, i_{t-1} + b_\pi(\pi_t - 3) + b_y\, \hat{y}_t$"
    pg.ax.text(M, y + 40, eq, fontsize=pt(50), color=INK, ha="left", va="center")
    y += 130
    pg.hline(y, color=INK, lw=1.4)
    steps = [("1", "Output gap, two ways", "Hodrick-Prescott and Hamilton filters"),
             ("2", "Fit Banxico’s rule", "The rate responds to its lag, inflation and the gap"),
             ("3", "Compare", "Observed vs. implied rate: inside ±50 bp?")]
    rh = 170
    for k, (n_, a, bb) in enumerate(steps):
        yy = y + k * rh
        pg.text(M, yy + 38, n_, 96, BLUE, DISPLAY, "extra bold")
        pg.text(M + 110, yy + 46, a, 40, INK, SANS, "extra bold")
        pg.text(M + 110, yy + 100, bb, 32, BODY, SERIF)
        pg.hline(yy + rh, color=RULE)
    src_line(pg, "ŷ: output gap, % of potential GDP. π: annual headline inflation; 3% is Banxico’s target. "
                 "Filter settings, estimator and data sources in the post.")
    footer(pg, 3)
    return pg


def page_gap(R, gap) -> Page:
    pg = Page()
    g = R["gap_latest"]
    dek = "In Q3 2026 both filters put output above potential, by different margins."
    y = inner(pg, "Finding 1 · Output gap", "ABOVE POTENTIAL", dek)
    c20 = R["gap_2020q2"]
    y = chart_title(pg, M, y, "Output gap, % of potential GDP", "Quarterly, 2005–2026")
    s = gap.loc["2005Q1":]
    dts = qdates(s.index)
    ax = pg.axes(M + 46, y + 6, CW - 196, Y_SRC - 64 - y)
    lo, hi = -8, 12
    ax.plot(dts, s["hamilton_gap"].clip(lower=lo), color=CTX, lw=2.2, zorder=3)
    ax.plot(dts, s["hp_gap"].clip(lower=lo), color=BLUE, lw=3.6, zorder=4)
    ax.axhline(0, color=AXIS, lw=1)
    style_axis(ax, (lo, hi), [-8, -4, 0, 4, 8, 12])
    ax.set_xlim(dts[0], dts[-1] + pd.Timedelta(days=60))
    yrs = [2006, 2010, 2014, 2018, 2022, 2026]
    ax.set_xticks([pd.Timestamp(f"{t}-07-01") for t in yrs])
    ax.set_xticklabels([str(t) for t in yrs])
    ax.plot(dts[-1:], s["hp_gap"].iloc[-1:], "o", ms=11, color=BLUE, mec=PAPER, mew=2, zorder=6)
    ax.plot(dts[-1:], s["hamilton_gap"].iloc[-1:], "o", ms=9, color=CTX, mec=PAPER, mew=2, zorder=5)
    for col, c, lab, dy in (("hp_gap", BLUE, "HP", 6), ("hamilton_gap", CTX, "Hamilton", -54)):
        px, py = data_px(pg, ax, (dts[-1], s[col].iloc[-1]))
        pg.text(px + 18, py + dy, lab, 22, INK if col == "hamilton_gap" else BLUE, SANS, "semibold")
        pg.text(px + 18, py + dy + 28, f"{num(s[col].iloc[-1], 1, True)}%", 36,
                INK if col == "hamilton_gap" else BLUE, DISPLAY, "extra bold")
    i22 = list(s.index).index("2022Q2")
    note(pg, ax, (dts[i22], s["hamilton_gap"].iloc[i22]), (-120, -30),
         "Hamilton echoes\nthe 2020 trough", rad=-0.25, ha="right")
    src_line(pg, f"Source: Own elaboration with INEGI data (quarterly GDP, s.a., 2018 prices). Axis cut at −8: in "
                 f"Q2 2020 the gap was {num(c20['hp'], 1)} (HP) and {num(c20['hamilton'], 1)} (Hamilton).")
    footer(pg, 4)
    return pg


def page_rule(R, rule) -> Page:
    pg = Page()
    d = (rule["observed"] - rule["fitted"]) * 100
    d25 = d.loc["2025Q1":"2025Q4"]
    qmin = d25.idxmin()
    b = R["baseline"]
    dek = "Banxico cut faster than its rule implied in 2025. By Q3 2026 it was back inside the band."
    y = inner(pg, "Finding 2 · The rule", "BACK INSIDE", dek)
    y = chart_title(pg, M, y, "Observed minus rule-implied rate, basis points",
                    "Quarterly, 2015–2026. Band: ±50 bp")
    s = d.loc["2015Q1":]
    x = np.arange(len(s))
    ax = pg.axes(M + 60, y + 6, CW - 170, Y_SRC - 64 - y)
    ax.axhspan(-50, 50, color=PAPER_2, lw=0, zorder=1)
    cols = [CTX] * (len(s) - 1) + [BLUE]
    ax.bar(x, s.values, width=0.72, color=cols, zorder=3)
    ax.axhline(0, color=AXIS, lw=1, zorder=4)
    style_axis(ax, (-120, 120), [-100, -50, 0, 50, 100])
    ax.set_xlim(-1, len(s) + 0.5)
    years = [k for k, q in enumerate(s.index) if q.endswith("Q1") and int(q[:4]) % 2 == 1]
    ax.set_xticks(years)
    ax.set_xticklabels([s.index[k][:4] for k in years])
    k25 = list(s.index).index(qmin)
    note(pg, ax, (k25, s.loc[qmin]), (-170, 40), f"Q{qmin[-1]} {qmin[:4]}: {bp(s.loc[qmin])} bp", rad=0.25,
         ha="right", below=True)
    px, py = data_px(pg, ax, (len(s) - 1, s.iloc[-1]))
    pg.text(px - 6, py - 64, f"{bp(s.iloc[-1])}", 44, BLUE, DISPLAY, "extra bold", ha="right")
    src_line(pg, f"Source: Own elaboration with Banxico data (SIE: SF61745, SP30578) and INEGI data (quarterly "
                 f"GDP, s.a.). Inside the band in {round(b['share_fitted_within_band'] * 100)}% of quarters since 2005.")
    footer(pg, 5)
    return pg


def page_peers(R) -> Page:
    pg = Page()
    names = {"MX": "Mexico", "BR": "Brazil", "CO": "Colombia", "CL": "Chile", "PE": "Peru"}
    rows = R["peers"]
    mx = next(r for r in rows if r["area"] == "MX")
    rank = [r["area"] for r in rows].index("MX") + 1
    ordw = ["", "FIRST", "SECOND", "THIRD", "FOURTH", "FIFTH"][rank]
    above = [names[r["area"]] for r in rows[: rank - 1]]
    dek = (f"Mexico’s ex post real rate, {num(mx['real_ex_post'])}%, trails {' and '.join(above)}; "
           f"Chile and Peru are near or below zero.")
    y = inner(pg, "Finding 3 · Peers", f"{ordw} OF FIVE", dek)
    y = chart_title(pg, M, y, "Real policy rate, ex post, pp", "Policy rate minus annual CPI inflation")
    y += 20
    avail = Y_SRC - 70 - y
    bh = min(80, avail / len(rows) * 0.62)
    gap_ = (avail - bh * len(rows)) / (len(rows) - 1)
    bx0 = M + 220
    vmax = max(r["real_ex_post"] for r in rows)
    vmin = min(0, min(r["real_ex_post"] for r in rows))
    scale = (CW - 220 - 130) / (vmax - vmin)
    zero = bx0 + (-vmin) * scale
    for k, r in enumerate(rows):
        yy = y + k * (bh + gap_)
        is_mx = r["area"] == "MX"
        pg.text(M, yy + bh / 2, names[r["area"]], 32, INK, SANS, "extra bold" if is_mx else "regular", va="center")
        x0, x1 = sorted([zero, zero + r["real_ex_post"] * scale])
        pg.rect(x0, yy, max(x1 - x0, 3), bh, BLUE if is_mx else CTX, z=3)
        lab = num(r["real_ex_post"])
        if r["real_ex_post"] >= 0:
            pg.text(x1 + 14, yy + bh / 2, lab, 42, BLUE if is_mx else INK, DISPLAY, "extra bold", va="center")
        else:
            pg.text(x0 - 14, yy + bh / 2, lab, 42, INK, DISPLAY, "extra bold", va="center", ha="right")
    pg.vline(zero, y - 8, y + len(rows) * (bh + gap_) - gap_ + 8, INK, 1.4)
    src_line(pg, "Source: Own elaboration with BIS data (WS_CBPOL policy rates, Nov 2026; WS_LONG_CPI consumer "
                 "prices y/y, Oct 2026).")
    footer(pg, 6)
    return pg


def page_takeaway(R) -> Page:
    pg = Page()
    b = R["baseline"]
    rob = R["robustness"]
    ds = [v["latest_dist_fitted_bp"] for v in rob.values()]
    header(pg)
    kicker(pg, Y_KICK, "Policy takeaway")
    big = f"{bp(b['latest_dist_fitted_bp'])} bp"
    size = min(250, 100 * CW / pg.width(big, 100, DISPLAY, "extra bold"))
    pg.text(M, Y_HEAD, big, size, BLUE, DISPLAY, "extra bold")
    y = Y_HEAD + size + 40
    txt = f"Eight specifications range from {bp(min(ds))} to {bp(max(ds))} bp. All of them fall inside the band."
    sz = pg.even_size(txt, [36, 37, 38, 39, 40], CW, SERIF_D, "medium", "italic")
    y = pg.justify(M, y, txt, sz, CW, 1.25, INK, SERIF_D, "medium", "italic") + 50
    # strip: one dot per specification on a −60…+60 bp axis, ±50 bp band shaded
    y0 = y + 260
    x0, x1 = M + 20, W - M - 20
    sc = (x1 - x0) / 120
    X = lambda v: x0 + (v + 60) * sc  # noqa: E731
    pg.rect(X(-50), y0 - 90, X(50) - X(-50), 180, PAPER_2)
    pg.hline(y0, x0, x1, AXIS, 1.2)
    for t in (-50, 0, 50):
        pg.vline(X(t), y0 - 90, y0 + 90, AXIS if t else INK, 1.0 if t else 1.4)
        pg.text(X(t), y0 + 112, f"{bp(t) if t else '0'} bp", 24, AXIS, SANS, ha="center")
    for k, (name, v) in enumerate(rob.items()):
        d = v["latest_dist_fitted_bp"]
        base = name == "hp_headline"
        lift = -28 if (not base and any(abs(d - o) < 7 for o in ds[:k])) else 0
        pg.ax.plot([X(d)], [y0 + lift], "o", ms=24 if base else 14, color=BLUE if base else CTX, mec=PAPER, mew=2,
                   zorder=6 if base else 5)
    pg.text(X(b["latest_dist_fitted_bp"]), y0 - 140, f"Baseline {bp(b['latest_dist_fitted_bp'])}", 24, BLUE, SANS,
            "extra bold", ha="center")
    pg.text(X(min(ds)), y0 - 140, f"{bp(min(ds))}", 24, MUTED, SANS, "semibold", ha="center")
    pg.text(X(max(ds)) + 30, y0 + 40, f"{bp(max(ds))}", 24, MUTED, SANS, "semibold")

    src_line(pg, f"Q3 2026: observed {num(b['latest_observed'])}%, rule-implied {num(b['latest_fitted'])}%. One dot "
                 f"per specification. A distance, not a forecast. Source: own elaboration with Banxico and INEGI data.")
    footer(pg, 7)
    return pg


def page_back(R) -> Page:
    pg = Page(INK)
    draw_logo(pg.ax, M, 76, 96, PAPER, BLUE, WHITE, None, ON_INK, accent=BLUE_LT)
    y = 250
    pg.hline(y, color=BLUE_LT, lw=3.2)
    pg.text(M, y + 40, track("NEXT PROJECT"), 22, BLUE_LT, SANS, "extra bold")
    lines = ["MINIMUM WAGE 2027", "AND CASH FLOW"]
    size = min(120, pg.fit(lines, CW))
    yy = y + 96
    for k, l in enumerate(lines):
        pg.text(M, yy + k * size, l, size, PAPER, DISPLAY, "extra bold")
    yy += len(lines) * size + 30
    pg.text(M, yy, track("THURSDAY, DECEMBER 10, 2026"), 24, PAPER, SANS, "extra bold")
    yy += 80
    pg.text(M, yy, "Follow me so you don’t miss it.", 42, PAPER, SERIF_D, "medium", "italic")
    ay = H - 470
    pg.hline(ay, color=ON_INK, lw=0.8)
    pg.text(M, ay + 46, AUTHOR, 56, PAPER, DISPLAY, "extra bold")
    pg.text(M, ay + 122, ROLE, 30, ON_INK, SERIF_D, "medium", "italic")
    pg.text(M, ay + 172, EMAIL, 30, BLUE_LT, SANS, "semibold")
    footer(pg, TOTAL, dark=True, sign=False)
    return pg


def main():
    R = json.loads((OUT / "results.json").read_text())
    rule = pd.read_csv(OUT / "tables" / "taylor_rule_baseline.csv", index_col=0)
    gap = pd.read_csv(OUT / "tables" / "output_gap.csv", index_col=0)
    pages = [page_cover(R, rule), page_question(R), page_method(R), page_gap(R, gap), page_rule(R, rule),
             page_peers(R), page_takeaway(R), page_back(R)]
    sd = OUT / "slides"
    sd.mkdir(parents=True, exist_ok=True)
    for old in sd.glob("*.png"):
        old.unlink()
    meta = {"Title": "Output gap and Taylor rule for Mexico · Project 01 · MX Macro Series",
            "Author": f"{AUTHOR} <{EMAIL}>", "Subject": "Inside the band"}
    with PdfPages(OUT / "carousel_en.pdf", metadata=meta) as pdf:
        for k, pg in enumerate(pages, 1):
            pg.ax.set_zorder(10)  # page layer (labels, notes) above chart axes and their shaded bands
            pdf.savefig(pg.fig, facecolor=pg.bg)
            pg.fig.savefig(sd / f"{k:02d}.png", dpi=100, facecolor=pg.bg)
            plt.close(pg.fig)
    print(f"{len(pages)} pages -> {OUT / 'carousel_en.pdf'}")


if __name__ == "__main__":
    main()
