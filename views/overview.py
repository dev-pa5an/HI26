from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

from core import state
from ui import charts
from ui import components as ui
from ui.theme import C

ss = st.session_state
pf = state.portfolio()
pending = state.pending()
curve = state.equity_curve()


def market_status() -> str:
    ny = datetime.now(ZoneInfo("America/New_York"))
    minutes = ny.hour * 60 + ny.minute
    is_open = ny.weekday() < 5 and 9 * 60 + 30 <= minutes < 16 * 60
    status = ui.pill("Market open", live=True) if is_open else ui.pill("Market closed", color=C.text3)
    return status + ui.pill("Paper trading", color=C.accent, dot=False)


hour = datetime.now().hour
greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
ui.show(ui.page_header(
    "Overview", greeting,
    f"Your agents analyzed {len(ss.analyses)} headlines today. "
    f"{len(pending)} {'proposal is' if len(pending) == 1 else 'proposals are'} waiting for your review.",
    right=market_status(),
))

daily = curve.diff().tail(24).tolist()
n_buy = sum(p["action"] == "BUY" for p in pending)
cash_share = pf["cash"] / pf["equity"]
ui.show(ui.kpi_grid([
    dict(label="Portfolio value", icon="wallet", value=ui.money_html(pf["equity"]),
         foot=f'{ui.delta(pf["day_pct"])}<span>{ui.money(pf["day_change"], sign=True)} today</span>',
         spark=curve.tail(30).tolist(), spark_color=C.accent),
    dict(label="Unrealized P&L", icon="activity", color=C.up if pf["unrealized"] >= 0 else C.down,
         value=ui.money_html(pf["unrealized"], sign=True),
         foot=f'{ui.delta(pf["unrealized_pct"])}<span>on cost basis</span>', bars=daily),
    dict(label="Cash available", icon="cash", color=C.info, value=ui.money_html(pf["cash"]),
         foot=f"<span>{cash_share:.1%} of portfolio</span>",
         bottom=ui.meter(cash_share / 0.5, C.info, 400)
         + '<div class="meter-legend"><span>Cash buffer 10%</span><span>Invested '
         + f'{1 - cash_share:.0%}</span></div>'),
    dict(label="Awaiting review", icon="inbox", color=C.warn, value=str(len(pending)),
         foot=f"<span>{n_buy} buy · {len(pending) - n_buy} sell</span>",
         bottom='<div class="chips">' + "".join(ui.ticker(p["ticker"]) for p in pending)
         + "</div>"),
]))

left, right = st.columns([1.85, 1], gap="medium")
with left:
    with st.container(key="card-d2-perf"):
        rng = ss.get("perf_range", "3M")
        window = curve.tail({"1M": 22, "3M": 66, "6M": 128, "1Y": 252}[rng])
        change = window.iloc[-1] / window.iloc[0] - 1
        with st.container(horizontal=True, vertical_alignment="top"):
            ui.show(ui.card_title(
                "Portfolio performance",
                f'<span class="{ui.tone(change)}">{ui.pct(change)}</span> over the last {rng}'))
            st.segmented_control("Range", ["1M", "3M", "6M", "1Y"], default="3M", required=True,
                                 key="perf_range", label_visibility="collapsed")
        st.plotly_chart(charts.equity(window), config=charts.CONFIG, theme=None, key="perf_chart")

with right:
    with st.container(key="card-d3-agents"):
        latest = state.latest_analysis()
        when = ui.ago(latest["ran_at"]) if latest else "never"
        ui.show(ui.card_title("Agent activity", f"Latest run {when}",
                              right=ui.pill("4 online", live=True)))
        ui.show(ui.agent_timeline(latest))

c1, c2 = st.columns(2, gap="medium")
with c1:
    with st.container(key="card-d4-news"):
        ui.show(ui.card_title("Latest headlines", "Scored by the News & Sentiment Agent"))
        ui.show(ui.news_list(ss.news[:4]))
        st.page_link("views/news.py", label="Open news feed", icon=":material/arrow_forward:")
with c2:
    with st.container(key="card-d5-props"):
        ui.show(ui.card_title("Awaiting your review", "Every trade needs your approval"))
        ui.show(ui.proposal_list(pending[:4]))
        st.page_link("views/proposals.py", label="Review proposals", icon=":material/arrow_forward:")
