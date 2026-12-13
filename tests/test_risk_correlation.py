"""Tests for sector-based correlation risk scoring in core.agents.risk_agent."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running pytest from either the workspace root or HI26/.
HI26_ROOT = Path(__file__).resolve().parents[1]
if str(HI26_ROOT) not in sys.path:
    sys.path.insert(0, str(HI26_ROOT))

from core.agents import risk_agent  # noqa: E402


EXPECTED_EXISTING_KEYS = {
    "held",
    "weight",
    "sector",
    "sector_weight",
    "room",
    "spendable",
    "level",
    "cash",
    "equity",
    "summary",
}


def _market(vol: float = 0.25) -> dict:
    return {"vol": vol}


def test_diversified_portfolio_low_correlation() -> None:
    pf = {
        "cash": 2000.0,
        "equity": 10000.0,
        "sectors": {"Semiconductors": 2000.0, "Banking": 2000.0, "Energy": 2000.0, "Automotive": 2000.0},
        "positions": {
            "NVDA": {"qty": 10, "price": 200.0, "value": 2000.0, "sector": "Semiconductors"},
            "JPM": {"qty": 10, "price": 200.0, "value": 2000.0, "sector": "Banking"},
            "XOM": {"qty": 20, "price": 100.0, "value": 2000.0, "sector": "Energy"},
            "TSLA": {"qty": 10, "price": 200.0, "value": 2000.0, "sector": "Automotive"},
        },
    }
    res = risk_agent("NVDA", 200.0, pf, _market())

    assert EXPECTED_EXISTING_KEYS.issubset(res.keys())
    assert 1 <= res["correlation_score"] <= 3
    assert res["correlation_level"] == "Low"
    assert "Correlation" in res["summary"]


def test_technology_heavy_portfolio_normalizes_subsectors() -> None:
    pf = {
        "cash": 1000.0,
        "equity": 10000.0,
        "sectors": {
            "Semiconductors": 2500.0,
            "Consumer Tech": 2000.0,
            "Software": 2000.0,
            "E-commerce & Cloud": 1500.0,
            "Internet": 1000.0,
        },
        "positions": {
            "NVDA": {"qty": 10, "price": 250.0, "value": 2500.0, "sector": "Semiconductors"},
            "AAPL": {"qty": 10, "price": 200.0, "value": 2000.0, "sector": "Consumer Tech"},
            "MSFT": {"qty": 5, "price": 400.0, "value": 2000.0, "sector": "Software"},
            "AMZN": {"qty": 10, "price": 150.0, "value": 1500.0, "sector": "E-commerce & Cloud"},
            "GOOGL": {"qty": 5, "price": 200.0, "value": 1000.0, "sector": "Internet"},
        },
    }
    res = risk_agent("NVDA", 250.0, pf, _market())

    assert res["correlation_score"] == 10
    assert res["correlation_level"] == "High"
    assert "Technology" in res["summary"]


def test_single_stock_portfolio_high_correlation() -> None:
    pf = {
        "cash": 0.0,
        "equity": 5000.0,
        "sectors": {"Energy": 5000.0},
        "positions": {
            "XOM": {"qty": 50, "price": 100.0, "value": 5000.0, "sector": "Energy"},
        },
    }
    res = risk_agent("XOM", 100.0, pf, _market())

    assert res["correlation_score"] == 10
    assert res["correlation_level"] == "High"


def test_portfolio_containing_cash_excludes_cash_from_concentration() -> None:
    pf = {
        "cash": 8000.0,
        "equity": 10000.0,
        "sectors": {"Energy": 500.0, "Banking": 500.0, "Automotive": 500.0, "Semiconductors": 500.0},
        "positions": {
            "CASH": {"qty": 8000, "price": 1.0, "value": 8000.0, "sector": "Cash"},
            "XOM": {"qty": 5, "price": 100.0, "value": 500.0, "sector": "Energy"},
            "JPM": {"qty": 2, "price": 250.0, "value": 500.0, "sector": "Banking"},
            "TSLA": {"qty": 2, "price": 250.0, "value": 500.0, "sector": "Automotive"},
            "NVDA": {"qty": 5, "price": 100.0, "value": 500.0, "sector": "Semiconductors"},
        },
    }
    res = risk_agent("XOM", 100.0, pf, _market())

    # If cash (80%) were counted, score would be High (8-10). Excluding cash -> 25% each -> Low.
    assert 1 <= res["correlation_score"] <= 3
    assert res["correlation_level"] == "Low"


def test_edge_cases_empty_zero_and_missing_sector() -> None:
    empty_pf = {"cash": 5000.0, "equity": 5000.0, "sectors": {}, "positions": {}}
    res_empty = risk_agent("NVDA", 100.0, empty_pf, _market())
    assert res_empty["correlation_score"] == 1
    assert res_empty["correlation_level"] == "Low"

    zero_pf = {
        "cash": 0.0,
        "equity": 0.0,
        "sectors": {},
        "positions": {"CUSTOM": {"qty": 0, "price": 0.0, "value": 0.0}},
    }
    res_zero = risk_agent("CUSTOM", 0.0, zero_pf, _market())
    assert res_zero["weight"] == 0.0
    assert 1 <= res_zero["correlation_score"] <= 10
    assert res_zero["sector"] == "Unknown"


def test_stress_test_technology_heavy_portfolio() -> None:
    pf = {
        "cash": 1000.0,
        "equity": 10000.0,
        "sectors": {
            "Semiconductors": 2500.0,
            "Consumer Tech": 2000.0,
            "Software": 2000.0,
            "E-commerce & Cloud": 1500.0,
            "Internet": 1000.0,
        },
        "positions": {
            "NVDA": {"qty": 10, "price": 250.0, "value": 2500.0, "sector": "Semiconductors"},
            "AAPL": {"qty": 10, "price": 200.0, "value": 2000.0, "sector": "Consumer Tech"},
            "MSFT": {"qty": 5, "price": 400.0, "value": 2000.0, "sector": "Software"},
            "AMZN": {"qty": 10, "price": 150.0, "value": 1500.0, "sector": "E-commerce & Cloud"},
            "GOOGL": {"qty": 5, "price": 200.0, "value": 1000.0, "sector": "Internet"},
        },
    }
    res = risk_agent("NVDA", 250.0, pf, _market())

    assert EXPECTED_EXISTING_KEYS.issubset(res.keys())
    assert res["stress_test_results"]["Market Crash"] == 18.0
    assert res["stress_test_results"]["Technology Crash"] == 27.0
    assert res["stress_test_results"]["Economic Slowdown"] == 13.5
    assert res["worst_scenario"] == "Technology Crash"
    assert res["stress_worst_loss_pct"] == 27.0
    assert res["stress_test_score"] == 9
    assert "Poor resilience" in res["summary"]


def test_stress_test_diversified_portfolio() -> None:
    pf = {
        "cash": 1000.0,
        "equity": 10000.0,
        "sectors": {
            "Semiconductors": 2000.0,
            "Financials": 2000.0,
            "Energy": 2000.0,
            "Healthcare": 1500.0,
            "Consumer Staples": 1500.0,
        },
        "positions": {
            "NVDA": {"qty": 10, "price": 200.0, "value": 2000.0, "sector": "Semiconductors"},
            "JPM": {"qty": 10, "price": 200.0, "value": 2000.0, "sector": "Financials"},
            "XOM": {"qty": 20, "price": 100.0, "value": 2000.0, "sector": "Energy"},
            "JNJ": {"qty": 10, "price": 150.0, "value": 1500.0, "sector": "Healthcare"},
            "PG": {"qty": 10, "price": 150.0, "value": 1500.0, "sector": "Consumer Staples"},
        },
    }
    res = risk_agent("NVDA", 200.0, pf, _market())

    assert res["stress_test_results"]["Market Crash"] == 18.0
    assert res["stress_test_results"]["Technology Crash"] == 6.0
    assert res["stress_test_results"]["Economic Slowdown"] == 11.65
    assert res["worst_scenario"] == "Market Crash"
    assert res["stress_worst_loss_pct"] == 18.0
    assert res["stress_test_score"] == 6
    assert "Moderate resilience" in res["summary"]


def test_stress_test_significant_cash_reserves() -> None:
    pf = {
        "cash": 8000.0,
        "equity": 10000.0,
        "sectors": {
            "Energy": 500.0,
            "Financials": 500.0,
            "Utilities": 500.0,
            "Semiconductors": 500.0,
        },
        "positions": {
            "CASH": {"qty": 8000, "price": 1.0, "value": 8000.0, "sector": "Cash"},
            "XOM": {"qty": 5, "price": 100.0, "value": 500.0, "sector": "Energy"},
            "JPM": {"qty": 2, "price": 250.0, "value": 500.0, "sector": "Financials"},
            "NEE": {"qty": 10, "price": 50.0, "value": 500.0, "sector": "Utilities"},
            "NVDA": {"qty": 5, "price": 100.0, "value": 500.0, "sector": "Semiconductors"},
        },
    }
    res = risk_agent("XOM", 100.0, pf, _market())

    assert res["stress_test_results"]["Market Crash"] == 4.0
    assert res["stress_test_results"]["Technology Crash"] == 1.5
    assert res["stress_test_results"]["Economic Slowdown"] == 2.6
    assert res["worst_scenario"] == "Market Crash"
    assert res["stress_worst_loss_pct"] == 4.0
    assert res["stress_test_score"] == 2
    assert "Strong resilience" in res["summary"]


def test_stress_test_zero_equity_and_missing_values() -> None:
    cash_only_pf = {
        "cash": 5000.0,
        "equity": 5000.0,
        "sectors": {},
        "positions": {"CASH": {"qty": 5000, "price": 1.0, "value": 5000.0, "sector": "Cash"}},
    }
    res_cash = risk_agent("NVDA", 100.0, cash_only_pf, _market())
    assert res_cash["stress_test_results"] == {
        "Market Crash": 0.0,
        "Technology Crash": 0.0,
        "Economic Slowdown": 0.0,
    }
    assert res_cash["stress_worst_loss_pct"] == 0.0
    assert res_cash["stress_test_score"] == 1
    assert "Strong resilience" in res_cash["summary"]

    missing_pf: dict = {}
    res_missing = risk_agent("NVDA", 100.0, missing_pf, _market())
    assert res_missing["stress_worst_loss_pct"] == 0.0
    assert res_missing["stress_test_score"] == 1

    zero_pf = {
        "cash": 0.0,
        "equity": 0.0,
        "sectors": {},
        "positions": {"CUSTOM": {"qty": 0, "price": 0.0, "value": 0.0}},
    }
    res_zero = risk_agent("CUSTOM", 0.0, zero_pf, _market())
    assert res_zero["stress_worst_loss_pct"] == 0.0
    assert res_zero["stress_test_score"] == 1


def test_stress_test_worst_scenario_identification_and_sector_shocks() -> None:
    # Portfolio with Consumer Discretionary, Industrials, Utilities, and an unmapped sector (Other -> -12%)
    non_tech_pf = {
        "cash": 0.0,
        "equity": 10000.0,
        "sectors": {
            "Consumer Discretionary": 2500.0,
            "Industrials": 2500.0,
            "Utilities": 2500.0,
            "Real Estate": 2500.0,
        },
        "positions": {
            "HD": {"qty": 10, "price": 250.0, "value": 2500.0, "sector": "Consumer Discretionary"},
            "CAT": {"qty": 10, "price": 250.0, "value": 2500.0, "sector": "Industrials"},
            "NEE": {"qty": 50, "price": 50.0, "value": 2500.0, "sector": "Utilities"},
            "PLD": {"qty": 25, "price": 100.0, "value": 2500.0, "sector": "Real Estate"},
        },
    }
    res_non_tech = risk_agent("HD", 250.0, non_tech_pf, _market())
    assert res_non_tech["stress_test_results"]["Market Crash"] == 20.0
    assert res_non_tech["stress_test_results"]["Technology Crash"] == 0.0
    assert res_non_tech["stress_test_results"]["Economic Slowdown"] == 13.25
    assert res_non_tech["worst_scenario"] == "Market Crash"
    assert res_non_tech["stress_worst_loss_pct"] == 20.0
    assert res_non_tech["stress_test_score"] == 7

    # Portfolio where Technology Crash (70% * 30% = 21%) exceeds Market Crash (100% * 20% = 20%)
    tech_dominant_pf = {
        "cash": 0.0,
        "equity": 10000.0,
        "sectors": {"Software": 7000.0, "Energy": 3000.0},
        "positions": {
            "MSFT": {"qty": 14, "price": 500.0, "value": 7000.0, "sector": "Software"},
            "XOM": {"qty": 30, "price": 100.0, "value": 3000.0, "sector": "Energy"},
        },
    }
    res_tech = risk_agent("MSFT", 500.0, tech_dominant_pf, _market())
    assert res_tech["stress_test_results"]["Market Crash"] == 20.0
    assert res_tech["stress_test_results"]["Technology Crash"] == 21.0
    assert res_tech["stress_test_results"]["Economic Slowdown"] == 14.7
    assert res_tech["worst_scenario"] == "Technology Crash"
    assert res_tech["stress_worst_loss_pct"] == 21.0
    assert res_tech["stress_test_score"] == 7
