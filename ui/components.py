"""HTML building blocks, rendered with `st.html`. Styling lives in styles.css."""

from __future__ import annotations

import hashlib
import html
import math
from datetime import datetime

import streamlit as st

from core.agents import AGENT, AGENTS, Agent, sentiment_label
from core.sample_data import UNIVERSE
from ui.theme import C


def show(markup: str, where=None) -> None:
    """Render component HTML. Markdown keeps inline SVG, which `st.html` strips."""
    (where or st).markdown(markup, unsafe_allow_html=True, width="stretch")

# ------------------------------------------------------------- formatting


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def money(x: float, cents: bool = True, sign: bool = False) -> str:
    body = f"{abs(x):,.2f}" if cents else f"{abs(x):,.0f}"
    if sign:
        return f"{'+' if x >= 0 else '−'}${body}"
    return f"{'−' if x < 0 else ''}${body}"


def money_html(x: float, sign: bool = False) -> str:
    """Money with the cents de-emphasised, for headline numbers."""
    whole, _, cents = money(x, sign=sign).rpartition(".")
    return f'{whole}<span class="dim">.{cents}</span>'


def pct(x: float, sign: bool = True, digits: int = 2) -> str:
    if sign:
        return f"{'+' if x >= 0 else '−'}{abs(x) * 100:.{digits}f}%"
    return f"{x * 100:.{digits}f}%"


def tone(x: float) -> str:
    return "up" if x > 0 else "down" if x < 0 else "flat"


def delta(x: float, text: str | None = None, digits: int = 2) -> str:
    return f'<span class="delta {tone(x)}">{text or pct(x, digits=digits)}</span>'


