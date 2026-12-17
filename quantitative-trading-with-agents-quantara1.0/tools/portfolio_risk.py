"""Sector-concentration proxy and deterministic stress losses, not new trade limits.

Uses compute_portfolio's holdings list and total equity (including cash).
Unknown sectors/unpriced assets are reported rather than silently called diversified.
"""
import math

# Preserve the original contribution's grouping, including cloud/internet in Technology.
TICKER_SECTORS = {
    "NVDA": "Technology", "AAPL": "Technology", "MSFT": "Technology",
    "AMZN": "Technology", "GOOGL": "Technology", "GOOG": "Technology",
    "META": "Technology", "TSLA": "Consumer Discretionary",
    "JPM": "Financials", "XOM": "Energy",
}
SECTOR_ALIASES = {
    "semiconductors": "Technology", "consumer tech": "Technology",
    "software": "Technology", "e-commerce & cloud": "Technology",
    "internet": "Technology", "banking": "Financials",
    "automotive": "Consumer Discretionary",
}
SLOWDOWN_SHOCKS = {
    "technology": 0.15, "financials": 0.18, "consumer discretionary": 0.20,
    "industrials": 0.16, "energy": 0.14, "healthcare": 0.08,
    "consumer staples": 0.07, "utilities": 0.05,
}


def analyze_portfolio_risk(portfolio: dict) -> dict:
    """Return 1-10 scores and percentage losses for main's portfolio schema.

    Correlation is a sector proxy, not historical return correlation. Concentration
    uses the larger of holding-count share and invested-value share, excluding cash.
    Stress losses are estimates for priced assets only when valuation is incomplete.
    """
    positions, unpriced, unknown = [], [], []
    for holding in portfolio.get("holdings", []):
        ticker = str(holding["ticker"]).strip().upper()
        raw_sector = str(holding.get("sector") or "").strip()
        if ticker == "CASH" or raw_sector.lower() == "cash" or holding.get("quantity") == 0:
            continue
        sector = (SECTOR_ALIASES.get(raw_sector.lower(), raw_sector.title()) if raw_sector
                  else TICKER_SECTORS.get(ticker, "Unknown"))
        if sector == "Unknown":
            unknown.append(ticker)
        value = holding.get("value")
        if value is None or not math.isfinite(value) or value < 0:
            unpriced.append(ticker)
            value = 0.0
        positions.append((sector, value))

    counts, values = {}, {}
    for sector, value in positions:
        counts[sector] = counts.get(sector, 0) + 1
        values[sector] = values.get(sector, 0.0) + value
    invested = sum(values.values())
    concentration = max((max(count / len(positions), values[sector] / invested if invested else 0)
                         for sector, count in counts.items()), default=0.0)
    if concentration <= 0.50:
        score = 1 + math.floor(2 * concentration / 0.50 + 0.5)
    elif concentration <= 0.75:
        score = 4 + math.floor(3 * (concentration - 0.50) / 0.25 + 0.5)
    else:
        score = 8 + math.floor(2 * (concentration - 0.75) / 0.25 + 0.5)
    level = "Low" if score <= 3 else "Medium" if score <= 7 else "High"

    equity = portfolio.get("total_value") or 0.0
    valid_equity = math.isfinite(equity) and equity > 0
    losses = {"Market Crash": 0.0, "Technology Crash": 0.0, "Economic Slowdown": 0.0}
    if valid_equity:
        losses = {
            "Market Crash": round(invested / equity * 20, 4),
            "Technology Crash": round(sum(v for s, v in positions if s.lower() == "technology") / equity * 30, 4),
            "Economic Slowdown": round(sum(v * SLOWDOWN_SHOCKS.get(s.lower(), 0.12) for s, v in positions) / equity * 100, 4),
        }
    worst = max(losses, key=losses.get)
    stress_score = max(1, min(10, math.ceil(losses[worst] / 3)))
    resilience = ("Strong resilience" if stress_score <= 3 else
                  "Moderate resilience" if stress_score <= 7 else "Poor resilience")
    complete = bool(portfolio.get("valuation_complete", True) and not unpriced and not unknown
                    and math.isfinite(equity) and (equity > 0 or not positions))
    summary = (f"Sector-concentration proxy {score}/10 ({level}); stress test {stress_score}/10 "
               f"({resilience}; worst: {worst} at -{losses[worst]:.1f}%).")
    if not complete:
        summary += " Incomplete valuation or sector coverage; losses cover priced holdings only."
    return {
        "correlation_score": score, "correlation_level": level,
        "sector_concentration_percent": round(concentration * 100, 4),
        "sector_values": values, "unknown_sector_holdings": unknown,
        "unpriced_holdings": unpriced, "analysis_complete": complete,
        "stress_test_score": stress_score, "stress_worst_loss_pct": losses[worst],
        "worst_scenario": worst, "stress_test_results": losses,
        "resilience": resilience, "summary": summary,
    }
