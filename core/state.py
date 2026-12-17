"""The simulated account: cash, holdings, proposals and trades.

Everything lives in `st.session_state`, so each browser session gets its own
paper-trading account that resets when the page is reloaded.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

from core import agents
from core import sample_data as sd


# ------------------------------------------------------------------ prices

def _end_day() -> str:
    return pd.Timestamp.today().normalize().strftime("%Y-%m-%d")


@st.cache_data(show_spinner=False)
def _all_bars(end: str) -> dict[str, pd.DataFrame]:
    return {t: sd.price_history(t, end) for t in sd.UNIVERSE}


def bars() -> dict[str, pd.DataFrame]:
    return _all_bars(_end_day())


def last_price(ticker: str) -> float:
    return float(bars()[ticker]["Close"].iloc[-1])


# ------------------------------------------------------------------ setup

def init() -> None:
    ss = st.session_state
    if ss.get("ready"):
        return

    b = bars()
    ss.cash = sd.STARTING_CASH
    ss.holdings = {}
    ss.trades = []
    for i, (t, (qty, sessions_ago)) in enumerate(sd.STARTING_HOLDINGS.items()):
        df = b[t]
        price = round(float(df["Close"].iloc[-sessions_ago]), 2)
        ss.holdings[t] = {"qty": qty, "avg_cost": price}
        when = df.index[-sessions_ago].to_pydatetime().replace(hour=10, minute=12 + i * 7)
        ss.trades.append(dict(id=f"T-{2000 + i}", time=when, ticker=t, side="BUY", qty=qty,
                              price=price, source="Opening position", proposal=None))

    ss.trades.sort(key=lambda t: t["time"], reverse=True)

    now = datetime.now()
    ss.news = [dict(n, published=now - timedelta(minutes=n["minutes_ago"])) for n in sd.NEWS]
    ss.analyses = {}
    ss.proposals = []
    ss.next_pid = 1040
    ss.next_tid = 2100
    for nid in sd.SEEDED_ANALYSES:
        res = run_analysis(nid, ran_at=news_by_id(nid)["published"] + timedelta(minutes=2))
        add_proposal(res, created=res["ran_at"])
    ss.ready = True


# ---------------------------------------------------------------- portfolio

def portfolio() -> dict:
    ss = st.session_state
    b = bars()
    positions = {}
    for t, h in ss.holdings.items():
        a = sd.UNIVERSE[t]
        close = b[t]["Close"]
        price, prev = float(close.iloc[-1]), float(close.iloc[-2])
        value = h["qty"] * price
        cost = h["qty"] * h["avg_cost"]
        positions[t] = dict(
            ticker=t, name=a.name, sector=a.sector, color=a.color,
            qty=h["qty"], avg_cost=h["avg_cost"], price=price, prev=prev,
            value=value, cost=cost, pnl=value - cost, pnl_pct=value / cost - 1 if cost else 0.0,
            day_change=h["qty"] * (price - prev), day_pct=price / prev - 1,
            spark=close.tail(30).tolist(),
        )
    positions = dict(sorted(positions.items(), key=lambda kv: -kv[1]["value"]))
    invested = sum(p["value"] for p in positions.values())
    cost = sum(p["cost"] for p in positions.values())
    equity = invested + ss.cash
    sectors: dict[str, float] = {}
    for p in positions.values():
        p["weight"] = p["value"] / equity
        sectors[p["sector"]] = sectors.get(p["sector"], 0.0) + p["value"]
    day_change = sum(p["day_change"] for p in positions.values())
    return dict(
        cash=ss.cash, invested=invested, equity=equity, positions=positions,
        sectors=dict(sorted(sectors.items(), key=lambda kv: -kv[1])),
        day_change=day_change, day_pct=day_change / (equity - day_change),
        unrealized=invested - cost, unrealized_pct=(invested / cost - 1) if cost else 0.0,
    )


def equity_curve() -> pd.Series:
    """Value of today's holdings plus cash over the price history."""
    b = bars()
    total = None
    for t, h in st.session_state.holdings.items():
        series = b[t]["Close"] * h["qty"]
        total = series if total is None else total.add(series, fill_value=0)
    if total is None:
        total = pd.Series(0.0, index=next(iter(b.values())).index)
    return total + st.session_state.cash


