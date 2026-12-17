"""Synthetic sample data for the dashboard.

Nothing here is real market data or real news. It exists so the dashboard can
be built and demoed before the agents and data feeds are connected. Replace
these functions with real sources (a market-data API, the News & Sentiment
Agent's output) and the views keep working.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Asset:
    ticker: str
    name: str
    sector: str
    start: float   # price at the start of the series
    drift: float   # annualised drift
    vol: float     # annualised volatility
    recent: float  # extra daily drift over the last sessions (the "news effect")
    color: str     # monogram colour in the UI


UNIVERSE: dict[str, Asset] = {
    a.ticker: a
    for a in (
        Asset("NVDA", "NVIDIA", "Semiconductors", 98.0, 0.36, 0.46, 0.011, "#7C8CFF"),
        Asset("AAPL", "Apple", "Consumer Tech", 196.0, 0.14, 0.24, 0.002, "#A3ABBD"),
        Asset("MSFT", "Microsoft", "Software", 388.0, 0.16, 0.22, 0.004, "#5AB0FF"),
        Asset("AMZN", "Amazon", "E-commerce & Cloud", 172.0, 0.18, 0.30, -0.001, "#F5B94E"),
        Asset("GOOGL", "Alphabet", "Internet", 158.0, 0.20, 0.28, 0.006, "#E879F9"),
        Asset("TSLA", "Tesla", "Automotive", 268.0, -0.05, 0.56, -0.016, "#FB923C"),
        Asset("JPM", "JPMorgan Chase", "Banking", 206.0, 0.15, 0.21, 0.005, "#36CFC9"),
        Asset("XOM", "Exxon Mobil", "Energy", 118.0, 0.02, 0.24, -0.006, "#C08BFA"),
    )
}

HISTORY_DAYS = 320
RECENT_DAYS = 4

# Picks a realistic-looking random path for each ticker.
SEED_OFFSET = {"AAPL": 4, "MSFT": 1, "AMZN": 1, "TSLA": 1, "JPM": 1, "XOM": 5}

STARTING_CASH = 42_350.00

# ticker: (shares, bought this many sessions ago)
STARTING_HOLDINGS: dict[str, tuple[int, int]] = {
    "NVDA": (140, 210),
    "AAPL": (85, 250),
    "MSFT": (48, 180),
    "AMZN": (70, 140),
    "TSLA": (45, 90),
    "JPM": (55, 120),
}

NEWS: list[dict] = [
    dict(
        id="N-301", minutes_ago=14, source="Market Desk",
        headline="Chipmakers rally as cloud providers lift 2027 AI infrastructure budgets",
        summary="Several large cloud providers signalled higher data-center spending next year, "
                "with AI accelerators named as the top priority. Analysts expect order visibility "
                "to improve into the first half.",
        tickers=["NVDA", "MSFT", "AMZN"], score=0.78, impact=0.86,
    ),
    dict(
        id="N-300", minutes_ago=41, source="Autos Wire",
        headline="EV price cuts deepen in Europe as competition intensifies",
        summary="A new round of discounts across European EV markets is pressuring margins. "
                "Dealers report slower order intake heading into the year-end quarter.",
        tickers=["TSLA"], score=-0.66, impact=0.72,
    ),
    dict(
        id="N-299", minutes_ago=73, source="Financials Brief",
        headline="Banks climb after regulators signal softer capital rules",
        summary="Draft guidance points to lower capital buffers than first proposed, which could "
                "free up room for buybacks and lending growth at the largest lenders.",
        tickers=["JPM"], score=0.57, impact=0.61,
    ),
    dict(
        id="N-298", minutes_ago=118, source="Tech Wire",
        headline="Cloud backlogs expand on enterprise AI contracts",
        summary="Multi-year enterprise agreements lifted reported cloud backlogs, giving investors "
                "more visibility on revenue growth through next year.",
        tickers=["GOOGL"], score=0.62, impact=0.58,
    ),
    dict(
        id="N-297", minutes_ago=164, source="Macro Brief",
        headline="Treasury yields edge higher ahead of next week's Fed decision",
        summary="Ten-year yields rose for a third session as traders trimmed bets on further rate "
                "cuts. Rate-sensitive sectors lagged in early trading.",
        tickers=[], score=-0.14, impact=0.52,
    ),
    dict(
        id="N-296", minutes_ago=212, source="Supply Chain Watch",
        headline="Supplier checks point to steady holiday smartphone demand",
        summary="Component orders for the holiday quarter are tracking in line with expectations, "
                "easing concerns about a sharper consumer slowdown.",
        tickers=["AAPL"], score=0.28, impact=0.41,
    ),
    dict(
        id="N-295", minutes_ago=265, source="Energy Wire",
        headline="Oil slips as U.S. inventories build more than expected",
        summary="Crude fell after weekly data showed a larger-than-forecast inventory build, "
                "weighing on integrated energy producers.",
        tickers=["XOM"], score=-0.44, impact=0.39,
    ),
    dict(
        id="N-294", minutes_ago=331, source="Retail Pulse",
        headline="Holiday retail volumes cool after a strong opening weekend",
        summary="Card-spending trackers show a modest slowdown after record opening-weekend sales, "
                "in line with seasonal patterns.",
        tickers=["AMZN"], score=-0.08, impact=0.33,
    ),
]

# News the agents have already processed when the app starts, oldest first.
# Each produces one pending proposal so the review queue is not empty.
SEEDED_ANALYSES = ["N-299", "N-300", "N-301"]


def _seed(ticker: str) -> int:
    return sum(ord(c) * (i + 3) for i, c in enumerate(ticker)) * 7919


@lru_cache(maxsize=64)
def _history(ticker: str, end: str) -> pd.DataFrame:
    a = UNIVERSE[ticker]
    rng = np.random.default_rng(_seed(ticker) + SEED_OFFSET.get(ticker, 0))
    n = HISTORY_DAYS
    dates = pd.bdate_range(end=pd.Timestamp(end), periods=n)
    dt = 1 / 252
    daily_sigma = a.vol * np.sqrt(dt)

    rets = (a.drift - 0.5 * a.vol**2) * dt + daily_sigma * rng.standard_normal(n)
    rets[-RECENT_DAYS:] += a.recent
    close = a.start * np.exp(np.cumsum(rets))

    prev = np.concatenate([[a.start], close[:-1]])
    open_ = prev * (1 + rng.normal(0, daily_sigma * 0.3, n))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, daily_sigma * 0.45, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, daily_sigma * 0.45, n)))
    volume = (4e9 / a.start) * np.exp(rng.normal(0, 0.3, n)) * (1 + 6 * np.abs(rets))

    frame = pd.DataFrame(
        {"Open": open_, "High": high, "Low": low, "Close": close, "Volume": volume.round()},
        index=dates,
    )
    return frame.rename_axis("Date")


def price_history(ticker: str, end: str) -> pd.DataFrame:
    """Daily OHLCV bars for `ticker`, ending on the business day `end` (YYYY-MM-DD)."""
    return _history(ticker, end).copy()
