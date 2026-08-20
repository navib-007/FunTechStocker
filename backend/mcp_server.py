import os
import sys
import json
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import pandas as pd
import yfinance as yf
from fastmcp import FastMCP

# Create the MCP server
mcp = FastMCP("yfinance-mcp-server")

# Sector to Peers mapping for Indian Stock Market (NSE)
SECTOR_PEERS_MAP = {
    "Technology": ["TCS.NS", "INFY.NS", "HCLTECH.NS", "WIPRO.NS", "TECHM.NS", "LTIM.NS"],
    "Information Technology": ["TCS.NS", "INFY.NS", "HCLTECH.NS", "WIPRO.NS", "TECHM.NS", "LTIM.NS"],
    "Financial Services": ["HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "KOTAKBANK.NS", "AXISBANK.NS", "BAJFINANCE.NS"],
    "Consumer Defensive": ["HINDUNILVR.NS", "ITC.NS", "NESTLEIND.NS", "BRITANNIA.NS", "TATACONSUM.NS", "DABUR.NS"],
    "Consumer Goods": ["HINDUNILVR.NS", "ITC.NS", "NESTLEIND.NS", "BRITANNIA.NS", "TATACONSUM.NS", "DABUR.NS"],
    "Automotive": ["TATAMOTORS.NS", "MARUTI.NS", "M&M.NS", "BAJAJ-AUTO.NS", "EICHERMOT.NS", "HEROMOTOCO.NS"],
    "Auto": ["TATAMOTORS.NS", "MARUTI.NS", "M&M.NS", "BAJAJ-AUTO.NS", "EICHERMOT.NS", "HEROMOTOCO.NS"],
    "Energy": ["RELIANCE.NS", "ONGC.NS", "IOC.NS", "BPCL.NS", "GAIL.NS", "COALINDIA.NS"],
    "Healthcare": ["SUNPHARMA.NS", "DRREDDY.NS", "CIPLA.NS", "DIVISLAB.NS", "APOLLOHOSP.NS", "LUPIN.NS"],
    "Pharmaceuticals": ["SUNPHARMA.NS", "DRREDDY.NS", "CIPLA.NS", "DIVISLAB.NS", "APOLLOHOSP.NS", "LUPIN.NS"],
    "Basic Materials": ["TATASTEEL.NS", "JSWSTEEL.NS", "HINDALCO.NS", "VEDL.NS", "JINDALSTEL.NS"],
    "Industrials": ["LT.NS", "SIEMENS.NS", "ABB.NS", "BEL.NS", "HAL.NS", "BHEL.NS"],
    "Utilities": ["NTPC.NS", "POWERGRID.NS", "TATAPOWER.NS", "ADANIPOWER.NS", "JSWENERGY.NS"],
    "Telecom": ["BHARTIARTL.NS", "TATACOMM.NS", "IDEA.NS"],
    "Real Estate": ["DLF.NS", "GODREJPROP.NS", "OBEROIRLTY.NS", "PHOENIXLTD.NS"]
}

def clean_dataframe(df):
    """Convert a pandas DataFrame to a JSON-safe dictionary, replacing NaN with None and formatting dates."""
    if df is None or df.empty:
        return {}
    try:
        df_cleaned = df.copy()
        df_cleaned.columns = [str(col)[:10] for col in df_cleaned.columns]
        df_cleaned = df_cleaned.replace([float('inf'), float('-inf')], None)
        df_cleaned = df_cleaned.where(pd.notnull(df_cleaned), None)
        return df_cleaned.to_dict()
    except Exception as e:
        return {"error": f"Failed to clean DataFrame: {str(e)}"}

def fetch_rss_news(query_string: str, max_items: int = 5) -> list:
    """Fetch live real-time news headlines and dates via Google News RSS for Indian companies."""
    try:
        encoded_query = urllib.parse.quote(query_string)
        url = f"https://news.google.com/rss/search?q={encoded_query}&hl=en-IN&gl=IN&ceid=IN:en"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
        with urllib.request.urlopen(req, timeout=8) as response:
            xml_data = response.read()
            
        root = ET.fromstring(xml_data)
        items = root.findall('.//item')[:max_items]
        results = []
        for item in items:
            title = item.find('title').text if item.find('title') is not None else ""
            pub_date = item.find('pubDate').text if item.find('pubDate') is not None else ""
            link = item.find('link').text if item.find('link') is not None else ""
            # Clean title of source suffix
            source = ""
            if " - " in title:
                parts = title.rsplit(" - ", 1)
                title = parts[0]
                source = parts[1]
            results.append({
                "title": title,
                "source": source,
                "published_date": pub_date,
                "link": link
            })
        return results
    except Exception as e:
        return [{"title": f"Live search unavailable: {str(e)}", "source": "System", "published_date": "", "link": ""}]

@mcp.tool()
def get_company_info(ticker: str) -> dict:
    """Get profile information, industry, description, and market cap for a given stock ticker."""
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        
        clean_info = {
            "name": info.get("longName"),
            "ticker": ticker,
            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "market_cap": info.get("marketCap"),
            "current_price": info.get("currentPrice") or info.get("regularMarketPrice") or info.get("previousClose"),
            "website": info.get("website"),
            "description": info.get("longBusinessSummary"),
            "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
            "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
            "currency": info.get("currency", "INR"),
            "trailing_pe": info.get("trailingPE"),
            "price_to_book": info.get("priceToBook"),
            "enterprise_to_ebitda": info.get("enterpriseToEbitda"),
            "dividend_yield": info.get("dividendYield"),
            "held_percent_insiders": info.get("heldPercentInsiders"),
            "held_percent_institutions": info.get("heldPercentInstitutions"),
            "audit_risk": info.get("auditRisk"),
            "board_risk": info.get("boardRisk"),
            "compensation_risk": info.get("compensationRisk"),
            "shareholder_rights_risk": info.get("shareHolderRightsRisk"),
            "overall_governance_risk": info.get("overallRisk")
        }
        
        for k, v in clean_info.items():
            if pd.isna(v) or v is None:
                clean_info[k] = None
                
        return clean_info
    except Exception as e:
        return {"error": str(e)}

@mcp.tool()
def get_financial_statements(ticker: str) -> dict:
    """Get the last 4-5 years of financial statements: income statement, balance sheet, and cash flow statement."""
    try:
        stock = yf.Ticker(ticker)
        return {
            "income_statement": clean_dataframe(stock.financials),
            "balance_sheet": clean_dataframe(stock.balance_sheet),
            "cashflow": clean_dataframe(stock.cashflow)
        }
    except Exception as e:
        return {"error": str(e)}

@mcp.tool()
def get_technical_data(ticker: str, period: str = "1y") -> dict:
    """Get historical price data and technical indicators: 50/200 DMA, RSI, MACD, 30-day volatility."""
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period)
        if hist.empty:
            return {"error": "No history found for ticker"}
            
        hist = hist.dropna(subset=['Close'])
        if hist.empty:
            return {"error": "No valid history found for ticker after removing NaNs"}
            
        # Moving Averages
        hist['50_DMA'] = hist['Close'].rolling(window=50).mean()
        hist['200_DMA'] = hist['Close'].rolling(window=200).mean()
        
        # RSI (14 days)
        delta = hist['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        hist['RSI'] = 100 - (100 / (1 + rs))
        
        # MACD
        exp1 = hist['Close'].ewm(span=12, adjust=False).mean()
        exp2 = hist['Close'].ewm(span=26, adjust=False).mean()
        macd = exp1 - exp2
        signal = macd.ewm(span=9, adjust=False).mean()
        hist['MACD'] = macd
        hist['MACD_Signal'] = signal
        
        # Volatility
        hist['Daily_Return'] = hist['Close'].pct_change()
        volatility = hist['Daily_Return'].rolling(window=30).std() * (252 ** 0.5)
        
        latest = hist.iloc[-1]
        prev_close = hist.iloc[-2]['Close'] if len(hist) > 1 else latest['Close']
        last_30 = hist.tail(30)
        
        return {
            "current_price": float(latest['Close']) if not pd.isna(latest['Close']) else None,
            "prev_close": float(prev_close) if not pd.isna(prev_close) else None,
            "fifty_dma": float(latest['50_DMA']) if not pd.isna(latest['50_DMA']) else None,
            "two_hundred_dma": float(latest['200_DMA']) if not pd.isna(latest['200_DMA']) else None,
            "rsi_14": float(latest['RSI']) if not pd.isna(latest['RSI']) else None,
            "macd": float(latest['MACD']) if not pd.isna(latest['MACD']) else None,
            "macd_signal": float(latest['MACD_Signal']) if not pd.isna(latest['MACD_Signal']) else None,
            "annualized_volatility_30d": float(volatility.iloc[-1]) if not pd.isna(volatility.iloc[-1]) else None,
            "prices_last_30_days": [float(x) for x in last_30['Close'].tolist()],
            "dates_last_30_days": [str(d)[:10] for d in last_30.index.tolist()]
        }
    except Exception as e:
        return {"error": str(e)}

@mcp.tool()
def get_forensic_and_governance_screening(ticker: str, company_name: str) -> dict:
    """
    Search real-time forensic news, regulatory checks, SEBI inquiries, auditor changes, 
    and promoter pledge disputes for management integrity analysis.
    """
    try:
        # 1. Search for SEBI, regulatory fines, fraud, litigation
        search_query = f"{company_name} SEBI penalty investigation fraud auditor litigation dispute"
        forensic_news = fetch_rss_news(search_query, max_items=5)
        
        # 2. Check for promoter pledge or debt default mentions
        pledge_query = f"{company_name} promoter pledge default pledge shares NCLT"
        pledge_news = fetch_rss_news(pledge_query, max_items=3)
        
        # 3. YFinance corporate governance ratings if present
        stock = yf.Ticker(ticker)
        info = stock.info
        
        return {
            "forensic_alerts": forensic_news,
            "pledge_alerts": pledge_news,
            "governance_scores": {
                "audit_risk_score_1_to_10": info.get("auditRisk"),
                "board_risk_score_1_to_10": info.get("boardRisk"),
                "compensation_risk_score_1_to_10": info.get("compensationRisk"),
                "shareholder_rights_risk_1_to_10": info.get("shareHolderRightsRisk"),
                "overall_governance_risk_1_to_10": info.get("overallRisk")
            }
        }
    except Exception as e:
        return {"error": str(e), "forensic_alerts": []}

@mcp.tool()
def get_management_commentary_and_guidance(ticker: str, company_name: str) -> dict:
    """
    Retrieve recent quarterly concall highlights, management guidance, order book status,
    and forward outlook statements from recent quarterly earnings calls.
    """
    try:
        # Search for concall transcript & guidance news
        query = f"{company_name} concall guidance quarterly earnings margin target outlook"
        concall_items = fetch_rss_news(query, max_items=6)
        
        # Get forward consensus estimates & calendar dates from yfinance
        stock = yf.Ticker(ticker)
        calendar = stock.calendar
        calendar_dict = {}
        if isinstance(calendar, dict):
            for k, v in calendar.items():
                if hasattr(v, 'isoformat'):
                    calendar_dict[k] = v.isoformat()
                elif isinstance(v, list) and v and hasattr(v[0], 'isoformat'):
                    calendar_dict[k] = [x.isoformat() for x in v]
                else:
                    calendar_dict[k] = str(v)
                    
        return {
            "concall_highlights": concall_items,
            "earnings_calendar": calendar_dict
        }
    except Exception as e:
        return {"error": str(e), "concall_highlights": []}

@mcp.tool()
def get_peer_and_sector_comparison(ticker: str, sector: str = "", industry: str = "") -> dict:
    """
    Find top sector/industry peers and fetch their key metrics (P/E, P/B, OPM, ROE, Market Cap, Growth)
    to assess if the target company is outperforming or lagging its peers and the broader sector.
    """
    try:
        # Find peers list based on sector or fallback
        peers_list = SECTOR_PEERS_MAP.get(sector, [])
        if not peers_list and industry:
            for k, v in SECTOR_PEERS_MAP.items():
                if k.lower() in industry.lower() or industry.lower() in k.lower():
                    peers_list = v
                    break
                    
        if not peers_list:
            # General top Indian large-cap fallback peers
            peers_list = ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "LT.NS"]
            
        # Filter out the target ticker itself and take top 4 peers
        clean_target = ticker.upper()
        active_peers = [p for p in peers_list if p.upper() != clean_target][:4]
        
        peer_metrics = []
        for peer in active_peers:
            try:
                p_stock = yf.Ticker(peer)
                p_info = p_stock.info
                peer_metrics.append({
                    "ticker": peer,
                    "name": p_info.get("shortName") or p_info.get("longName") or peer,
                    "current_price": p_info.get("currentPrice") or p_info.get("regularMarketPrice"),
                    "market_cap_cr": (p_info.get("marketCap", 0) or 0) / 1e7,
                    "pe_ratio": p_info.get("trailingPE"),
                    "pb_ratio": p_info.get("priceToBook"),
                    "operating_margin": p_info.get("operatingMargins"),
                    "return_on_equity": p_info.get("returnOnEquity"),
                    "revenue_growth": p_info.get("revenueGrowth")
                })
            except Exception:
                continue
                
        return {
            "sector": sector,
            "industry": industry,
            "peers": peer_metrics
        }
    except Exception as e:
        return {"error": str(e), "peers": []}

@mcp.tool()
def get_dividends_history(ticker: str) -> list:
    """Get a list of historical dividend payouts for the given ticker."""
    try:
        stock = yf.Ticker(ticker)
        divs = stock.dividends
        if divs.empty:
            return []
        last_divs = divs.tail(10)
        return [{"date": str(date)[:10], "amount": float(amount)} for date, amount in last_divs.items()]
    except Exception as e:
        return []

if __name__ == "__main__":
    mcp.run()
