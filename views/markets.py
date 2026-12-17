import streamlit as st

from core import agents, state
from core.sample_data import UNIVERSE
from ui import charts
from ui import components as ui

ss = st.session_state
all_bars = state.bars()

ui.show(ui.page_header(
    "Analysis", "Markets",
    "Price action and technical signals, read by the Market Analysis Agent.",
    right=ui.pill("Sample prices", color="#F5B94E"),
))

ticker = st.segmented_control("Ticker", list(UNIVERSE), default="NVDA", required=True,
                              key="mkt_ticker", label_visibility="collapsed")
bars = all_bars[ticker]
m = agents.market_agent(ticker, bars)

left, right = st.columns([2.1, 1], gap="medium")
with left:
    with st.container(key="card-d1-chart"):
        rng = ss.get("mkt_range", "6M")
        n = {"1M": 22, "3M": 66, "6M": 128, "1Y": 252}[rng]
        close = bars["Close"]
        with st.container(horizontal=True, vertical_alignment="top"):
            ui.show(ui.quote_header(ticker, m))
            st.segmented_control("Range", ["1M", "3M", "6M", "1Y"], default="6M", required=True,
                                 key="mkt_range", label_visibility="collapsed")
        st.plotly_chart(
            charts.candles(bars.tail(n), close.rolling(20).mean().tail(n),
                           close.rolling(50).mean().tail(n)),
            config=charts.CONFIG, theme=None, key="candles")

with right:
    with st.container(key="card-d2-agent"):
        ui.show(ui.card_title("Technical read", "Market Analysis Agent · " + ticker,
                              right=ui.pill("Ready", live=True, color="#36CFC9")))
        ui.show(ui.indicators(m))
        related = [x for x in ss.news if ticker in x["tickers"]]
        if related:
            top = related[0]
            note = (f"<b>{m['trend']}</b>, RSI {m['rsi']:.0f}. Latest headline "
                    f"{ui.sentiment_badge(top['score'])}<br>“{ui.esc(top['headline'])}”")
        else:
            note = f"<b>{m['trend']}</b>, RSI {m['rsi']:.0f}. No headlines for {ticker} today."
        ui.show(ui.agent_note(note))

with st.container(key="card-d3-watch"):
    ui.show(ui.card_title("Watchlist", "Last close and 30-day trend"))
    rows = []
    for t, a in UNIVERSE.items():
        c = all_bars[t]["Close"]
        rows.append(dict(ticker=t, name=a.name, price=float(c.iloc[-1]),
                         chg=float(c.iloc[-1] / c.iloc[-2] - 1), spark=c.tail(30).tolist()))
    half = (len(rows) + 1) // 2
    w1, w2 = st.columns(2, gap="large")
    ui.show(ui.watchlist(rows[:half], ticker), w1)
    ui.show(ui.watchlist(rows[half:], ticker), w2)
