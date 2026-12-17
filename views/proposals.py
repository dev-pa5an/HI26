import streamlit as st

from core import state
from ui import components as ui

ss = st.session_state


@st.dialog("Confirm simulated trade")
def confirm_dialog(pid: str) -> None:
    p = state.proposal(pid)
    ui.show(ui.confirm_summary(p, ss.cash))
    with st.container(horizontal=True, horizontal_alignment="right"):
        if st.button("Cancel"):
            st.rerun()
        if st.button("Execute trade", type="primary", icon=":material/check:"):
            ok, message = state.approve(pid)
            ss.flash = (message, ":material/check_circle:" if ok else ":material/error:")
            st.rerun()


ui.show(ui.page_header(
    "Trading", "Proposals",
    "The Trading Decision Agent drafts these from the other agents' findings. Nothing executes "
    "until you approve it.",
))

counts = {
    "Pending": len(state.pending()),
    "Approved": sum(p["status"] == "approved" for p in ss.proposals),
    "Rejected": sum(p["status"] == "rejected" for p in ss.proposals),
    "All": len(ss.proposals),
}
view = st.segmented_control("Status", list(counts), default="Pending", required=True,
                            format_func=lambda s: f"{s}  {counts[s]}", key="prop_view",
                            label_visibility="collapsed")
items = [p for p in ss.proposals if view == "All" or p["status"] == view.lower()]

if not items:
    ui.show(ui.empty(
        "Nothing here yet",
        "Run the agents on a headline to draft a proposal." if view == "Pending"
        else f"No {view.lower()} proposals.",
    ))
    st.page_link("views/news.py", label="Go to News & Sentiment", icon=":material/arrow_forward:")

for p in items:
    with st.container(key=f"card-prop-{p['id']}"):
        ui.show(ui.proposal_card(p))
        if p["status"] == "pending":
            with st.container(horizontal=True, horizontal_alignment="right"):
                if st.button("Reject", key=f"reject-{p['id']}", icon=":material/close:"):
                    state.reject(p["id"])
                    ss.flash = (f"{p['id']} rejected", ":material/block:")
                    st.rerun()
                if st.button("Approve trade", key=f"approve-{p['id']}", type="primary",
                             icon=":material/check:"):
                    confirm_dialog(p["id"])
