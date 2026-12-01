"""
P01 · Download every input from official sources into ../data/.

Sources (no API token needed; tokens are optional, see README):
  * INEGI  · Producto Interno Bruto Trimestral, series desestacionalizadas, millones de pesos de 2018
             (tabulado pibt_cte_valor.xlsx, Sistema de Cuentas Nacionales de México).
  * Banxico · Sistema de Información Económica (SIE), public CSV export:
             SP30578 INPC headline inflation y/y · SP74662 core inflation y/y ·
             SR14195 / SR14194 12-month inflation expectations, median / mean (Encuesta sobre las
             Expectativas de los Especialistas en Economía del Sector Privado) · SF61745 target rate.
  * BIS    · Central bank policy rates (WS_CBPOL, daily) and consumer prices y/y (WS_LONG_CPI, unit 771)
             for Mexico, Brazil, Chile, Colombia and Peru. For Mexico the BIS series is the bank funding
             rate until 20-Jan-2008 and Banxico's target rate from 21-Jan-2008 (source: Banco de México).

If BANXICO_TOKEN / INEGI_TOKEN are set in the environment (.env), the SIE REST API and INEGI's BIE API
(indicator 736181) are used instead of the public files. Tokens are read from the environment only and are
never printed or written to disk.

Usage:  python src/fetch_data.py
"""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"
UA = {"User-Agent": "mx-macro-monitor P01 (isaac.tienda01@gmail.com)"}

INEGI_PIB = "https://www.inegi.org.mx/contenidos/programas/pib/2018/tabulados/des/pibt_cte_valor.xlsx"
SIE_EXPORT = "https://www.banxico.org.mx/SieInternet/consultarDirectorioInternetAction.do?accion=consultarSeries"
SIE_API = "https://www.banxico.org.mx/SieAPIRest/service/v1/series"
BIS = "https://stats.bis.org/api/v1/data"

SIE_SERIES = {
    "SP30578": "inflation_yoy",
    "SP74662": "core_yoy",
    "SR14195": "exp12m_median",
    "SR14194": "exp12m_mean",
    "SF61745": "target_rate",
}
PEERS = ["MX", "BR", "CL", "CO", "PE"]


# --- INEGI ------------------------------------------------------------------------------------
INEGI_API = "https://www.inegi.org.mx/app/api/indicadores/desarrolladores/jsonxml/INDICATOR"
INEGI_GDP_ID = "736181"  # BIE: PIB trimestral, series desestacionalizadas, millones de pesos de 2018


def fetch_gdp_api(session: requests.Session, token: str) -> pd.DataFrame:
    """Same series through INEGI's BIE API (token from the environment; never logged)."""
    try:
        r = session.get(f"{INEGI_API}/{INEGI_GDP_ID}/es/00/false/BIE-BISE/2.0/{token}?type=json", timeout=90)
        r.raise_for_status()
        obs = r.json()["Series"][0]["OBSERVATIONS"]
    except requests.RequestException as exc:
        raise RuntimeError(str(exc).replace(token, "***")) from None
    rows = []
    for o in obs:
        y, q = str(o["TIME_PERIOD"]).split("/")
        v = pd.to_numeric(o["OBS_VALUE"], errors="coerce")
        if pd.notna(v):
            rows.append((f"{y}Q{int(q)}", float(v)))
    out = pd.DataFrame(rows, columns=["quarter", "gdp_sa_mxn_mn_2018"])
    return out[out["quarter"] >= "1993Q1"].sort_values("quarter").reset_index(drop=True)


def fetch_gdp(session: requests.Session) -> pd.DataFrame:
    token = os.getenv("INEGI_TOKEN")
    if token:
        return fetch_gdp_api(session, token)
    r = session.get(INEGI_PIB, timeout=90)
    r.raise_for_status()
    x = pd.read_excel(io.BytesIO(r.content), header=None)
    years = x.iloc[4, 2:].ffill()
    quarters = x.iloc[5, 2:]
    row = x.index[x.iloc[:, 0].astype(str).str.startswith("Producto interno bruto")][0]
    vals = pd.to_numeric(x.iloc[row, 2:], errors="coerce")
    qmap = {"I": 1, "II": 2, "III": 3, "IV": 4}
    idx = [pd.Period(f"{int(y)}Q{qmap[str(q).strip()]}", "Q") for y, q in zip(years, quarters)]
    out = pd.DataFrame({"quarter": [str(p) for p in idx], "gdp_sa_mxn_mn_2018": vals.values}).dropna()
    return out


