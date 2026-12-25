"""Safe Basket: a low-risk mix of three funds that can be bought on any day.

The mix is fixed in config.yaml. The past figures shown on the page are worked out here from
daily prices since 2010. The liquid fund is assumed to earn a fixed rate, because the real one
only started in 2024. Tax is not included. Nothing here is a promise about the future.
"""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .data import update_symbol, yahoo_ticker

log = logging.getLogger("screener.basket")

YEAR = 250   # sessions in a year


@dataclass
class Basket:
    items: list[dict]                       # symbol, name, weight (%), price
    stats: dict = field(default_factory=dict)


def drop_bad_ticks(c: pd.Series) -> pd.Series:
    """Remove single days with a wrong price (Yahoo left a few old days unadjusted for a
    unit split). Only used for the past figures, never for a buy or sell signal."""
    c = c.dropna()
    med = c.rolling(11, center=True, min_periods=3).median()
    return c[(c / med - 1).abs() < 0.3]


def simulate(growth: pd.DataFrame, weights: dict[str, float], cost_pct: float) -> pd.Series:
    """Value of 1 rupee. `growth` holds daily returns, one column per fund. The mix is brought
    back to its weights on the first session of each year, paying cost_pct on what is traded."""
    w = np.array([weights[c] for c in growth.columns], float)
    v, year, out = w.copy(), None, []
    for t, row in zip(growth.index, growth.to_numpy()):
        v = v * (1 + row)
        if year is not None and t.year != year:
            total = v.sum()
            target = total * w
            v = target * (1 - cost_pct / 100 * np.abs(target - v).sum() / total)
        year = t.year
        out.append(v.sum())
    return pd.Series(out, index=growth.index)


def summarise(s: pd.Series, fd_pct: float) -> dict:
    years = (s.index[-1] - s.index[0]).days / 365.25
    out = {"since": s.index[0].year, "cagr": ((s.iloc[-1] / s.iloc[0]) ** (1 / years) - 1) * 100,
           "max_dd": (s / s.cummax() - 1).min() * 100,
           "last_year": (s.iloc[-1] / s.iloc[-1 - YEAR] - 1) * 100 if len(s) > YEAR else math.nan}
    for k in (1, 3):
        q = (s / s.shift(YEAR * k)).dropna()
        out[f"beat_fd_{k}y"] = float((q > (1 + fd_pct / 100) ** k).mean() * 100) if len(q) else math.nan
        out[f"worst_{k}y"] = float((q.min() - 1) * 100) if len(q) else math.nan
    return {k: round(float(v), 2) if k != "since" else int(v) for k, v in out.items()}


def build_basket(cfg: dict) -> Basket | None:
    """Today's prices and past figures, or None if they cannot be worked out. A problem here
    must never stop the stock report."""
    b = cfg.get("basket") or {}
    if not b.get("enabled"):
        return None
    try:
        dcfg = {**cfg, "prices": {**cfg["prices"], "history_start": b["history_start"]}}
        closes, items = {}, []
        for f in b["funds"]:
            df, stale = update_symbol(yahoo_ticker(f["symbol"], cfg), dcfg)
            if stale:
                log.warning("%s: %s", f["symbol"], stale)
            c = drop_bad_ticks(df["Close"])
            items.append({"symbol": f["symbol"], "name": f["name"], "weight": f["weight_pct"],
                          "price": float(c.iloc[-1])})
            if not f.get("assumed_return_pct"):
                closes[f["symbol"]] = c
        growth = pd.DataFrame(closes).ffill().dropna().pct_change().fillna(0.0)
        for f in b["funds"]:
            if f.get("assumed_return_pct"):
                growth[f["symbol"]] = (1 + f["assumed_return_pct"] / 100) ** (1 / YEAR) - 1
        weights = {f["symbol"]: f["weight_pct"] / 100 for f in b["funds"]}
        return Basket(items, summarise(simulate(growth, weights, b["rebalance_cost_pct"]), b["fd_rate_pct"]))
    except Exception as exc:
        log.exception("Safe Basket left out: %s", exc)
        return None
