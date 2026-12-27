# Quantara: A Multi-Agent AI Trading Assistant with Human Approval

**Quantara** reads a news item, checks it against the market and your portfolio, and proposes a trade that you approve or reject. It is built with **Google ADK**, **Python** and **Streamlit**, and runs on a simulated wallet.

> **Important:** Quantara is a research prototype, not investment advice. It places no real orders, and no trade is executed without your approval.

---

## Why Quantara?

A single "read this news and trade" prompt mixes sentiment, market context and risk into one answer, so mistakes are hard to trace. Quantara splits the work into steps you can inspect.

- **Meaning over keywords:** the news agent identifies companies from context, so a story about apple orchards should not be read as news about Apple Inc.
- **No peeking ahead:** agents analyse prices only up to the time of the news.
- **Risk limits enforced in code:** position size, trade size, cash reserve and short selling are checked in Python, not left to the LLM.
- **Human in the loop:** every BUY or SELL waits for **Proceed with Trade** or **Cancel Trade**, and both outcomes are logged.

---

## The Agents

Each agent has one job and returns structured fields to the next step (`agents/runner.py`).

| Agent | Task |
| :--- | :--- |
| **News & Sentiment** (`sentimentAgent`) | Summarises the news, identifies companies and tickers, scores sentiment and impact. |
| **Market Analysis** (`marketAgent`) | Looks at price changes, range, volatility and volume; estimates impact, time horizon and confidence. |
| **Portfolio & Risk** (`portfolioAgent`) | Checks holdings, cash and risk limits; recommends an action and quantity. |
| **Trading Decision** (`tradingAgent`) | Combines the analyses into a BUY, SELL, HOLD or NO_ACTION proposal. |

```text
News item -> Sentiment -> Market -> Portfolio & Risk -> Trading Decision
          -> Validation -> Human approval -> Simulated wallet + trade history
```

---

## Example

> *"NVIDIA is reportedly facing major leadership uncertainty following unexpected developments involving its CEO."* (`news_001`)

In one recorded run, Quantara rated the news negative and proposed **selling 30 NVDA shares at 150.49**. LLM output varies, so another run may give a different proposal.

The feed also includes look-alike stories, such as frost damaging apple orchards, to test whether the agent tells a fruit from a company.

---

## Risk Limits

Set in `data/risk_limits.json`:

| Limit | Default |
| :--- | :--- |
| Maximum weight of one stock | 30% of the portfolio |
| Maximum size of one trade | 10% of the portfolio |
| Minimum cash after a buy | 5% of the portfolio |

Before an approved trade is executed, it is validated again against the current wallet and limits.

---

## Project Structure

```text
quantitative-trading-with-agents-quantara1.0/
├── app.py            # Streamlit dashboard
├── myapp.py          # Dashboard variant with a news history sidebar
├── config.py         # LLM configuration
├── agents/           # The four Google ADK agents and the runner
├── tools/            # Market data, portfolio, validation and execution
├── data/
│   ├── news_feed.json       # Mock news and social posts
│   ├── market_data/         # Price bars: AAPL, AMZN, ANT, NVDA
│   ├── stock_tickers.csv    # Company-to-ticker table
│   ├── portfolio.csv        # Simulated holdings and cash
│   ├── risk_limits.json     # Risk limits
│   └── trade_history.csv    # Executed and rejected trades
└── requirements.txt
```

---

## How to Run

Requires Python 3.12 or newer and access to an LLM API.

### 1. Clone the repository

```bash
git clone https://github.com/dev-pa5an/HI26.git
cd HI26/quantitative-trading-with-agents-quantara1.0
```

### 2. Install the dependencies

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure the LLM

Create a `.env` file in the same folder. Do not commit it.

```dotenv
MODEL=openai/your-model-name
API_BASE_URL=https://your-llm-endpoint/v1
LEHMUS_API_KEY=your-api-key
```

### 4. Start the dashboard

```bash
streamlit run app.py
```

Click **Read news** to load a story, review the analysis, then approve or cancel the proposal.

Approved trades change `data/portfolio.csv`, and decisions are added to `data/trade_history.csv`.

---

## Limitations

- Returns have not been measured or compared with a benchmark.
- Market analysis and trading work only for tickers with a price file in `data/market_data/`.
- News and prices are sample data, not a live feed.
- Fees and slippage are not modelled.
- Agent confidence scores are not calibrated.

---

## Team

University of Oulu: Pasan Merengnage, Ville Markkanen, Hua Chen, Antti Jalovaara and Shile Huang.
