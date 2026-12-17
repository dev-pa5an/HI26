"""Main-architecture tests; all execution writes are confined to pytest tmp_path."""
import importlib
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import portfolio_tools as pt
from tools import trade_execution as execution
from tools import trading_tools, review_flow
from tools.portfolio_risk import analyze_portfolio_risk


@pytest.fixture
def wallet(tmp_path, monkeypatch):
    path = tmp_path / "wallet.csv"
    monkeypatch.setattr(pt, "WALLET_FILES", (path,))
    monkeypatch.setattr(execution, "HISTORY_FILE", tmp_path / "history.csv")
    prices = {"NVDA": 100.0, "AAPL": 100.0, "JPM": 100.0, "XOM": 100.0}

    def snapshot(ticker, as_of=None):
        if ticker not in prices:
            raise FileNotFoundError(ticker)
        return {"current_price": prices[ticker]}

    monkeypatch.setattr(pt, "compute_snapshot", snapshot)
    monkeypatch.setattr(execution, "compute_snapshot", snapshot)
    monkeypatch.setattr(trading_tools, "has_market_data", lambda t: t in prices)

    def write(cash=7500, holdings=None):
        rows = [{"Asset": "CASH", "Quantity": cash, "Type": "Cash"}]
        rows += [{"Asset": t, "Quantity": q, "Type": "Stock"}
                 for t, q in (holdings if holdings is not None else {"NVDA": 25}).items()]
        pd.DataFrame(rows).to_csv(path, index=False)
        return path

    write()
    return SimpleNamespace(write=write, path=path, prices=prices, snapshot=snapshot)


def proposal(qty=5):
    return dict(ticker="NVDA", decision="BUY", quantity=qty, price_per_share=100.0,
                estimated_total=qty * 100.0, requires_human_approval=True, news_id="n1")


def test_main_limits_unchanged(wallet):
    assert pt.load_risk_limits() == pt.DEFAULT_RISK_LIMITS == {
        "max_position_weight_percent": 30.0,
        "max_trade_size_percent": 10.0,
        "min_cash_reserve_percent": 5.0,
    }


@pytest.mark.parametrize("qty,allowed", [(5, True), (6, False)])
def test_thirty_percent_includes_existing_stock(wallet, qty, allowed):
    assert pt.evaluate_trade("NVDA", "BUY", qty)["allowed"] is allowed


@pytest.mark.parametrize("qty,allowed", [(5, True), (6, False)])
def test_five_percent_cash_boundary(wallet, qty, allowed):
    wallet.write(1000, {"JPM": 45, "XOM": 45})
    result = pt.evaluate_trade("NVDA", "BUY", qty)
    assert result["allowed"] is allowed
    assert result["cash_after"] == 1000 - qty * 100


def test_existing_ten_percent_trade_limit(wallet):
    wallet.write(10000, {})
    assert not pt.evaluate_trade("NVDA", "BUY", 11)["allowed"]
    assert pt.evaluate_trade("NVDA", "BUY", 10)["allowed"]


def pf(holdings, cash=0):
    return dict(holdings=holdings, cash=cash,
                total_value=cash + sum(h.get("value") or 0 for h in holdings),
                valuation_complete=all(h.get("value") is not None for h in holdings))


def holding(ticker, value, sector=None):
    return dict(ticker=ticker, quantity=1, value=value, sector=sector)


def test_technology_grouping_and_stress():
    result = analyze_portfolio_risk(pf([holding("NVDA", 3000), holding("AAPL", 3000)], 4000))
    assert result["correlation_score"] == 10
    assert result["correlation_level"] == "High"
    assert result["stress_test_results"] == {
        "Market Crash": 12.0, "Technology Crash": 18.0, "Economic Slowdown": 9.0}
    assert result["worst_scenario"] == "Technology Crash"
    assert result["stress_test_score"] == 6


def test_diversified_sectors_and_slowdown():
    result = analyze_portfolio_risk(pf([
        holding("NVDA", 1000), holding("JPM", 1000), holding("TSLA", 1000),
        holding("XOM", 1000), holding("OTHER", 1000, "Utilities")]))
    assert result["correlation_level"] == "Low"
    assert result["stress_test_results"]["Economic Slowdown"] == pytest.approx(14.4)
    assert result["worst_scenario"] == "Market Crash"


def test_value_concentration_not_just_count():
    result = analyze_portfolio_risk(pf([holding("NVDA", 9000), holding("JPM", 500), holding("XOM", 500)]))
    assert result["sector_concentration_percent"] == 90
    assert result["correlation_level"] == "High"


def test_subsector_normalization():
    result = analyze_portfolio_risk(pf([holding("ONE", 100, "Software"), holding("TWO", 100, "Semiconductors")]))
    assert result["sector_values"] == {"Technology": 200}