def risk_profile(pf: dict) -> dict:
    curve = equity_curve()
    rets = curve.pct_change().dropna().tail(60)
    vol = float(rets.std() * math.sqrt(252))
    drawdown = float((curve / curve.cummax() - 1).tail(126).min())
    top = max((p["weight"] for p in pf["positions"].values()), default=0.0)
    top_sector = max(pf["sectors"].values(), default=0.0) / pf["equity"]
    cash_share = pf["cash"] / pf["equity"]
    score = 100 * (0.45 * min(1, vol / 0.45) + 0.3 * min(1, top / 0.3)
                   + 0.25 * min(1, top_sector / 0.5))
    level = "Low" if score < 35 else "Moderate" if score < 65 else "Elevated"
    return dict(score=score, level=level, vol=vol, drawdown=drawdown, top=top,
                top_sector=top_sector, cash_share=cash_share)


# ----------------------------------------------------------------- news

def news_by_id(nid: str) -> dict:
    return next(n for n in st.session_state.news if n["id"] == nid)


def run_analysis(nid: str, ran_at: datetime | None = None) -> dict:
    res = agents.run_pipeline(news_by_id(nid), portfolio(), bars())
    res["ran_at"] = ran_at or datetime.now()
    res["proposal_id"] = None
    st.session_state.analyses[nid] = res
    st.session_state.last_run = max(st.session_state.get("last_run", res["ran_at"]), res["ran_at"])
    return res


def latest_analysis() -> dict | None:
    done = list(st.session_state.analyses.values())
    return max(done, key=lambda r: r["ran_at"]) if done else None


# ------------------------------------------------------------- proposals

def add_proposal(res: dict, created: datetime | None = None) -> str | None:
    d = res["decision"]
    if d["action"] == "HOLD" or res.get("proposal_id"):
        return res.get("proposal_id")
    ss = st.session_state
    pid = f"P-{ss.next_pid}"
    ss.next_pid += 1
    t = res["ticker"]
    ss.proposals.insert(0, dict(
        id=pid, news_id=res["news_id"], headline=news_by_id(res["news_id"])["headline"],
        ticker=t, name=sd.UNIVERSE[t].name, action=d["action"], qty=d["qty"], price=d["price"],
        value=d["value"], confidence=d["confidence"], rationale=d["rationale"], risks=d["risks"],
        weight_before=res["risk"]["weight"], post_weight=d["post_weight"],
        cash_after=d["cash_after"], risk_level=res["risk"]["level"],
        signals=[
            ("news", f"{res['news']['label']} {res['news']['score']:+.2f}"),
            ("market", f"{res['market']['trend']} · RSI {res['market']['rsi']:.0f}"),
            ("risk", f"{res['risk']['level']} risk"),
            ("decision", f"{d['action']} · {d['confidence']:.0%}"),
        ],
        status="pending", created=created or datetime.now(), decided=None,
    ))
    res["proposal_id"] = pid
    return pid


def proposal(pid: str) -> dict:
    return next(p for p in st.session_state.proposals if p["id"] == pid)


def pending() -> list[dict]:
    return [p for p in st.session_state.proposals if p["status"] == "pending"]


def approve(pid: str) -> tuple[bool, str]:
    ss = st.session_state
    p = proposal(pid)
    t, qty = p["ticker"], p["qty"]
    price = last_price(t)
    value = qty * price
    h = ss.holdings.get(t)

    if p["action"] == "BUY":
        if value > ss.cash:
            return False, f"Not enough cash to buy {qty} {t}."
        held = h["qty"] if h else 0
        cost = h["qty"] * h["avg_cost"] if h else 0.0
        ss.holdings[t] = {"qty": held + qty, "avg_cost": round((cost + value) / (held + qty), 2)}
        ss.cash -= value
        verb = "Bought"
    else:
        if not h or h["qty"] < qty:
            return False, f"Only {h['qty'] if h else 0} {t} shares to sell."
        h["qty"] -= qty
        if h["qty"] == 0:
            del ss.holdings[t]
        ss.cash += value
        verb = "Sold"

    ss.trades.insert(0, dict(id=f"T-{ss.next_tid}", time=datetime.now(), ticker=t,
                             side=p["action"], qty=qty, price=price, source="Agent proposal",
                             proposal=pid))
    ss.next_tid += 1
    p["status"], p["decided"] = "approved", datetime.now()
    return True, f"{verb} {qty} {t} at ${price:,.2f}"


def reject(pid: str) -> None:
    p = proposal(pid)
    p["status"], p["decided"] = "rejected", datetime.now()
