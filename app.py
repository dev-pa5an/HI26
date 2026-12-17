"""Multi-Agent AI Trading Assistant: dashboard entry point.

Run with:  streamlit run app.py
"""

import streamlit as st

from core import state
from ui import components as ui
from ui import theme

st.set_page_config(
    page_title="Trading Assistant",
    page_icon="assets/mark.svg",
    layout="wide",
    initial_sidebar_state="expanded",
)
theme.inject()
state.init()

st.logo("assets/logo.svg", size="large", icon_image="assets/mark.svg")

pages = {
    "": [
        st.Page("views/overview.py", title="Overview", icon=":material/space_dashboard:",
                default=True),
    ],
    "Analysis": [
        st.Page("views/news.py", title="News & Sentiment", icon=":material/newspaper:"),
        st.Page("views/markets.py", title="Markets", icon=":material/candlestick_chart:"),
    ],
    "Trading": [
        st.Page("views/proposals.py", title="Proposals", icon=":material/fact_check:"),
        st.Page("views/portfolio.py", title="Portfolio", icon=":material/account_balance_wallet:"),
    ],
}
page = st.navigation(pages)

with st.sidebar:
    ui.show(ui.sidebar_panel(state.portfolio(), len(state.pending())))

if flash := st.session_state.pop("flash", None):
    message, icon = flash
    st.toast(message, icon=icon)

page.run()
