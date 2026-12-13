"""Stand-ins for the four agents described in the README.

Each function takes the inputs and returns the outputs a real Google ADK agent
would, so the dashboard can call `run_pipeline` today. Replace the function
bodies with ADK agent calls later; the views only depend on the returned dicts.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import pandas as pd

from core.sample_data import UNIVERSE

MAX_POSITION = 0.20  # largest share of equity one stock may reach
CASH_BUFFER = 0.10   # share of equity always kept in cash

TECH_SECTOR_MAP: dict[str, str] = {
    "semiconductors": "Technology",
    "consumer tech": "Technology",
    "software": "Technology",
    "e-commerce & cloud": "Technology",
    "internet": "Technology",
}

ECONOMIC_SLOWDOWN_SHOCKS: dict[str, float] = {
    "technology": 0.15,
    "financials": 0.18,
    "consumer discretionary": 0.20,
    "industrials": 0.16,
    "energy": 0.14,
    "healthcare": 0.08,
    "consumer staples": 0.07,
    "utilities": 0.05,
}
ECONOMIC_SLOWDOWN_OTHER_SHOCK = 0.12


@dataclass(frozen=True)
class Agent:
    key: str
    name: str
    role: str
    color: str
    icon: str


AGENTS: tuple[Agent, ...] = (
    Agent("news", "News & Sentiment", "Extracts tickers and scores sentiment", "#5AB0FF", "news"),
    Agent("market", "Market Analysis", "Reads trend, momentum and volatility", "#36CFC9", "chart"),
    Agent("risk", "Portfolio & Risk", "Checks exposure, cash and limits", "#F5B94E", "shield"),
    Agent("decision", "Trading Decision", "Combines signals into a proposal", "#8B93FF", "spark"),
)
AGENT = {a.key: a for a in AGENTS}


def sentiment_label(score: float) -> str:
    if score >= 0.2:
        return "Bullish"
    if score <= -0.2:
        return "Bearish"
    return "Neutral"


# ------------------------------------------------------------------ agents

def news_agent(item: dict) -> dict:
    score, impact = item["score"], item["impact"]
    label = sentiment_label(score)
    significance = "High" if impact >= 0.65 else "Medium" if impact >= 0.45 else "Low"
    tickers = list(item["tickers"])
    focus = tickers[0] if tickers else None
    if focus:
        summary = (f"{label} read on {UNIVERSE[focus].name} ({focus}) with "
                   f"{significance.lower()} market significance.")
    else:
        summary = "Macro headline with no single-stock focus; broad market read only."
    return dict(label=label, score=score, impact=impact, significance=significance,
                tickers=tickers, focus=focus, summary=summary)


def _rsi(close: pd.Series, n: int = 14) -> float:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = gain.iloc[-1] / loss.iloc[-1] if loss.iloc[-1] else float("inf")
    return float(100 - 100 / (1 + rs))


def market_agent(ticker: str, bars: pd.DataFrame) -> dict:
    close = bars["Close"]
    last = float(close.iloc[-1])
    sma20 = float(close.rolling(20).mean().iloc[-1])
    sma50 = float(close.rolling(50).mean().iloc[-1])
    if sma20 > sma50 and last > sma20:
        trend = "Uptrend"
    elif sma20 < sma50 and last < sma20:
        trend = "Downtrend"
    else:
        trend = "Sideways"
    rsi = _rsi(close)
    vol = float(close.pct_change().tail(20).std() * math.sqrt(252))

    def change(n: int) -> float:
        return float(last / close.iloc[-1 - n] - 1)

    window = bars.tail(20)
    momentum = "overbought" if rsi >= 70 else "oversold" if rsi <= 30 else "neutral momentum"
    summary = (f"{trend} with RSI {rsi:.0f} ({momentum}); one-month move {change(21):+.1%}, "
               f"volatility {vol:.0%}.")
    return dict(
        ticker=ticker, last=last, prev=float(close.iloc[-2]),
        chg_1d=change(1), chg_5d=change(5), chg_1m=change(21),
        sma20=sma20, sma50=sma50, trend=trend, rsi=rsi, vol=vol,
        support=float(window["Low"].min()), resistance=float(window["High"].max()),
        summary=summary,
    )


def _normalize_sector(sector: str | None) -> str:
    """Group related technology sub-sectors under Technology; default to Unknown."""
    cleaned = (sector or "").strip()
    if not cleaned:
        return "Unknown"
    return TECH_SECTOR_MAP.get(cleaned.lower(), cleaned)


def _non_cash_positions(pf: dict) -> list[tuple[str, float]]:
    """Extract (normalized_sector, value) pairs for all non-cash positions."""
    positions = pf.get("positions") or {}
    non_cash: list[tuple[str, float]] = []
    for sym, pos in positions.items():
        if not isinstance(pos, dict):
            continue
        if sym.strip().upper() == "CASH":
            continue
        raw_sector = pos.get("sector") or (UNIVERSE[sym].sector if sym in UNIVERSE else "")
        if raw_sector.strip().lower() == "cash":
            continue
        value = float(pos.get("value", 0.0) or 0.0)
        if value == 0.0 and pos.get("qty") and pos.get("price"):
            value = float(pos["qty"]) * float(pos["price"])
        non_cash.append((_normalize_sector(raw_sector), max(0.0, value)))
    return non_cash


def _correlation_risk(pf: dict) -> tuple[int, str, str]:
    """Compute a 1-10 sector-concentration proxy excluding cash.

    Returns (correlation_score, correlation_level, explanation).
    """
    non_cash = _non_cash_positions(pf)

    if not non_cash:
        return 1, "Low", "no non-cash holdings"

    total_count = len(non_cash)
    total_value = sum(v for _, v in non_cash)

    sector_counts: dict[str, int] = {}
    sector_values: dict[str, float] = {}
    for sec, val in non_cash:
        sector_counts[sec] = sector_counts.get(sec, 0) + 1
        sector_values[sec] = sector_values.get(sec, 0.0) + val

    top_sector = ""
    concentration = 0.0
    for sec, cnt in sector_counts.items():
        count_share = cnt / total_count
        weight_share = (sector_values[sec] / total_value) if total_value > 0 else 0.0
        sec_conc = max(count_share, weight_share)
        if sec_conc > concentration:
            concentration = sec_conc
            top_sector = sec

    if concentration <= 0.50:
        score = 1 + math.floor(2 * concentration / 0.50 + 0.5)
    elif concentration <= 0.75:
        score = 4 + math.floor(3 * (concentration - 0.50) / 0.25 + 0.5)
    else:
        score = 8 + math.floor(2 * (concentration - 0.75) / 0.25 + 0.5)
    score = max(1, min(10, score))

    level = "Low" if score <= 3 else "Medium" if score <= 7 else "High"
    return score, level, f"top sector {top_sector} at {concentration:.0%} concentration"


def _stress_test(pf: dict, equity: float, cash: float) -> tuple[int, float, str, dict[str, float], str]:
    """Run deterministic portfolio stress scenarios.

    Returns (stress_test_score, worst_loss_pct, worst_scenario, results, resilience).
    """
    non_cash = _non_cash_positions(pf)
    total_non_cash = sum(val for _, val in non_cash)
    denom = equity if equity > 0 else (total_non_cash + max(0.0, cash))

    if denom <= 0 or total_non_cash <= 0:
        results = {
            "Market Crash": 0.0,
            "Technology Crash": 0.0,
            "Economic Slowdown": 0.0,
        }
    else:
        market_crash = sum((val / denom) * 0.20 for _, val in non_cash) * 100.0
        tech_crash = sum(
            (val / denom) * (0.30 if sec.lower() == "technology" else 0.0)
            for sec, val in non_cash
        ) * 100.0
        slowdown = sum(
            (val / denom) * ECONOMIC_SLOWDOWN_SHOCKS.get(sec.lower(), ECONOMIC_SLOWDOWN_OTHER_SHOCK)
            for sec, val in non_cash
        ) * 100.0
        results = {
            "Market Crash": round(market_crash, 4),
            "Technology Crash": round(tech_crash, 4),
            "Economic Slowdown": round(slowdown, 4),
        }

    worst_scenario = max(results, key=lambda k: results[k])
    worst_loss_pct = results[worst_scenario]
    score = max(1, min(10, math.ceil(worst_loss_pct / 3)))
    resilience = (
        "Strong resilience" if score <= 3
        else "Moderate resilience" if score <= 7
        else "Poor resilience"
    )
    return score, worst_loss_pct, worst_scenario, results, resilience


def risk_agent(ticker: str, price: float, pf: dict, market: dict) -> dict:
    equity, cash = float(pf.get("equity", 0.0) or 0.0), float(pf.get("cash", 0.0) or 0.0)
    positions = pf.get("positions") or {}
    pos = positions.get(ticker)
    held = pos["qty"] if pos else 0
    weight = (held * price / equity) if equity > 0 else 0.0
    if pos and pos.get("sector"):
        sector = pos["sector"]
    elif ticker in UNIVERSE:
        sector = UNIVERSE[ticker].sector
    else:
        sector = "Unknown"
    sector_weight = (pf.get("sectors", {}).get(sector, 0.0) / equity) if equity > 0 else 0.0
    room = max(0.0, MAX_POSITION * equity - held * price)
    spendable = max(0.0, cash - CASH_BUFFER * equity)

    if weight > 0.15 or market["vol"] > 0.5:
        level = "Elevated"
    elif weight < 0.08 and market["vol"] < 0.3:
        level = "Low"
    else:
        level = "Moderate"

    correlation_score, correlation_level, corr_detail = _correlation_risk(pf)
    (
        stress_test_score,
        stress_worst_loss_pct,
        worst_scenario,
        stress_test_results,
        resilience,
    ) = _stress_test(pf, equity, cash)

    held_text = f"holds {held} shares ({weight:.1%} of equity)" if held else "no current position"
    summary = (f"{level} risk: {held_text}; {sector} is {sector_weight:.0%} of equity; "
               f"${spendable:,.0f} spendable above the cash buffer. "
               f"Correlation {correlation_score}/10 ({correlation_level}: {corr_detail}). "
               f"Stress test {stress_test_score}/10 ({resilience}; worst: "
               f"{worst_scenario} at -{stress_worst_loss_pct:.1f}%).")
    return dict(held=held, weight=weight, sector=sector, sector_weight=sector_weight,
                room=room, spendable=spendable, level=level, cash=cash, equity=equity,
                correlation_score=correlation_score, correlation_level=correlation_level,
                stress_test_score=stress_test_score,
                stress_worst_loss_pct=stress_worst_loss_pct,
                worst_scenario=worst_scenario,
                stress_test_results=stress_test_results,
                summary=summary)


def decision_agent(news: dict, market: dict, risk: dict) -> dict:
    s, impact = news["score"], news["impact"]
    price = market["last"]
    action, qty = "HOLD", 0

    if s >= 0.2 and market["trend"] != "Downtrend" and market["rsi"] < 78:
        budget = min(risk["equity"] * (0.015 + 0.035 * impact * s), risk["room"], risk["spendable"])
        qty = int(budget // price)
        action = "BUY" if qty > 0 else "HOLD"
    elif s <= -0.2 and risk["held"] > 0:
        qty = max(1, math.ceil(risk["held"] * min(0.6, 0.2 + 0.45 * impact * abs(s))))
        action = "SELL"

    aligned = (action == "BUY" and market["trend"] == "Uptrend") or (
        action == "SELL" and market["trend"] == "Downtrend")
    conf = 0.48 + 0.32 * abs(s) * impact + (0.12 if aligned else -0.04)
    conf += {"Low": 0.05, "Moderate": 0.0, "Elevated": -0.06}[risk["level"]]
    if (action == "BUY" and market["rsi"] >= 70) or (action == "SELL" and market["rsi"] <= 30):
        conf -= 0.07
    conf = min(0.95, max(0.35, conf))

    value = qty * price
    equity, held = risk["equity"], risk["held"]
    if action == "BUY":
        cash_after = risk["cash"] - value
        post_weight = (held * price + value) / equity
    elif action == "SELL":
        cash_after = risk["cash"] + value
        post_weight = (held - qty) * price / equity
    else:
        cash_after, post_weight = risk["cash"], risk["weight"]

    t = market["ticker"]
    phrase = {"Uptrend": "an uptrend", "Downtrend": "a downtrend",
              "Sideways": "a sideways range"}[market["trend"]]
    if action == "BUY":
        rationale = (f"{news['label']} news flow ({s:+.2f}, {news['significance'].lower()} significance) "
                     f"lines up with {t} trading in {phrase}. Buying {qty} shares takes the "
                     f"position to {post_weight:.1%} of the portfolio, inside the {MAX_POSITION:.0%} "
                     f"limit, and leaves {cash_after / equity:.0%} of equity in cash.")
    elif action == "SELL":
        rationale = (f"Negative headline ({s:+.2f}) while {t} is in {phrase}. Trimming "
                     f"{qty} of {held} shares cuts exposure to {post_weight:.1%} of the portfolio and "
                     f"raises cash to ${cash_after:,.0f}.")
    elif news["label"] == "Neutral":
        rationale = "Sentiment is too weak to act on. No change to the position."
    elif s < 0:
        rationale = f"Negative read, but there is no {t} position to reduce. Watching only."
    elif market["trend"] == "Downtrend":
        rationale = (f"Positive read, but {t} is still in a downtrend. The agents wait for the chart "
                     f"to confirm before adding.")
    elif market["rsi"] >= 78:
        rationale = f"Positive read, but {t} looks overbought (RSI {market['rsi']:.0f}). No chase."
    else:
        rationale = "Positive read, but position and cash limits leave no room to add."

    risks: list[str] = []
    if action == "BUY" and market["rsi"] >= 65:
        risks.append(f"RSI {market['rsi']:.0f} is stretched; the entry may see a short-term pullback.")
    if market["vol"] >= 0.4:
        risks.append(f"High volatility ({market['vol']:.0%} annualised) means wide daily swings.")
    if action == "BUY" and post_weight >= 0.15:
        risks.append(f"Position would be {post_weight:.1%} of the portfolio, close to the "
                     f"{MAX_POSITION:.0%} cap.")
    if action == "BUY" and risk["sector_weight"] >= 0.2:
        risks.append(f"{risk['sector']} is already {risk['sector_weight']:.0%} of equity.")
    if action == "SELL":
        risks.append("Selling into weakness may miss a rebound if the headline fades.")
    if len(risks) < 2:
        risks.append("Headline-driven signal; sentiment can reverse on follow-up news.")

    return dict(action=action, qty=qty, price=price, value=value, confidence=conf,
                cash_after=cash_after, post_weight=post_weight, rationale=rationale,
                risks=risks[:3])


# ---------------------------------------------------------------- pipeline

def run_pipeline(item: dict, pf: dict, bars: dict[str, pd.DataFrame]) -> dict:
    """News item -> four agents -> trading proposal (or a hold)."""
    news = news_agent(item)
    t = news["focus"]
    if t is None:
        return dict(news_id=item["id"], ticker=None, news=news, market=None, risk=None,
                    decision=dict(action="HOLD", qty=0, price=0.0, value=0.0, confidence=0.5,
                                  cash_after=pf["cash"], post_weight=0.0,
                                  rationale="Macro headline with no single-stock exposure. "
                                            "No trade; the agents will keep monitoring.",
                                  risks=[]))
    market = market_agent(t, bars[t])
    risk = risk_agent(t, market["last"], pf, market)
    decision = decision_agent(news, market, risk)
    return dict(news_id=item["id"], ticker=t, news=news, market=market, risk=risk,
                decision=decision)
