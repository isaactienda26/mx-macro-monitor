"""Regression tests for the issues found in the Nov-2026 audit."""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import agenda  # noqa: E402
import analytics  # noqa: E402
import narrative  # noqa: E402
from config import SERIES  # noqa: E402


def test_igae_is_seasonally_adjusted_series():
    # 737121 = cifras originales; 737219 = desestacionalizada (INEGI feed list)
    assert SERIES["igae_sa"][1] == "737219"


def test_zscore_excludes_latest_point():
    rng = np.random.default_rng(0)
    s = pd.Series(np.r_[rng.normal(0, 1, 60), 6.0])
    z = analytics.zscore_prior(s, 60)
    in_sample = (6.0 - s.mean()) / s.std(ddof=1)
    assert z > in_sample  # including the shock in its own window shrinks z
    assert analytics.signal(z) == "atypical"


def test_signal_thresholds():
    assert analytics.signal(0.5) == "normal"
    assert analytics.signal(-1.6) == "unusual"
    assert analytics.signal(2.4) == "atypical"
    assert analytics.signal(None) == "na"


def test_fx_direction_wording():
    assert narrative.direction(1.2, "es", "se deprecia", "se aprecia", "estable", tol=0.25) == "se deprecia"
    assert narrative.direction(-1.2, "es", "se deprecia", "se aprecia", "estable", tol=0.25) == "se aprecia"
    assert narrative.direction(0.1, "es", "se deprecia", "se aprecia", "estable", tol=0.25) == "estable"


def test_agenda_is_valid():
    events, cov = agenda.load_events()
    assert events and cov >= events[-1]["date"]
    assert all(e["date"].weekday() < 5 for e in events)
    assert all(e["key"] for e in events)


def test_month_labels():
    assert narrative.month("2026-10", "es") == "oct-2026"
    assert narrative.month("2026-09", "en", long=True) == "September 2026"


def test_snapshot_from_cache_if_available():
    import sources
    data, _ = sources.fetch_all(offline=True)
    if "inflation_yoy" not in data:
        return
    snap = analytics.build_snapshot(data, date.today())
    assert snap["inflation"]["yoy"] is not None
    assert snap["fx"]["signal"] in {"normal", "unusual", "atypical", "na"}


def test_value_add_from_cache():
    import valueadd
    from analytics import build_snapshot
    from sources import fetch_all, fetch_peers
    d, _ = fetch_all(offline=True)
    s = build_snapshot(d, date(2026, 11, 24))
    b, _ = fetch_peers(offline=True)
    v = valueadd.build(s, d, b)
    rk = v["fx_rank"]
    assert rk["rank"] == rk["n_larger"] + 1 and rk["n_weeks"] == len(rk["weeks"]["values"])
    assert v["import_cost"]["diff"] == round(100_000 * (s["fx"]["value"] - s["fx"]["value_1w_ago"]))
    assert len(v["thermometer"]) == 6 and all(r["state"] in valueadd.STATES + ("na",) for r in v["thermometer"])
    sc = v["thermo_score"]
    assert sc["estable"] + sc["vigilancia"] + sc["tension"] == 6 and 0 <= sc["index"] <= 100
    if v["peers"]:
        reals = [r["real"] for r in v["peers"]["rows"]]
        assert reals == sorted(reals, reverse=True)


def test_band_rule():
    from valueadd import _band_state
    assert _band_state(3.4) == "estable" and _band_state(3.75) == "vigilancia" and _band_state(4.02) == "tension"


def test_justify_fills_measure():
    import magazine
    pg = magazine.Page()
    txt = "La inflación general se ubicó en 3.75 por ciento y la subyacente en 3.80 por ciento durante octubre de este año."
    lines = pg.wrap(txt, 28, 500, magazine.SERIF)
    assert len(lines) > 1 and all(pg.width(" ".join(l), 28, magazine.SERIF) <= 500 for l in lines)
    assert magazine.edition_number(date(2026, 11, 24)) == 1 and magazine.edition_number(date(2026, 12, 1)) == 2


def test_publication_calendar():
    import calendario
    assert calendario.issue_date(1) == date(2026, 11, 23)
    assert calendario.issue_date(2) == date(2026, 12, 1)       # exception: Tuesday, after Banxico's survey
    assert calendario.issue_date(3) == date(2026, 12, 7)
    assert calendario.edition_number(date(2026, 11, 30)) == 1   # Monday 30-nov is skipped
    assert not calendario.is_publication_day(date(2026, 11, 30))
    assert calendario.edition_number(date(2026, 12, 1)) == 2 and calendario.is_publication_day(date(2026, 12, 1))
    assert not calendario.is_publication_day(date(2026, 12, 8))


def test_one_expectation_statistic_per_issue():
    import valueadd
    from analytics import build_snapshot
    from config import EXP_BASIS
    from sources import fetch_all
    d, _ = fetch_all(offline=True)
    if "exp_12m" not in d:
        return
    s = build_snapshot(d, date(2026, 12, 1))
    e, p = s["expectations"], s["policy"]
    key = "exp_12m_mean" if EXP_BASIS == "mean" else "exp_12m"
    assert p["real_basis"] == ("mean" if key == "exp_12m_mean" else "median")
    assert abs(p["real_ex_ante"] - (p["rate"] - e[key])) < 0.011
    th = {r["key"]: r for r in valueadd.thermometer(s)}
    assert th["expectations"]["value"] == e[key]


def test_fortnight_only_when_newer():
    from analytics import fortnight_block
    assert fortnight_block(date(2026, 11, 23), "2026-10") is None      # not yet published
    q = fortnight_block(date(2026, 12, 1), "2026-10")
    if q:
        assert q["period"] == "2026-11" and q["half"] == 1
    assert fortnight_block(date(2026, 12, 10), "2026-11") is None      # monthly print supersedes it


def test_peers_label_laggards():
    import valueadd
    from sources import fetch_peers
    b, _ = fetch_peers(offline=True)
    pr = valueadd.peers(b, 6.25)
    if not pr:
        return
    assert all(r["cpi_month"] == pr["cpi_month"] or pr["lagging"].get(r["c"]) == r["cpi_month"] for r in pr["rows"])
