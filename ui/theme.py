"""Colours shared by the CSS, the HTML components and the Plotly charts."""

from __future__ import annotations

from pathlib import Path

import streamlit as st


class C:
    bg = "#0A0D14"
    surface = "#0F131C"
    surface2 = "#141924"
    surface3 = "#1A2030"
    line = "rgba(148,163,196,0.10)"
    line_strong = "rgba(148,163,196,0.22)"
    text = "#E6E9F0"
    text2 = "#A3ABBD"
    text3 = "#6B7488"
    accent = "#7C8CFF"
    up = "#2FD49F"
    down = "#F26D7D"
    warn = "#F5B94E"
    info = "#5AB0FF"


def rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


_CSS = Path(__file__).with_name("styles.css")


def inject() -> None:
    st.markdown(f"<style>{_CSS.read_text()}</style>", unsafe_allow_html=True)