def test_cash_reduces_stress_not_concentration():
    a = analyze_portfolio_risk(pf([holding("NVDA", 1000)]))
    b = analyze_portfolio_risk(pf([holding("NVDA", 1000)], 9000))
    assert a["correlation_score"] == b["correlation_score"] == 10
    assert a["stress_worst_loss_pct"] == 30
    assert b["stress_worst_loss_pct"] == 3


@pytest.mark.parametrize("cash", [0, 10000])
def test_empty_and_cash_only(cash):
    result = analyze_portfolio_risk(pf([], cash))
    assert result["correlation_score"] == result["stress_test_score"] == 1
    assert result["stress_worst_loss_pct"] == 0


def test_unknown_and_unpriced_explicit():
    result = analyze_portfolio_risk(pf([holding("MYSTERY", None), holding("NVDA", 1000)]))
    assert not result["analysis_complete"]
    assert result["unknown_sector_holdings"] == ["MYSTERY"]
    assert result["unpriced_holdings"] == ["MYSTERY"]
    assert "Incomplete" in result["summary"]


def test_portfolio_tool_and_dashboard_table_compatible(wallet):
    portfolio = pt.compute_portfolio()
    assert portfolio["risk_analysis"]["correlation_score"] == 10
    assert pt.get_portfolio_summary(None)["risk_analysis"] == portfolio["risk_analysis"]
    table = pt.portfolio_table(portfolio)
    assert list(table["Asset"]) == ["NVDA", "CASH"]
    assert portfolio["total_value"] == 10000


@pytest.fixture
def agent_modules(wallet, monkeypatch):
    monkeypatch.setenv("MODEL", "openai/test-model")
    portfolio_agent = importlib.import_module("agents.portfolio_agent")
    trading_agent = importlib.import_module("agents.trading_agent")
    monkeypatch.setattr(trading_agent, "compute_snapshot", wallet.snapshot)
    return portfolio_agent, trading_agent


def test_agent_output_and_trading_request(wallet, agent_modules):
    portfolio_agent, trading_agent = agent_modules
    result = portfolio_agent.normalize_portfolio_analysis(
        {"action": "BUY", "recommended_quantity": 6, "reasoning": "Signal"}, "NVDA")
    assert result["recommended_quantity"] == 5
    assert result["risk_analysis"]["correlation_score"] == 10
    assert "Sector-concentration proxy" in result["reasoning"]
    from agents.runner import format_trading_request
    assert '"risk_analysis"' in format_trading_request({}, {}, {}, result, "NVDA")
    trade = trading_agent.normalize_trading_proposal({"decision": "BUY", "quantity": 6}, "NVDA")
    assert trade["quantity"] == 5
    assert trade["requires_human_approval"]


def test_blocked_execution_leaves_wallet_and_history_unchanged(wallet):
    before = wallet.path.read_bytes()
    with pytest.raises(trading_tools.ProposalRejected):
        execution.execute_trade(proposal(6))
    assert wallet.path.read_bytes() == before
    assert not execution.HISTORY_FILE.exists()


def test_execution_revalidates_pending_proposals(wallet):
    execution.execute_trade(proposal(5))
    before = wallet.path.read_bytes()
    with pytest.raises(trading_tools.ProposalRejected):
        execution.execute_trade(proposal(1))
    assert wallet.path.read_bytes() == before
    assert len(execution.load_trade_history()) == 1
    assert pt.compute_portfolio()["holdings"][0]["weight_percent"] == 30


def test_cash_revalidated_before_execution(wallet):
    wallet.write(1000, {"JPM": 45, "XOM": 45})
    assert not trading_tools.validate_proposal(proposal(5))
    wallet.write(900, {"JPM": 46, "XOM": 45})
    before = wallet.path.read_bytes()
    with pytest.raises(trading_tools.ProposalRejected):
        execution.execute_trade(proposal(5))
    assert wallet.path.read_bytes() == before
    assert not execution.HISTORY_FILE.exists()


def test_changed_execution_price_rejected(wallet):
    wallet.prices["NVDA"] = 101.0
    with pytest.raises(trading_tools.ProposalRejected):
        execution.execute_trade(proposal(1))
    assert not execution.HISTORY_FILE.exists()


def test_review_callback_refresh_and_duplicate_protection(wallet):
    run = {"ticker": "NVDA", "result": proposal(5)}
    state = {"trading_proposals": {0: [run]}}
    review_flow.init_review_state(state)
    review_flow.approve_proposal(state, 0, run, {})
    assert state["news_status"][0] == "processed"
    assert pt.compute_portfolio()["cash"] == 7000
    assert "risk_analysis" in pt.compute_portfolio()
    review_flow.approve_proposal(state, 0, run, {})
    assert len(execution.load_trade_history()) == 1


@pytest.mark.parametrize("entrypoint", ["app.py", "myapp.py"])
def test_dashboard_startup(wallet, agent_modules, entrypoint):
    from streamlit.testing.v1 import AppTest
    path = Path(__file__).resolve().parents[1] / entrypoint
    app = AppTest.from_file(str(path)).run(timeout=30)
    assert not app.exception
