"""Tests for the check-in report."""
from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from screener.checkin import is_checkin_session, next_checkin, round_to_tick, tick_for
from screener.config import load_config
from screener.fundamentals import evaluate
from screener.report_scan import FAILED_BANNER, build_report_html


@pytest.fixture(scope="module")
def cfg():
    return load_config()


def test_checkin_is_first_session_on_or_after_1st_and_15th():
    # Sat 15 Nov 2026 -> check-in is Mon 16 Nov.
    assert is_checkin_session(date(2026, 11, 13), date(2026, 11, 16), [1, 15])
    assert not is_checkin_session(date(2026, 11, 16), date(2026, 11, 17), [1, 15])
    assert next_checkin(date(2026, 11, 6), [1, 15]) == date(2026, 11, 16)
    assert next_checkin(date(2026, 11, 16), [1, 15]) == date(2026, 12, 1)


def test_prices_round_to_valid_ticks():
    assert tick_for(370) == 0.05 and tick_for(1221) == 0.10 and tick_for(51710) == 5.0
    assert round_to_tick(370.43) == 370.40
    assert round_to_tick(1221.87) == 1221.80


def test_fundamentals_missing_is_na_not_pass(cfg):
    r = evaluate("TCS", "IT", None, cfg)
    assert r.status == "N/A" and r.score is None


def test_fundamentals_pass_fail_and_bank_rules(cfg):
    cols = cfg["fundamentals"]["columns"]
    table = pd.DataFrame([
        {cols["symbol"]: "GOOD", cols["roce"]: 25, cols["debt_to_equity"]: 0.2, cols["sales_growth_3y"]: 15,
         cols["qtr_profit_yoy"]: 10, cols["promoter_pledge"]: 0, cols["roe"]: 20, cols["industry"]: "IT"},
        {cols["symbol"]: "DEBT", cols["roce"]: 25, cols["debt_to_equity"]: 2.5, cols["sales_growth_3y"]: 15,
         cols["qtr_profit_yoy"]: 10, cols["promoter_pledge"]: 0, cols["roe"]: 20, cols["industry"]: "Cement"},
        {cols["symbol"]: "BANKX", cols["roce"]: 5, cols["debt_to_equity"]: 9, cols["sales_growth_3y"]: 1,
         cols["qtr_profit_yoy"]: 5, cols["promoter_pledge"]: 0, cols["roe"]: 14, cols["industry"]: "Private Bank"},
    ])
    table["_sym"] = table[cols["symbol"]]
    table = table.set_index("_sym")
    assert evaluate("GOOD", "", table, cfg).status == "PASS"
    assert evaluate("DEBT", "", table, cfg).status == "FAIL"
    assert evaluate("BANKX", "", table, cfg).status == "PASS"     # ROCE and debt skipped for banks
    assert evaluate("MISSING", "", table, cfg).status == "N/A"


def _ctx(status):
    return {"generated": pd.Timestamp("2026-11-07 18:00"), "data_date": date(2026, 11, 6),
            "next_checkin": date(2026, 11, 16), "checkin_next": False, "regime_on": True,
            "backtest_status": status, "picks": [], "holdings": [], "notes": []}


def test_report_shows_failed_banner_when_backtest_failed(cfg):
    failed = {"passed": False, "reasons": ["average profit per trade after costs is zero or negative"],
              "oos_expectancy_inr": -120.0}
    html = build_report_html(_ctx(failed), cfg)
    assert FAILED_BANNER in html and 'class="banner red"' in html
    assert "—" not in html


def test_phone_message_is_short_and_says_what_to_do(cfg):
    from screener.report_scan import phone_message
    ctx = _ctx({"passed": True, "reasons": [], "oos_expectancy_inr": 2300.0})
    text = phone_message(ctx)
    assert "No action. Next check-in Mon 16 Nov." in text
    ctx = _ctx({"passed": False, "reasons": [], "oos_expectancy_inr": -1.0})
    ctx["checkin_next"] = True
    text = phone_message(ctx)
    assert "FAILED" in text and "CHECK-IN tomorrow" in text and "Nothing to change." in text
    assert len(text.splitlines()) < 10


def test_report_has_no_failed_banner_when_backtest_passed(cfg):
    ok = {"passed": True, "reasons": [], "oos_expectancy_inr": 2300.0}
    html = build_report_html(_ctx(ok), cfg)
    assert FAILED_BANNER not in html
    assert "Not investment advice" in html


# ------------------------------------------------------------------- Safe Basket

