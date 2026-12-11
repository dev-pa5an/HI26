import time

import streamlit as st

from core import state
from core.agents import AGENTS, sentiment_label
from ui import charts
from ui import components as ui

ss = st.session_state

STEP_SECONDS = 0.9


@st.dialog("Agent analysis", width="large")
def analysis_dialog(news_id: str) -> None:
    item = state.news_by_id(news_id)
    res = ss.analyses.get(news_id)
    animate = res is None
    if animate:
        res = state.run_analysis(news_id)

    ui.show(f'<div class="dlg-news"><div class="meta">{ui.esc(item["source"])} · '
            f'{ui.ago(item["published"])} {ui.tickers(item["tickers"])}</div>'
            f'<div class="title">{ui.esc(item["headline"])}</div></div>')
    pipe = st.empty()
    cols = st.columns(2, gap="small")
    slots = [cols[i % 2].empty() for i in range(len(AGENTS))]

    if animate:
        states = ["pending"] * len(AGENTS)
        for i, slot in enumerate(slots):
            ui.show(ui.finding_placeholder(AGENTS[i], running=False), slot)
        for i, a in enumerate(AGENTS):
            states[i] = "active"
            ui.show(ui.pipeline(states, just_done=i - 1 if i else None), pipe)
            ui.show(ui.finding_placeholder(a, running=True), slots[i])
            time.sleep(STEP_SECONDS)
            states[i] = "done"
            ui.show(ui.finding(a.key, res), slots[i])
        ui.show(ui.pipeline(states, just_done=len(AGENTS) - 1), pipe)
    else:
        ui.show(ui.pipeline(["done"] * len(AGENTS)), pipe)
        for a, slot in zip(AGENTS, slots):
            ui.show(ui.finding(a.key, res), slot)

    d = res["decision"]
    if d["action"] == "HOLD":
        st.info("No trade proposed. The agents will keep monitoring this story.",
                icon=":material/visibility:")
        return
    if res.get("proposal_id"):
        p = state.proposal(res["proposal_id"])
        st.success(f"Proposal {p['id']} is {p['status']}.", icon=":material/task_alt:")
        if st.button("Open proposals", icon=":material/arrow_forward:", width="stretch"):
            st.switch_page("views/proposals.py")
        return
    with st.container(horizontal=True, horizontal_alignment="right"):
        if st.button("Dismiss"):
            st.rerun()
        if st.button(f"Send {d['action'].lower()} proposal to review", type="primary",
                     icon=":material/send:"):
            pid = state.add_proposal(res)
            ss.flash = (f"{pid} added to your review queue", ":material/inbox:")
            st.switch_page("views/proposals.py")


news = ss.news
ui.show(ui.page_header(
    "Analysis", "News & Sentiment",
    "Headlines scored by the News & Sentiment Agent. Run the full agent pipeline on any story "
    "to draft a trade proposal.",
    right=ui.pill("Sample feed", color="#F5B94E"),
))

c1, c2 = st.columns([1, 1.5], gap="medium")
with c1:
    with st.container(key="card-d1-mix"):
        ui.show(ui.sentiment_mix(news))
with c2:
    with st.container(key="card-d2-tickers"):
        ui.show(ui.card_title("Sentiment by ticker", "Average score across today's headlines"))
        st.plotly_chart(charts.sentiment_by_ticker(news), config=charts.CONFIG, theme=None,
                        key="sent_chart")

st.space("small")
choice = st.segmented_control("Filter", ["All", "Bullish", "Neutral", "Bearish"], default="All",
                              required=True, key="news_filter", label_visibility="collapsed")
shown = [n for n in news if choice == "All" or sentiment_label(n["score"]) == choice]

for n in shown:
    analyzed = n["id"] in ss.analyses
    with st.container(key=f"card-news-{ui.sentiment_class(n['score'])}-{n['id']}"):
        ui.show(ui.news_card(n, analyzed))
        with st.container(horizontal=True, vertical_alignment="center"):
            ui.show(ui.news_foot(n))
            if st.button("View analysis" if analyzed else "Run agents", key=f"run-{n['id']}",
                         type="secondary" if analyzed else "primary",
                         icon=":material/insights:" if analyzed else ":material/auto_awesome:"):
                analysis_dialog(n["id"])