# --- Banxico ----------------------------------------------------------------------------------
def _parse_sie_csv(text: str) -> pd.DataFrame:
    """The SIE export stacks one block per periodicity; each block starts with a 'Fecha' header row."""
    frames, header, rows = [], None, []
    for line in text.splitlines():
        cells = [c.strip().strip('"') for c in line.split(",")]
        if cells and cells[0] == "Fecha":
            if header and rows:
                frames.append(pd.DataFrame(rows, columns=header))
            header, rows = cells, []
        elif header and cells and len(cells) == len(header) and "/" in cells[0]:
            rows.append(cells)
    if header and rows:
        frames.append(pd.DataFrame(rows, columns=header))
    long = []
    for f in frames:
        f["Fecha"] = pd.to_datetime(f["Fecha"], format="%d/%m/%Y")
        m = f.melt(id_vars="Fecha", var_name="series", value_name="value")
        m["value"] = pd.to_numeric(m["value"].str.replace(",", ""), errors="coerce")
        long.append(m.dropna())
    return pd.concat(long, ignore_index=True)


def fetch_banxico(session: requests.Session) -> pd.DataFrame:
    token = os.getenv("BANXICO_TOKEN")
    ids = list(SIE_SERIES)
    if token:
        url = f"{SIE_API}/{','.join(ids)}/datos/1998-01-01/{pd.Timestamp.today():%Y-%m-%d}"
        r = session.get(url, headers={"Bmx-Token": token, "Accept": "application/json"}, timeout=90)
        r.raise_for_status()
        rows = []
        for s in r.json()["bmx"]["series"]:
            for d in s.get("datos", []) or []:
                v = pd.to_numeric(str(d["dato"]).replace(",", ""), errors="coerce")
                if pd.notna(v):
                    rows.append((pd.to_datetime(d["fecha"], format="%d/%m/%Y"), s["idSerie"], v))
        df = pd.DataFrame(rows, columns=["Fecha", "series", "value"])
    else:
        form = [("series", s) for s in ids] + [
            ("anoInicial", "1998"), ("anoFinal", str(pd.Timestamp.today().year)), ("tipoInformacion", ""),
            ("idCuadro", "CP154"), ("sector", "8"), ("locale", "es"), ("version", "3"),
            ("formatoCSV.x", "10"), ("formatoCSV.y", "10"), ("formatoHorizontal", "false"), ("metadatosWeb", "true")]
        r = session.post(SIE_EXPORT, data=form, timeout=120)
        r.raise_for_status()
        df = _parse_sie_csv(r.content.decode("latin-1"))
    df["series"] = df["series"].map(lambda s: f"{s} {SIE_SERIES.get(s, '')}".strip())
    return df.rename(columns={"Fecha": "date"}).sort_values(["series", "date"])


# --- BIS --------------------------------------------------------------------------------------
def _bis(session: requests.Session, flow: str, key: str, start: str) -> pd.DataFrame:
    r = session.get(f"{BIS}/{flow}/{key}/all", params={"startPeriod": start, "format": "csv"}, timeout=120)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), usecols=["REF_AREA", "TIME_PERIOD", "OBS_VALUE"])
    df["OBS_VALUE"] = pd.to_numeric(df["OBS_VALUE"], errors="coerce")
    return df.dropna()


def main() -> int:
    DATA.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers.update(UA)
    jobs = {
        "inegi_gdp_sa_quarterly.csv": lambda: fetch_gdp(s),
        "banxico_sie.csv": lambda: fetch_banxico(s),
        "bis_policy_rates_daily.csv": lambda: _bis(s, "WS_CBPOL", "D." + "+".join(PEERS), "1998-01-01"),
        "bis_cpi_yoy_monthly.csv": lambda: _bis(s, "WS_LONG_CPI", "M." + "+".join(PEERS) + ".771", "1998-01"),
    }
    failed = []
    for name, job in jobs.items():
        try:
            df = job()
            df.to_csv(DATA / name, index=False, float_format="%.10g")
            print(f"{name}: {len(df):,} rows")
        except Exception as exc:  # noqa: BLE001  keep going; the model reports what is missing
            failed.append(name)
            print(f"{name}: FAILED ({type(exc).__name__})", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
