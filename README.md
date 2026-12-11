# Multi-Agent AI Trading Assistant

An AI-powered trading research and decision-support system that combines financial news, market data, and portfolio information to generate context-aware trading recommendations. The system uses specialized AI agents to analyze market events, evaluate stocks, and assess potential trading opportunities through a unified dashboard.

The goal is to explore how multi-agent AI systems can be used to support financial decision-making by combining different perspectives instead of relying on a single model.

## Overview

The system consists of specialized AI agents, each responsible for a different aspect of market analysis. Their findings are combined to generate trading proposals based on market conditions, news events, and the user's portfolio.

The system operates in a simulated trading environment, allowing recommendations to be reviewed and trades to be approved or rejected through the dashboard.

## AI Agents

### 📰 News & Sentiment Agent
Analyzes financial news to identify relevant companies, extract stock tickers, classify sentiment, and evaluate the potential significance of news events on the market.

### 📈 Market Analysis Agent
Evaluates stock market conditions using price data, historical performance, and technical indicators. It analyzes market trends and assesses how news events may influence the selected stocks.

### 💼 Portfolio & Risk Agent
Evaluates the current portfolio, available cash, asset allocation, and exposure to potential risks. It helps determine whether a proposed trade aligns with the portfolio's current position and risk profile.

### 🤖 Trading Decision Agent
Combines insights from the other agents to evaluate potential trading opportunities and generate a trading proposal. The proposal includes the suggested action, stock, quantity, rationale, and associated risks.

## Dashboard Application

The interactive dashboard is built using **Streamlit** and serves as the central interface for interacting with the multi-agent system.

It provides:

- Financial news feed and news analysis
- Agent-generated market insights
- Stock price charts and market data
- Portfolio overview and holdings
- Trading recommendations and proposal review
- Human approval or rejection of simulated trades
- Trade history and account updates

## Workflow

1. A news item enters the system.
2. The News & Sentiment Agent analyzes the news and identifies relevant stocks.
3. The Market Analysis Agent evaluates the identified stocks and their market conditions.
4. The Portfolio & Risk Agent assesses the portfolio and potential trade risks.
5. The Trading Decision Agent generates a trading proposal based on the collected analysis.
6. The proposal is presented through the dashboard for human review.
7. Approved trades are executed within the simulated environment, and the portfolio is updated.

## Technology Stack

- **Python** – Core application logic and agent tools
- **Google ADK** – AI agent development and execution
- **LLMs** – Financial news interpretation and decision reasoning
- **Streamlit** – Interactive dashboard
- **Pandas** – Data processing and portfolio management
- **Plotly** – Financial data visualization


## Running the dashboard

Requires Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501. It runs entirely on **sample data**: prices, headlines and the
starting portfolio are synthetic, and every trade happens in a simulated paper account that resets when
the page is reloaded.

### Pages

- **Overview**: portfolio value, P&L, cash, the latest agent run and the review queue
- **News & Sentiment**: scored headlines; *Run agents* plays the four-agent pipeline and drafts a proposal
- **Markets**: candlestick chart with moving averages, technical read and watchlist
- **Proposals**: approve or reject each trade proposal (approval executes in the paper account)
- **Portfolio**: allocation, holdings, risk exposure and trade history

### Project structure

```
app.py                  entry point: theme, navigation, sidebar
views/                  one file per page
ui/styles.css           design system: colours, depth, motion
ui/components.py        HTML building blocks (cards, KPIs, pipeline, tables)
ui/charts.py            Plotly charts styled to match
core/agents.py          the four agents: rule-based stand-ins for now
core/state.py           the simulated account: cash, holdings, proposals, trades
core/sample_data.py     synthetic prices, headlines and starting portfolio
.streamlit/config.toml  Streamlit theme
```

### Connecting the real agents

`core/agents.py` defines one function per agent (`news_agent`, `market_agent`, `risk_agent`,
`decision_agent`) plus `run_pipeline`, which chains them. Each takes and returns plain dicts. Replace the
function bodies with Google ADK agent calls and keep the same return shape; the dashboard needs no
other changes. Swap `core/sample_data.py` for real news and market data the same way.