def ago(ts: datetime, now: datetime | None = None) -> str:
    mins = int(max(0, ((now or datetime.now()) - ts).total_seconds()) // 60)
    if mins < 1:
        return "just now"
    if mins < 60:
        return f"{mins} min ago"
    if mins < 60 * 24:
        return f"{mins // 60} h ago"
    return f"{mins // (60 * 24)} d ago"


# ------------------------------------------------------------------ icons

ICONS = {
    "news": '<path d="M15 18h-5"/><path d="M18 14h-8"/><path d="M4 22h16a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v16a2 2 0 0 1-4 0v-9a2 2 0 0 1 2-2h2"/><rect width="8" height="4" x="10" y="6" rx="1"/>',
    "chart": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "spark": '<path d="M9.94 15.5A2 2 0 0 0 8.5 14.06l-6.13-1.58a.5.5 0 0 1 0-.96L8.5 9.94A2 2 0 0 0 9.94 8.5l1.58-6.13a.5.5 0 0 1 .96 0L14.06 8.5A2 2 0 0 0 15.5 9.94l6.13 1.58a.5.5 0 0 1 0 .96L15.5 14.06a2 2 0 0 0-1.44 1.44l-1.58 6.13a.5.5 0 0 1-.96 0z"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "wallet": '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
    "activity": '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    "cash": '<rect width="20" height="12" x="2" y="6" rx="2"/><circle cx="12" cy="12" r="2"/><path d="M6 12h.01M18 12h.01"/>',
    "inbox": '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
    "alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "pie": '<path d="M21.21 15.89A10 10 0 1 1 8 2.83"/><path d="M22 12A10 10 0 0 0 12 2v10z"/>',
}


def icon(name: str, size: int = 16, stroke: float = 1.8) -> str:
    return (f'<svg class="ic" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="{stroke}" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


# ------------------------------------------------------------- mini charts


def _uid(*parts) -> str:
    return hashlib.md5(repr(parts).encode()).hexdigest()[:10]


def sparkline(values, color: str, width: int = 300, height: int = 46, fill: bool = True,
              delay: int = 0, cls: str = "spark") -> str:
    vals = [float(v) for v in values]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1.0
    pad = 4
    step = width / (len(vals) - 1)
    pts = [(i * step, pad + (height - 2 * pad) * (1 - (v - lo) / span)) for i, v in enumerate(vals)]
    line = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    length = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) * 1.05 + 2
    gid = "g" + _uid(vals, color, width, height)
    area = ""
    if fill:
        area = (f'<path class="spark-area" d="{line} L{width},{height} L0,{height} Z" '
                f'fill="url(#{gid})" style="animation-delay:{delay + 350}ms"/>')
    return (f'<svg class="{cls}" viewBox="0 0 {width} {height}" preserveAspectRatio="none" '
            f'aria-hidden="true"><defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{color}" stop-opacity="0.30"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
            f'{area}<path class="spark-line" d="{line}" stroke="{color}" '
            f'style="stroke-dasharray:{length:.0f};stroke-dashoffset:{length:.0f};'
            f'animation-delay:{delay}ms"/></svg>')


def minibars(values, width: int = 300, height: int = 46, delay: int = 0) -> str:
    vals = [float(v) for v in values]
    peak = max((abs(v) for v in vals), default=1.0) or 1.0
    gap = 3
    bw = (width - gap * (len(vals) - 1)) / len(vals)
    rects = []
    for i, v in enumerate(vals):
        h = max(2.0, (height - 8) * abs(v) / peak)
        color = C.up if v >= 0 else C.down
        rects.append(f'<rect x="{i * (bw + gap):.1f}" y="{height - h:.1f}" width="{bw:.1f}" '
                     f'height="{h:.1f}" rx="1.5" fill="{color}" '
                     f'style="animation-delay:{delay + i * 16}ms"/>')
    return (f'<svg class="spark bars" viewBox="0 0 {width} {height}" preserveAspectRatio="none" '
            f'aria-hidden="true">{"".join(rects)}</svg>')


def meter(frac: float, color: str = "var(--accent)", delay: int = 0) -> str:
    w = max(0.0, min(1.0, frac)) * 100
    return f'<div class="meter"><i style="width:{w:.1f}%;--c:{color};--d:{delay}ms"></i></div>'


def ring(frac: float, label: str, color: str = C.accent, size: str = "", delay: int = 150) -> str:
    p = max(0.0, min(1.0, frac)) * 100
    style = f'style="--p:{p:.1f};--c:{color};--d:{delay}ms"'
    if size:
        return (f'<div class="ring {size}" {style}><div><b>{p:.0f}</b>'
                f'<span>{esc(label)}</span></div></div>')
    return (f'<div class="ring-wrap"><div class="ring" {style}><div><b>{p:.0f}%</b></div></div>'
            f'<span class="ring-cap">{esc(label)}</span></div>')


# --------------------------------------------------------------- small bits


def sentiment_class(score: float) -> str:
    return {"Bullish": "bull", "Bearish": "bear", "Neutral": "neutral"}[sentiment_label(score)]


def sentiment_badge(score: float) -> str:
    return (f'<span class="badge {sentiment_class(score)}">{sentiment_label(score)} '
            f'<span class="num">{score:+.2f}</span></span>')


def sentiment_color(score: float) -> str:
    return {"bull": C.up, "bear": C.down, "neutral": C.text3}[sentiment_class(score)]


def ticker(t: str, muted: bool = False) -> str:
    return f'<span class="tk{" muted" if muted else ""}">{esc(t)}</span>'


def tickers(ts: list[str]) -> str:
    return "".join(ticker(t) for t in ts) if ts else ticker("MACRO", muted=True)


def action(a: str) -> str:
    return f'<span class="act {a.lower()}">{esc(a)}</span>'


def status_badge(status: str) -> str:
    return f'<span class="badge {status}">{status.capitalize()}</span>'


def impact(x: float) -> str:
    n = round(x * 5)
    bars = "".join(f'<i class="{"on" if i < n else ""}"></i>' for i in range(5))
    level = "High" if x >= 0.65 else "Medium" if x >= 0.45 else "Low"
    return f'<span class="impact"><span class="impact-bars">{bars}</span>{level} impact</span>'


def logo(t: str, size_cls: str = "") -> str:
    a = UNIVERSE.get(t)
    color = a.color if a else C.text3
    return f'<span class="logo {size_cls}" style="--c:{color}">{esc(t[:2])}</span>'


def pill(text: str, live: bool = False, color: str | None = None, dot: bool = True) -> str:
    style = f' style="--c:{color}"' if color else ""
    d = '<span class="dot"></span>' if dot else ""
    return f'<span class="pill{" live" if live else ""}"{style}>{d}{esc(text)}</span>'


# ------------------------------------------------------------------ layout


def page_header(eyebrow: str, title: str, subtitle: str = "", right: str = "") -> str:
    sub = f'<div class="ta-sub">{subtitle}</div>' if subtitle else ""
    return (f'<div class="ta-head"><div><div class="ta-eyebrow">{esc(eyebrow)}</div>'
            f'<div class="ta-title">{esc(title)}</div>{sub}</div>'
            f'<div class="ta-head-right">{right}</div></div>')


def card_title(title: str, sub: str = "", right: str = "") -> str:
    s = f'<div class="ct-sub">{sub}</div>' if sub else ""
    return (f'<div class="ct"><div><div class="ct-title">{esc(title)}</div>{s}</div>'
            f'<div>{right}</div></div>')


def kpi_grid(items: list[dict]) -> str:
    cards = []
    for i, k in enumerate(items):
        d = i * 70
        if k.get("spark"):
            bottom = sparkline(k["spark"], k.get("spark_color", C.accent), delay=d + 250)
        elif k.get("bars"):
            bottom = minibars(k["bars"], delay=d + 250)
        else:
            bottom = f'<div class="kpi-bottom">{k.get("bottom", "")}</div>'
        cards.append(
            f'<div class="ta-card kpi lift" style="--d:{d}ms">'
            f'<div class="kpi-top"><span class="kpi-label">{esc(k["label"])}</span>'
            f'<span class="kpi-icon" style="--c:{k.get("color", C.accent)}">{icon(k["icon"], 15)}</span></div>'
            f'<div class="kpi-value">{k["value"]}</div>'
            f'<div class="kpi-foot">{k.get("foot", "")}</div>{bottom}</div>')
    return f'<div class="kpi-grid">{"".join(cards)}</div>'


# ------------------------------------------------------------------ agents


def agent_timeline(res: dict | None) -> str:
    if res is None:
        return '<div class="muted">No analysis has run yet.</div>'
    d = res["decision"]
    texts = {
        "news": res["news"]["summary"],
        "market": res["market"]["summary"] if res["market"] else "Skipped: no single-stock focus.",
        "risk": res["risk"]["summary"] if res["risk"] else "Skipped: no single-stock focus.",
        "decision": (f"{d['action']} {d['qty']} {res['ticker']} at {money(d['price'])} with "
                     f"{d['confidence']:.0%} confidence." if d["action"] != "HOLD"
                     else d["rationale"]),
    }
    rows = []
    for i, a in enumerate(AGENTS):
        rows.append(
            f'<div class="tl-item" style="--c:{a.color};--d:{220 + i * 120}ms">'
            f'<div class="tl-node">{icon(a.icon, 16)}</div>'
            f'<div><div class="tl-head"><span class="tl-name">{esc(a.name)}</span>'
            f'<span class="tl-meta">{icon("check", 12, 2.4)}</span></div>'
            f'<div class="tl-text">{esc(texts[a.key])}</div></div></div>')
    return f'<div class="tl">{"".join(rows)}</div>'


def pipeline(states: list[str], just_done: int | None = None) -> str:
    """Horizontal agent pipeline. `states` holds pending/active/done per agent."""
    label = {"pending": "Waiting", "active": "Analyzing…", "done": "Complete"}
    parts = []
    for i, (a, s) in enumerate(zip(AGENTS, states)):
        if i:
            link = "done" if s == "done" else "active" if s == "active" else ""
            parts.append(f'<div class="pp-link {link}" style="--c1:{AGENTS[i - 1].color};'
                         f'--c2:{a.color}"></div>')
        extra = " just-done" if i == just_done else ""
        inner = icon("check", 18, 2.4) if s == "done" else icon(a.icon, 18)
        parts.append(f'<div class="pp-step {s}{extra}" style="--c:{a.color}">'
                     f'<div class="pp-node">{inner}</div>'
                     f'<div class="pp-name">{esc(a.name)}</div>'
                     f'<div class="pp-status">{label[s]}</div></div>')
    return f'<div class="pp">{"".join(parts)}</div>'


def _finding(a: Agent, tag: str, stats: list[tuple[str, str]], text: str, delay: int = 0) -> str:
    cells = "".join(f'<div><span>{esc(k)}</span><b>{v}</b></div>' for k, v in stats)
    return (f'<div class="ta-card finding" style="--c:{a.color};--d:{delay}ms">'
            f'<div class="f-head"><span class="f-icon">{icon(a.icon, 14)}</span>'
            f'<span class="f-name">{esc(a.name)}</span><span class="f-tag">{tag}</span></div>'
            f'<div class="f-stats">{cells}</div><div class="f-text">{esc(text)}</div></div>')


def finding_placeholder(a: Agent, running: bool) -> str:
    cls = "" if running else " waiting"
    skel = ('<div class="skel w80"></div><div class="skel w60"></div><div class="skel w40"></div>'
            if running else '<div class="f-text">Waiting for the previous agent…</div>')
    return (f'<div class="ta-card finding{cls}" style="--c:{a.color}">'
            f'<div class="f-head"><span class="f-icon">{icon(a.icon, 14)}</span>'
            f'<span class="f-name">{esc(a.name)}</span></div>{skel}</div>')


def finding(key: str, res: dict) -> str:
    a = AGENT[key]
    n, m, r, d = res["news"], res["market"], res["risk"], res["decision"]
    if key == "news":
        return _finding(a, sentiment_badge(n["score"]),
                        [("Tickers", ", ".join(n["tickers"]) or "Macro"),
                         ("Significance", n["significance"]), ("Impact", f'{n["impact"]:.0%}')],
                        n["summary"])
    if m is None:
        return _finding(a, '<span class="badge neutral">Skipped</span>', [],
                        "No single-stock focus, so this step was skipped.")
    if key == "market":
        cls = {"Uptrend": "bull", "Downtrend": "bear"}.get(m["trend"], "neutral")
        return _finding(a, f'<span class="badge {cls}">{m["trend"]}</span>',
                        [("Price", money(m["last"])), ("RSI 14", f'{m["rsi"]:.0f}'),
                         ("Volatility", f'{m["vol"]:.0%}')], m["summary"])
    if key == "risk":
        cls = {"Low": "bull", "Elevated": "bear"}.get(r["level"], "pending")
        return _finding(a, f'<span class="badge {cls}">{r["level"]} risk</span>',
                        [("Position", f'{r["weight"]:.1%}'), ("Sector", f'{r["sector_weight"]:.0%}'),
                         ("Spendable", money(r["spendable"], cents=False))], r["summary"])
    return _finding(a, action(d["action"]),
                    [("Quantity", f'{d["qty"]}' if d["qty"] else "—"),
                     ("Value", money(d["value"], cents=False) if d["qty"] else "—"),
                     ("Confidence", f'{d["confidence"]:.0%}')], d["rationale"])


# -------------------------------------------------------------------- news


def news_card(n: dict, analyzed: bool) -> str:
    done = (f'<span class="ok">{icon("check", 13, 2.4)} Analyzed</span>' if analyzed else "")
    return (f'<div class="news-meta"><span class="src">{esc(n["source"])}</span>'
            f'<span>·</span><span>{ago(n["published"])}</span>{done}</div>'
            f'<div class="news-title">{esc(n["headline"])}</div>'
            f'<div class="news-sum">{esc(n["summary"])}</div>')


def news_foot(n: dict) -> str:
    return (f'<div class="news-foot">{tickers(n["tickers"])}<span class="sep"></span>'
            f'{sentiment_badge(n["score"])}<span class="sep"></span>{impact(n["impact"])}</div>')


def news_list(items: list[dict]) -> str:
    rows = []
    for i, n in enumerate(items):
        rows.append(
            f'<div class="list-row" style="--d:{300 + i * 80}ms">'
            f'<span class="sdot" style="--c:{sentiment_color(n["score"])}"></span>'
            f'<div class="grow"><div class="t1">{esc(n["headline"])}</div>'
            f'<div class="t2">{esc(n["source"])} · {ago(n["published"])}</div></div>'
            f'<div class="end">{sentiment_badge(n["score"])}</div></div>')
    return f'<div class="list">{"".join(rows)}</div>'


def sentiment_mix(news: list[dict]) -> str:
    groups = {"Bullish": (C.up, 0), "Neutral": (C.text3, 0), "Bearish": (C.down, 0)}
    for n in news:
        label = sentiment_label(n["score"])
        color, count = groups[label]
        groups[label] = (color, count + 1)
    total = max(1, len(news))
    bar = "".join(f'<i style="flex:{c};background:{col};animation-delay:{200 + i * 120}ms"></i>'
                  for i, (col, c) in enumerate(groups.values()) if c)
    stats = "".join(f'<div><span><i style="--c:{col}"></i>{k}</span><b class="num">{c}</b></div>'
                    for k, (col, c) in groups.items())
    avg = sum(n["score"] for n in news) / total
    return (card_title("Sentiment mix", f"{len(news)} headlines today · average {signed_score(avg)}")
            + f'<div class="mix-stats">{stats}</div><div class="mix-bar">{bar}</div>')


def signed_score(score: float) -> str:
    return f'<span class="{tone(score)}">{score:+.2f}</span>'


# --------------------------------------------------------------- proposals


def proposal_card(p: dict) -> str:
    when = ago(p["decided"] if p["decided"] else p["created"])
    verb = {"pending": "Drafted", "approved": "Approved", "rejected": "Rejected"}[p["status"]]
    conf_color = C.up if p["confidence"] >= 0.7 else C.warn if p["confidence"] >= 0.55 else C.down
    risks = "".join(f'<div class="risk">{icon("alert", 14)}<span>{esc(r)}</span></div>'
                    for r in p["risks"])
    sigs = "".join(
        f'<div class="sig" style="--c:{AGENT[k].color};--d:{200 + i * 70}ms">'
        f'<span class="f-icon">{icon(AGENT[k].icon, 14)}</span>'
        f'<div style="min-width:0"><span>{esc(AGENT[k].name)}</span><b>{esc(v)}</b></div></div>'
        for i, (k, v) in enumerate(p["signals"]))
    return (
        f'<div class="prop-head"><span class="pid">{p["id"]}</span><span>·</span>'
        f'<span>{verb} {when}</span><span>·</span>'
        f'<span class="src">From “{esc(p["headline"])}”</span>{status_badge(p["status"])}</div>'
        f'<div class="prop-main">{action(p["action"])}{logo(p["ticker"])}'
        f'<div class="who"><div class="name">{esc(p["ticker"])}<small>{esc(p["name"])}</small></div>'
        f'<div class="order"><b>{p["qty"]} shares</b> at {money(p["price"])} · '
        f'<b>{money(p["value"])}</b></div></div>'
        f'{ring(p["confidence"], "confidence", conf_color)}</div>'
        f'<div class="prop-body"><div><div class="h4">Rationale</div>'
        f'<div class="txt">{esc(p["rationale"])}</div></div>'
        f'<div><div class="h4">Risks</div><div class="risks">{risks}</div></div></div>'
        f'<div class="signals">{sigs}</div>'
        f'<div class="impact-strip">'
        f'<div><span>Order value</span><b>{money(p["value"])}</b></div>'
        f'<div><span>Cash after</span><b>{money(p["cash_after"], cents=False)}</b></div>'
        f'<div><span>Position weight</span><b>{p["weight_before"]:.1%}<span class="arrow">→</span>'
        f'{p["post_weight"]:.1%}</b></div>'
        f'<div><span>Risk level</span><b>{esc(p["risk_level"])}</b></div></div>')


def proposal_list(items: list[dict]) -> str:
    if not items:
        return ('<div class="list"><div class="list-row"><div class="grow"><div class="t2">'
                'Nothing waiting. Run the agents on a headline to draft a proposal.</div></div></div></div>')
    rows = []
    for i, p in enumerate(items):
        rows.append(
            f'<div class="list-row" style="--d:{300 + i * 80}ms">{action(p["action"])}'
            f'<div class="grow"><div class="t1">{p["qty"]} {esc(p["ticker"])} at {money(p["price"])}</div>'
            f'<div class="t2">{p["id"]} · {ago(p["created"])} · {esc(p["risk_level"])} risk</div></div>'
            f'<div class="end" style="width:110px">{meter(p["confidence"], C.accent, 400 + i * 80)}'
            f'<div class="t2" style="justify-content:flex-end">{p["confidence"]:.0%} confidence</div></div></div>')
    return f'<div class="list">{"".join(rows)}</div>'


def confirm_summary(p: dict, cash: float) -> str:
    verb = "Buy" if p["action"] == "BUY" else "Sell"
    cash_after = cash - p["value"] if p["action"] == "BUY" else cash + p["value"]
    return (f'<div class="prop-main" style="margin-top:0">{action(p["action"])}{logo(p["ticker"])}'
            f'<div class="who"><div class="name">{verb} {p["qty"]} {esc(p["ticker"])}</div>'
            f'<div class="order">at {money(p["price"])} · <b>{money(p["value"])}</b></div></div></div>'
            f'<div class="impact-strip" style="grid-template-columns:1fr 1fr">'
            f'<div><span>Cash now</span><b>{money(cash)}</b></div>'
            f'<div><span>Cash after</span><b>{money(cash_after)}</b></div></div>'
            f'<div class="sb-note" style="margin-bottom:8px">{icon("alert", 14)}<span>This executes '
            f'in the simulated account only. No real order is sent.</span></div>')


def empty(title: str, text: str, icon_name: str = "inbox") -> str:
    return f'<div class="empty">{icon(icon_name, 28, 1.5)}<b>{esc(title)}</b>{esc(text)}</div>'


# --------------------------------------------------------------- portfolio


def holdings_table(pf: dict) -> str:
    rows = []
    for i, p in enumerate(pf["positions"].values()):
        spark_color = C.up if p["spark"][-1] >= p["spark"][0] else C.down
        rows.append(
            f'<tr style="--d:{250 + i * 60}ms">'
            f'<td><div class="asset">{logo(p["ticker"])}<div><b>{esc(p["ticker"])}</b>'
            f'<small>{p["qty"]:,} sh · avg {money(p["avg_cost"])}</small></div></div></td>'
            f'<td class="r strong">{money(p["price"])}<div class="{tone(p["day_pct"])}" '
            f'style="font-size:11.5px">{pct(p["day_pct"])}</div></td>'
            f'<td class="r strong">{money(p["value"], cents=False)}</td>'
            f'<td class="r"><span class="{tone(p["pnl"])}">{money(p["pnl"], cents=False, sign=True)}</span>'
            f'<div class="{tone(p["pnl"])}" style="font-size:11.5px">{pct(p["pnl_pct"])}</div></td>'
            f'<td><div class="wcell">{meter(p["weight"] / 0.25, p["color"], 400 + i * 60)}'
            f'<span>{p["weight"]:.1%}</span></div></td>'
            f'<td>{sparkline(p["spark"], spark_color, 96, 28, fill=False, delay=400 + i * 60, cls="spark-sm")}</td>'
            f'</tr>')
    return ('<div><table class="tbl"><thead><tr><th>Asset</th>'
            '<th class="r">Price</th><th class="r">Value</th>'
            '<th class="r">Unrealized</th><th>Weight</th><th class="r">30 days</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def trades_table(trades: list[dict]) -> str:
    rows = []
    for i, t in enumerate(trades):
        src = (f'<span class="tk muted">{t["proposal"]}</span>' if t["proposal"]
               else f'<span class="muted">{esc(t["source"])}</span>')
        rows.append(
            f'<tr style="--d:{200 + min(i, 10) * 50}ms">'
            f'<td>{t["time"]:%b %d, %Y}<div class="muted" style="font-size:11.5px">{t["time"]:%H:%M}</div></td>'
            f'<td>{action(t["side"])}</td>'
            f'<td><div class="asset">{logo(t["ticker"])}<b>{esc(t["ticker"])}</b></div></td>'
            f'<td class="r">{t["qty"]:,}</td><td class="r">{money(t["price"])}</td>'
            f'<td class="r strong">{money(t["qty"] * t["price"])}</td><td>{src}</td></tr>')
    return ('<div class="scroll"><table class="tbl"><thead><tr><th>Date</th><th>Side</th><th>Asset</th>'
            '<th class="r">Shares</th><th class="r">Price</th><th class="r">Value</th><th>Source</th>'
            f'</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def donut_legend(pf: dict) -> str:
    rows = [(p["ticker"], p["color"], p["weight"]) for p in pf["positions"].values()]
    rows.append(("Cash", "#3A4256", pf["cash"] / pf["equity"]))
    return '<div class="donut-legend">' + "".join(
        f'<div style="--c:{c};--d:{300 + i * 50}ms"><i></i>{esc(t)}<span>{w:.1%}</span></div>'
        for i, (t, c, w) in enumerate(rows)) + "</div>"


def risk_panel(rp: dict, pf: dict) -> str:
    color = {"Low": C.up, "Moderate": C.warn, "Elevated": C.down}[rp["level"]]
    stats = [
        ("Volatility (60d)", f'{rp["vol"]:.1%}'),
        ("Max drawdown (6m)", f'{rp["drawdown"]:.1%}'),
        ("Largest position", f'{rp["top"]:.1%}'),
        ("Cash buffer", f'{rp["cash_share"]:.1%}'),
    ]
    cells = "".join(f'<div><span>{k}</span><b>{v}</b></div>' for k, v in stats)
    sector_rows = []
    for i, (s, v) in enumerate(pf["sectors"].items()):
        w = v / pf["equity"]
        c = C.warn if w >= 0.2 else C.accent
        sector_rows.append(f'<div><div class="bar-top"><span>{esc(s)}</span><b>{w:.1%}</b></div>'
                           f'{meter(w / 0.3, c, 300 + i * 70)}</div>')
    top = max(pf["positions"].values(), key=lambda p: p["weight"], default=None)
    blurb = (f'Largest position is <b>{esc(top["ticker"])}</b> at {top["weight"]:.1%}; '
             f'top sector {next(iter(pf["sectors"]), "—")}.') if top else "No open positions."
    return (f'<div class="risk-top">{ring(rp["score"] / 100, "risk score", color, "lg")}'
            f'<div><div class="risk-level" style="--c:{color}">{rp["level"]} risk</div>'
            f'<div class="risk-blurb">{blurb}</div></div></div>'
            f'<div class="risk-stats">{cells}</div>'
            f'<div class="h4" style="margin-top:18px">Sector exposure</div>'
            f'<div class="bars">{"".join(sector_rows)}</div>')


# ------------------------------------------------------------------ markets


def quote_header(t: str, m: dict) -> str:
    a = UNIVERSE[t]
    change = m["last"] - m["prev"]
    move = delta(m["chg_1d"], f'{money(change, sign=True)} ({pct(m["chg_1d"])})')
    return (f'<div class="quote">{logo(t)}<div><div class="q-name"><b>{esc(t)}</b>{esc(a.name)} · '
            f'{esc(a.sector)}</div><div class="q-price"><span class="p">{money(m["last"])}</span>'
            f'{move}'
            f'<span class="muted" style="font-size:12px">today</span></div>'
            f'<div class="legend"><span><i style="--c:#8B93FF"></i>SMA 20</span>'
            f'<span><i style="--c:#F5B94E"></i>SMA 50</span></div></div></div>')


def indicators(m: dict) -> str:
    trend_cls = {"Uptrend": "up", "Downtrend": "down"}.get(m["trend"], "")
    rsi_color = C.down if m["rsi"] >= 70 else C.up if m["rsi"] <= 30 else C.accent
    tiles = [
        ("Trend", f'<b class="{trend_cls}">{m["trend"]}</b>'),
        ("RSI 14", f'<b>{m["rsi"]:.0f}</b>{meter(m["rsi"] / 100, rsi_color, 300)}'),
        ("1-month", f'<b class="{tone(m["chg_1m"])}">{pct(m["chg_1m"], digits=1)}</b>'),
        ("Volatility", f'<b>{m["vol"]:.0%}</b>{meter(m["vol"] / 0.8, C.warn, 360)}'),
    ]
    cells = "".join(f'<div style="--d:{150 + i * 60}ms"><span>{k}</span>{v}</div>'
                    for i, (k, v) in enumerate(tiles))
    lo, hi = m["support"], m["resistance"]
    pos = (m["last"] - lo) / (hi - lo) * 100 if hi > lo else 50
    return (f'<div class="ind">{cells}</div>'
            f'<div class="range"><div class="bar-top"><span>20-day range</span>'
            f'<b>{pos:.0f}% of range</b></div><div class="track">'
            f'<span class="mark" style="left:{max(0, min(100, pos)):.1f}%"></span></div>'
            f'<div class="ends"><span>Support {money(lo)}</span><span>Resistance {money(hi)}</span></div></div>')


def agent_note(text: str) -> str:
    return f'<div class="note">{text}</div>'


def watchlist(rows: list[dict], selected: str) -> str:
    out = []
    for i, r in enumerate(rows):
        c = C.up if r["chg"] >= 0 else C.down
        out.append(
            f'<div class="wl-row{" sel" if r["ticker"] == selected else ""}" style="--d:{200 + i * 45}ms">'
            f'{logo(r["ticker"])}<div class="grow"><b>{esc(r["ticker"])}</b><small>{esc(r["name"])}</small></div>'
            f'{sparkline(r["spark"], c, 72, 26, fill=False, delay=300 + i * 45, cls="spark-sm")}'
            f'<div class="px">{money(r["price"])}<small class="{tone(r["chg"])}">{pct(r["chg"])}</small></div></div>')
    return "".join(out)


# ----------------------------------------------------------------- sidebar


def sidebar_panel(pf: dict, n_pending: int) -> str:
    agents = "".join(
        f'<div class="sb-agent"><span class="sb-dot" style="--c:{a.color}"></span>'
        f'<span>{esc(a.name)}</span><span class="sb-state">Ready</span></div>' for a in AGENTS)
    return (f'<div class="sb"><div class="sb-label">Agents</div>{agents}'
            f'<div class="sb-label">Paper account</div>'
            f'<div class="sb-acct"><div><span>Equity</span><b>{money(pf["equity"], cents=False)}</b></div>'
            f'<div><span>Cash</span><b>{money(pf["cash"], cents=False)}</b></div>'
            f'<div><span>Today</span><b class="{tone(pf["day_change"])}">'
            f'{money(pf["day_change"], cents=False, sign=True)}</b></div>'
            f'<div><span>To review</span><b>{n_pending}</b></div></div>'
            f'<div class="sb-note">{icon("alert", 14)}<span>Simulated trading with sample data. '
            f'No real orders are placed.</span></div></div>')