def _basket():
    from screener.basket import Basket
    items = [{"symbol": "NIFTYBEES", "name": "50 biggest companies", "weight": 20, "price": 290.0},
             {"symbol": "GOLDBEES", "name": "Gold", "weight": 20, "price": 100.0},
             {"symbol": "LIQUIDCASE", "name": "Works like a savings account", "weight": 60, "price": 120.0}]
    return Basket(items, {"since": 2010, "cagr": 7.7, "max_dd": -8.2, "last_year": 1.0, "beat_fd_1y": 69.0,
                          "beat_fd_3y": 68.0, "worst_1y": -1.5, "worst_3y": 10.3})


PASSED = {"passed": True, "reasons": [], "oos_expectancy_inr": 2300.0}


def test_basket_weights_add_up_to_100(cfg):
    assert sum(f["weight_pct"] for f in cfg["basket"]["funds"]) == 100


def test_basket_simulation_and_summary():
    from screener.basket import simulate, summarise
    idx = pd.bdate_range("2020-01-01", periods=1100)
    g = pd.DataFrame({"A": 0.0, "B": 0.0}, index=idx)
    s = simulate(g, {"A": 0.5, "B": 0.5}, 0.15)
    assert s.iloc[-1] == pytest.approx(1.0)              # nothing moved, so nothing was traded
    out = summarise(s, 6.5)
    assert out["beat_fd_3y"] == 0 and out["max_dd"] == 0
    g["A"] = 0.001
    assert simulate(g, {"A": 0.5, "B": 0.5}, 0.15).iloc[-1] < simulate(g, {"A": 0.5, "B": 0.5}, 0.0).iloc[-1]


def test_basket_past_figures_do_not_use_wrong_prices():
    from screener.basket import drop_bad_ticks
    c = pd.Series(100.0, index=pd.bdate_range("2024-01-01", periods=60))
    c.iloc[30] = 1000.0
    assert len(drop_bad_ticks(c)) == 59 and drop_bad_ticks(c).max() == 100


def test_weak_market_offers_only_the_basket(cfg):
    ctx = {**_ctx(PASSED), "regime_on": False, "basket": _basket()}
    html = build_report_html(ctx, cfg)
    assert "Safe Basket only today" in html and "Feel like buying a stock?" in html
    assert 'id="today"' not in html
    assert "Sell them on Mon 16 Nov" in html
    assert "not guaranteed to beat an FD" in html
    assert '"stocksOk":false' in html and '"stocks":[]' in html      # no stock reaches the page
    assert '"s":"LIQUIDCASE"' in html


def test_failed_test_never_offers_stocks(cfg):
    html = build_report_html({**_ctx({**PASSED, "passed": False}), "basket": _basket()}, cfg)
    assert "Do not buy the stocks" in html and 'id="today"' not in html and '"stocks":[]' in html


def test_page_still_works_without_the_basket(cfg):
    html = build_report_html({**_ctx(PASSED), "regime_on": False, "basket": None}, cfg)
    assert "Don&#x27;t buy stocks now" in html and 'id="mS"' not in html


def test_basket_failure_does_not_stop_the_report(cfg, monkeypatch):
    from screener import basket

    def boom(*a, **k):
        raise RuntimeError("no internet")
    monkeypatch.setattr(basket, "update_symbol", boom)
    assert basket.build_basket(cfg) is None


def test_half_published_day_is_not_used_for_ranking():
    from scan import last_complete_day
    d23, d24 = pd.Timestamp("2026-12-23"), pd.Timestamp("2026-12-24")
    assert last_complete_day(pd.Series([d24] * 77 + [d23] * 22)) == d23
    assert last_complete_day(pd.Series([d24] * 97 + [d23] * 2)) == d24


def _why(sym="AAA", close=100.0):
    from types import SimpleNamespace
    return SimpleNamespace(symbol=sym, company=sym + " Ltd", brands=["Soap </script>"], logo="",
                           levels={"buy": 102.0, "stop": 85.0, "gtt": 84.15, "close": close, "aim": 125.4})


def test_strong_market_plan_has_buy_stop_and_target(cfg):
    import json
    import re
    ctx = {**_ctx(PASSED), "basket": _basket(), "watch_why": [_why(s) for s in "ABCDEFG"]}
    html = build_report_html(ctx, cfg)
    assert 'id="today"' in html and "Show me how to buy" in html
    raw = re.search(r"window.__PLAN=(.*?);window.__LIVE", html, re.S).group(1)
    assert "</script>" not in raw
    plan = json.loads(raw)
    assert plan["stocksOk"] and len(plan["stocks"]) == 5                # only the top 5 are for buying
    assert {"max", "stop", "gtt", "aim"} <= set(plan["stocks"][0])
    assert "—" not in html


def test_checkin_eve_says_what_to_do_and_when_to_come_back(cfg):
    html = build_report_html({**_ctx(PASSED), "checkin_next": True, "watch_why": [_why()]}, cfg)
    assert "Check-in on Mon 16 Nov" in html and "until Tue 1 Dec" in html
