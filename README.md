# ArthaAI — AI Stock & Mutual Fund Investment Advisor (India: NSE / BSE / AMFI)

A full-stack, data-driven investment research and portfolio decision-support platform built with **FastAPI**, **SQLAlchemy** (PostgreSQL-ready, SQLite local default), **Redis** (optional TTL cache with in-memory fallback), and **React + TypeScript + Tailwind CSS + Recharts**.

> **Important Financial Disclaimer:** ArthaAI is an educational decision-support research platform — **NOT SEBI-registered personalized investment advice**. It never fabricates stock prices or NAV values, never promises guaranteed profits, and never executes trades without explicit user authorization.

## Features Implemented

1. **Dashboard** — Market overview (`NIFTY 50`, `SENSEX`, `BANK NIFTY`, `NIFTY IT` with sparklines), portfolio KPIs (Total Invested, Current Value, Total P&L, Daily P&L, Return %, Available Balance), allocation donut, best/worst performers, and live research opportunities.
2. **AI Stock Analysis (NSE/BSE)** — Searchable directory, fundamentals (P/E, EPS, ROE, est. ROCE, D/E, Revenue/Profit growth, Dividend Yield, Market Cap, 52W H/L), technicals (RSI 14, MACD, SMA/EMA 20/50/100/200, Support/Resistance, Volume, Volatility, Max Drawdown), interactive charts, Watchlist, and `STRONG BUY / BUY / HOLD / SELL / STRONG SELL / AVOID` ratings with evidence & Ask AI panel.
3. **AI Buy & Sell Advisor** — Recommended entry range, target price, stop-loss, visual price ladder, holding period, Risk:Reward ratio, upside/downside %, exit conditions, and dynamic ₹ position sizing with estimated Indian statutory delivery charges.
4. **Stock Comparison** — Compare 2–5 stocks side-by-side with normalized performance chart.
5. **Mutual Fund Analysis (AMFI via MFAPI.in)** — Category filters (Index, Large/Mid/Small/Flexi-Cap, Hybrid, Debt, ELSS), live AMFI scheme search, 1Y/3Y/5Y CAGR, Std Dev, Sharpe, Beta vs benchmark, rolling 1Y consistency, exit load / Indian STCG & LTCG tax guidance, fund comparison, and `INVEST / START SIP / CONTINUE SIP / HOLD / STOP SIP / CONSIDER REDEMPTION` signals.
6. **Investment Amount & SIP Calculators** — Dynamic capital allocation enforcing emergency fund protection and borrowed-money guardrails, plus SIP step-up compounding calculator with scenario bands and budget check.
7. **AI Market Intelligence** — Live RSS feeds (Economic Times Markets/Stocks/Economy, Livemint) plus optional NewsAPI, preserving original publisher links & timestamps, classified by sentiment & event type (Macro/RBI/Earnings).
8. **Portfolio & SIP Management** — Secure JWT-authenticated CRUD for stocks, mutual funds, dividends, SIP plans, and watchlists, with live P&L and rebalancing suggestions.
9. **Risk Management** — Composite risk score, HHI diversification grade, sector & single-position limit warnings, pairwise stock return correlation heatmap, drawdown estimate, and stop-loss / target monitoring.
10. **Daily AI Investment Report & Immutable Audit Trail** — 9-section report generator plus timestamped audit log of every recommendation generated.
11. **Alerts & Notifications** — Custom price/stop-loss/target/SIP alert rules with in-app notifications and optional SMTP email delivery.
12. **API Integrations** — Public live/delayed defaults (Yahoo Finance + MFAPI.in + RSS) plus environment-configured adapter hooks for **Upstox**, **Zerodha Kite Connect**, **Angel One SmartAPI**, **NewsAPI**, **OpenAI API**, **PostgreSQL**, **Redis**, and **SMTP**.

## Quick Start

### 1. Environment Variables
Copy `.env.example` to `.env` and fill in any optional keys (`OPENAI_API_KEY`, `NEWS_API_KEY`, `DATABASE_URL`, `REDIS_URL`, broker tokens, SMTP settings). Never expose keys in frontend code.

### 2. Backend (FastAPI)
```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```
API docs available at `http://127.0.0.1:8000/docs`.

### 3. Frontend (React + Vite)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

Or run `./start-dev.ps1` to launch both in separate terminal windows.

### 4. Run Tests
```powershell
cd backend
python -m pytest -v
```
