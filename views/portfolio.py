import streamlit as st

from core import state
from ui import charts
from ui import components as ui
from ui.theme import C

ss = st.session_state
pf = state.portfolio()
curve = state.equity_curve()
risk = state.risk_profile(pf)

ui.show(ui.page_header(
    "Trading", "Portfolio",
    "Holdings, allocation and risk, as seen by the Portfolio & Risk Agent.",
    right=ui.pill("Paper account", color=C.accent, dot=False),
))

invested_share = pf["invested"] / pf["equity"]
ui.show(ui.kpi_grid([
    dict(label="Total equity", icon="wallet", value=ui.money_html(pf["equity"]),
         foot=f'{ui.delta(pf["day_pct"])}<span>{ui.money(pf["day_change"], sign=True)} today</span>',
         spark=curve.tail(60).tolist()),
    dict(label="Invested", icon="pie", color="#A48BFA", value=ui.money_html(pf["invested"]),
         foot=f"<span>{len(pf['positions'])} positions</span>",
         bottom=ui.meter(invested_share, "#A48BFA", 300)
         + f'<div class="meter-legend"><span>{invested_share:.0%} invested</span>'
         f'<span>{1 - invested_share:.0%} cash</span></div>'),
    dict(label="Cash", icon="cash", color=C.info, value=ui.money_html(pf["cash"]),
         foot="<span>Available for approved buys</span>",
         bottom=ui.meter(pf["cash"] / pf["equity"] / 0.5, C.info, 360)
         + '<div class="meter-legend"><span>Buffer 10%</span><span>Max 50%</span></div>'),
    dict(label="Unrealized P&L", icon="activity", color=C.up if pf["unrealized"] >= 0 else C.down,
         value=ui.money_html(pf["unrealized"], sign=True),
         foot=f'{ui.delta(pf["unrealized_pct"])}<span>on cost basis</span>',
         bars=curve.diff().tail(24).tolist()),
]))

c1, c2 = st.columns([1, 2.4], gap="medium")
with c1:
    with st.container(key="card-d2-alloc"):
        ui.show(ui.card_title("Allocation", "By position, including cash"))
        st.plotly_chart(charts.donut(pf), config=charts.CONFIG, theme=None, key="donut")
        ui.show(ui.donut_legend(pf))
with c2:
    with st.container(key="card-d3-holdings"):
        ui.show(ui.card_title("Holdings", f"{len(pf['positions'])} positions · "
                              f"{ui.money(pf['invested'], cents=False)} invested"))
        ui.show(ui.holdings_table(pf))

c3, c4 = st.columns([1, 2.4], gap="medium")
with c3:
    with st.container(key="card-d4-risk"):
        ui.show(ui.card_title("Risk overview", "From the Portfolio & Risk Agent",
                              right=ui.pill("Monitoring", live=True, color="#F5B94E")))
        ui.show(ui.risk_panel(risk, pf))
with c4:
    with st.container(key="card-d5-trades"):
        ui.show(ui.card_title("Trade history", f"{len(ss.trades)} trades in the simulated account"))
        ui.show(ui.trades_table(ss.trades))
