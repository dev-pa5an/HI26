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

