"""Plotly figures styled to match the dashboard."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from ui.theme import C, rgba

CONFIG = {"displayModeBar": False, "scrollZoom": False, "responsive": True}
FONT = "Inter, -apple-system, BlinkMacSystemFont, sans-serif"


def _style(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=4, r=4, t=10, b=4),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=12, color=C.text3),
        hoverlabel=dict(bgcolor=C.surface3, bordercolor=C.line_strong,
                        font=dict(family=FONT, size=12, color=C.text)),
        showlegend=False,
        hovermode="x",
        dragmode=False,
    )
    fig.update_xaxes(showgrid=False, zeroline=False, showline=False, ticks="",
                     tickfont=dict(color=C.text3, size=11), showspikes=True, spikemode="across",
                     spikesnap="cursor", spikethickness=1, spikedash="dot",
                     spikecolor="rgba(148,163,196,0.4)")
    fig.update_yaxes(showgrid=True, gridcolor="rgba(148,163,196,0.07)", zeroline=False,
                     showline=False, ticks="", side="right", automargin=True,
                     tickfont=dict(color=C.text3, size=11))
    return fig


def equity(curve: pd.Series, color: str = C.accent) -> go.Figure:
    lo, hi = float(curve.min()), float(curve.max())
    pad = (hi - lo) * 0.14 or hi * 0.01
    base = lo - pad
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=curve.index, y=np.full(len(curve), base), mode="lines",
                             line=dict(width=0), hoverinfo="skip"))
    fig.add_trace(go.Scatter(
        x=curve.index, y=curve.values, mode="lines", fill="tonexty",
        line=dict(color=color, width=2.2, shape="spline", smoothing=0.4),
        fillgradient=dict(type="vertical", colorscale=[[0, rgba(color, 0)], [1, rgba(color, 0.26)]]),
        hovertemplate="%{x|%b %d, %Y}<br><b>$%{y:,.2f}</b><extra></extra>",
    ))
    _style(fig, 300)
    fig.update_yaxes(range=[base, hi + pad * 0.5], tickprefix="$", tickformat=",.0f")
    fig.update_xaxes(tickformat="%b %d")
    return fig


def candles(bars: pd.DataFrame, sma20: pd.Series, sma50: pd.Series) -> go.Figure:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.78, 0.22],
                        vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(
        x=bars.index, open=bars["Open"], high=bars["High"], low=bars["Low"], close=bars["Close"],
        increasing=dict(line=dict(color=C.up, width=1), fillcolor=C.up),
        decreasing=dict(line=dict(color=C.down, width=1), fillcolor=C.down),
        whiskerwidth=0.3, name="Price",
    ), row=1, col=1)
    for series, color, name in ((sma20, "#8B93FF", "SMA 20"), (sma50, C.warn, "SMA 50")):
        fig.add_trace(go.Scatter(x=series.index, y=series.values, mode="lines", name=name,
                                 line=dict(color=color, width=1.5),
                                 hovertemplate=f"{name} $%{{y:,.2f}}<extra></extra>"), row=1, col=1)
    up = (bars["Close"] >= bars["Open"]).to_numpy()
    fig.add_trace(go.Bar(x=bars.index, y=bars["Volume"], name="Volume",
                         marker=dict(color=np.where(up, rgba(C.up, 0.4), rgba(C.down, 0.4)),
                                     line=dict(width=0)),
                         hovertemplate="Volume %{y:.3s}<extra></extra>"), row=2, col=1)
    _style(fig, 440)
    fig.update_layout(hovermode="x unified", bargap=0.25)
    fig.update_xaxes(rangeslider_visible=False, rangebreaks=[dict(bounds=["sat", "mon"])])
    fig.update_yaxes(tickprefix="$", tickformat=",.0f", row=1, col=1)
    fig.update_yaxes(showgrid=False, showticklabels=False, row=2, col=1)
    return fig


def donut(pf: dict) -> go.Figure:
    labels = [p["ticker"] for p in pf["positions"].values()] + ["Cash"]
    values = [p["value"] for p in pf["positions"].values()] + [pf["cash"]]
    colors = [p["color"] for p in pf["positions"].values()] + ["#3A4256"]
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.74, sort=False, direction="clockwise", rotation=90,
        marker=dict(colors=colors, line=dict(color=C.surface, width=3)), textinfo="none",
        hovertemplate="<b>%{label}</b><br>$%{value:,.0f} · %{percent}<extra></extra>",
    ))
    total = pf["equity"]
    fig.add_annotation(text="Total equity", showarrow=False, x=0.5, y=0.58, xref="paper",
                       yref="paper", font=dict(size=12, color=C.text3))
    fig.add_annotation(text=f"<b>${total / 1000:,.1f}k</b>", showarrow=False, x=0.5, y=0.45,
                       xref="paper", yref="paper", font=dict(size=24, color=C.text))
    _style(fig, 250)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), hovermode="closest")
    return fig


def sentiment_by_ticker(news: list[dict]) -> go.Figure:
    scores: dict[str, list[float]] = {}
    for n in news:
        for t in n["tickers"] or ["Macro"]:
            scores.setdefault(t, []).append(n["score"])
    rows = sorted(((t, sum(v) / len(v)) for t, v in scores.items()), key=lambda r: r[1])
    names = [r[0] for r in rows]
    vals = [r[1] for r in rows]
    colors = [C.up if v >= 0.2 else C.down if v <= -0.2 else C.text3 for v in vals]
    fig = go.Figure(go.Bar(
        x=vals, y=names, orientation="h", marker=dict(color=colors, line=dict(width=0),
                                                      cornerradius=4),
        hovertemplate="<b>%{y}</b> average sentiment %{x:+.2f}<extra></extra>",
    ))
    _style(fig, 230)
    fig.update_layout(hovermode="closest", bargap=0.45)
    fig.update_xaxes(range=[-1, 1], showgrid=True, gridcolor="rgba(148,163,196,0.07)",
                     zeroline=True, zerolinecolor="rgba(148,163,196,0.3)", zerolinewidth=1,
                     showspikes=False, tickformat="+.1f", dtick=0.5)
    fig.update_yaxes(showgrid=False, side="left", tickfont=dict(family="JetBrains Mono, monospace",
                                                                color=C.text2, size=11))
    return fig
