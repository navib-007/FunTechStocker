# 📈 ValuSight: 10-Year Stock Holdability & Quarterly Reviewer

> **Institutional-grade equity research and forensic management auditor for the Indian Stock Market (NSE/BSE), powered by Model Context Protocol (MCP) and LLM synthesis.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40+-FF4B4B.svg)](https://streamlit.io)
[![FastMCP](https://img.shields.io/badge/FastMCP-3.4+-green.svg)](https://gofastmcp.com)
[![ReportLab](https://img.shields.io/badge/ReportLab-PDF-red.svg)](https://www.reportlab.com/)

---

## 🌟 Key Capabilities

ValuSight is built specifically for long-term retail and institutional investors who want to evaluate whether an Indian company can be held safely for the **next 10 years** without risk of stagnation, accounting fraud, or management governance collapse. It is designed to be executed **every quarter** to track business durability.

### 1. 🛡️ Forensic & Management Integrity Audit
* **Real-Time Regulatory Scan**: Live search for SEBI show-cause notices, SFIO/ED/CBI investigations, and tax litigation.
* **Promoter Pledge Check**: Scrutinizes promoter share pledging and debt default risks (>15% is flagged).
* **Auditor Stability**: Flags sudden auditor resignations or qualified audit opinions.
* **Integrity Status Badge**: Traffic-light classification (🟢 *Clean / Low Risk*, 🟡 *Moderate Watchlist*, 🔴 *High Forensic Risk*).

### 2. 🎙️ Quarterly Concall Guidance & Commentary
* Scrapes recent earnings conference calls (concalls), CEO/MD commentary, and investor presentations.
* Analyzes forward order book momentum, capacity expansion (Capex), and management margin guidance.

### 3. 👥 Automated Sector & Peer Benchmarking
* Automatically maps companies to their sector peers (e.g., `TCS` vs `INFY`, `HCLTECH`, `WIPRO`, `LTIM`).
* Side-by-side comparison table for **P/E, P/B, Operating Margin, ROE, and Market Cap** to prove whether the company is gaining or losing market share.

### 4. 🏰 Unaccessible Moat & Secular Megatrends (With Proof Points)
* Provides **concrete evidence/proof points** for competitive advantages (switching costs, brand equity, scale economies).
* Evaluates 10-year Total Addressable Market (TAM) expansion runway and non-stagnant growth drivers.

### 5. 🔢 10-Category 100-Point Scoring Algorithm
Evaluates:
1. **Fundamentals & CAGR** (4-5 year Revenue & PAT trajectory)
2. **Valuation Multiples** (P/E, P/B, EV/EBITDA)
3. **Capital Efficiency** (ROIC & ROCE target >15%)
4. **Balance Sheet Durability** (Debt-to-Equity <0.5 & Debt-to-EBITDA)
5. **Operating Margins** (Pricing power & margin stability)
6. **Dividends & Payout Consistency** (Shareholder return track record)
7. **Technical Momentum** (50/200 DMA trend & 14-day RSI)
8. **Peer & Sector Outperformance** (Competitive leadership)
9. **Unaccessible Moat & TAM** (Barriers to entry)
10. **Governance & Compliance Safety** (SEBI LODR & forensic record)

### 6. 📄 Detailed 5-Page ReportLab PDF Report
* Compiles an executive A4 PDF featuring Matplotlib financial charts, forensic scorecards, concall summaries, peer matrices, and investor disclosures.

---

## 🏗️ System Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                   Streamlit Frontend Dashboard                         │
│                     (http://localhost:8501)                            │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                           (REST POST /api/report)
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                         FastAPI Orchestrator                           │
│                       (http://localhost:8000)                          │
└───────────────────┬────────────────────────────────┬───────────────────┘
                    │                                │
 (Stdio MCP Client) │                                │ (Prompt + Context)
                    ▼                                ▼
┌───────────────────────────────────────┐   ┌────────────────────────────┐
│           Local MCP Server            │   │     OpenAI GPT-4o-mini     │
│       (backend/mcp_server.py)         │   │   (backend/ai_analyzer.py) │
└───────────────────┬───────────────────┘   └────────────────────────────┘
                    │
      ┌─────────────┼─────────────┐
      ▼             ▼             ▼
┌───────────┐ ┌───────────┐ ┌───────────┐
│  yfinance │ │Google News│ │Top Sector │
│Financials │ │RSS Live   │ │Peer Matrix│
│& Technical│ │Forensics  │ │Comparison │
└───────────┘ └───────────┘ └───────────┘
```

---

## 📁 Repository Structure

```
Stock Reporter/
├── backend/
│   ├── main.py              # FastAPI application routing & report endpoints
│   ├── mcp_server.py        # Local FastMCP Server (financials, forensics, concall, peers)
│   ├── mcp_client.py        # Async Python stdio MCP client
│   ├── scorer.py            # Quantitative financial ratio extractor & 100-pt scoring
│   ├── ai_analyzer.py       # OpenAI GPT-4o-mini prompt orchestration & forensic analysis
│   └── pdf_generator.py     # 5-page ReportLab PDF builder with custom charts & tables
├── frontend/
│   └── app.py               # Streamlit interactive glassmorphism UI & tabs
├── .env.example             # Template for API keys
├── requirements.txt         # Project dependencies
├── run.py                   # Unified runner launching FastAPI & Streamlit
└── README.md                # Comprehensive documentation
```

---

## 🚀 Quick Start Guide

### 1. Clone & Setup Virtual Environment

```powershell
# Navigate to project directory
cd "d:\GenAI\Stock Reporter"

# Create virtual environment (if not already created)
python -m venv venv

# Activate virtual environment
.\venv\Scripts\Activate.ps1
```

### 2. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=your_openai_api_key_here
```

### 4. Launch ValuSight

Run the unified startup script:

```powershell
python run.py
```

* **Streamlit UI**: [http://localhost:8501](http://localhost:8501)
* **FastAPI Backend Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 📊 How to Perform a Quarterly Review

1. Open [http://localhost:8501](http://localhost:8501).
2. Enter any NSE/BSE ticker (e.g., `TCS`, `RELIANCE`, `HDFCBANK`, `INFY`, `LT`).
3. Click **Generate Detailed Investment Report**.
4. Review on-screen:
   - 🛡️ **Forensic Status**: Confirm no SEBI or promoter pledge red flags.
   - 🎙️ **Concall Commentary**: Review demand outlook and management margin targets.
   - 👥 **Peer Matrix**: Check if ROIC and margins are beating peers.
   - 🔢 **10-Category Scores**: Review 10-year holdability conviction.
5. Click **⬇️ Download Detailed 5-Page PDF Report** for archival and quarterly tracking.

---

## ⚖️ Disclaimer

*ValuSight is an automated analytical tool developed for educational, personal research, and quarterly investment monitoring purposes. It does not constitute registered SEBI investment advice. Always perform your own due diligence before making financial investments.*
