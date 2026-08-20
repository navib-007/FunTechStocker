import logging
import numpy as np

logger = logging.getLogger("scorer")
logging.basicConfig(level=logging.INFO)

def get_row_data(statement, possible_keys):
    """Helper to extract a row from financial statements using case-insensitive fallbacks."""
    if not statement:
        return {}
    for key in possible_keys:
        for actual_key in statement.keys():
            if actual_key.lower().strip() == key.lower().strip():
                return statement[actual_key]
    return {}

def calculate_cagr(start_val, end_val, periods):
    """Safely calculate CAGR over N periods."""
    if start_val is None or end_val is None or start_val <= 0 or end_val <= 0 or periods <= 0:
        return None
    try:
        return (end_val / start_val) ** (1 / periods) - 1
    except Exception:
        return None

def compute_financial_metrics(data: dict) -> dict:
    """Extract and compute all required quantitative financial metrics and trends."""
    financials = data.get("financials", {})
    income_statement = financials.get("income_statement", {})
    balance_sheet = financials.get("balance_sheet", {})
    cashflow = financials.get("cashflow", {})
    info = data.get("info", {})
    
    # 1. Extract keys from statements
    # Revenue fallback
    revenue_dict = get_row_data(income_statement, ["Total Revenue", "Revenue", "Operating Revenue"])
    # Net Income fallback
    net_income_dict = get_row_data(income_statement, ["Net Income", "Net Income Common Stockholders", "Net Income Continuous Operations"])
    # Operating Income fallback
    operating_income_dict = get_row_data(income_statement, ["Operating Income", "Operating Income or Loss", "EBIT"])
    # Gross Profit fallback
    gross_profit_dict = get_row_data(income_statement, ["Gross Profit"])
    
    # Total Debt
    total_debt_dict = get_row_data(balance_sheet, ["Total Debt", "Long Term Debt", "Short Long Term Debt"])
    # Equity
    equity_dict = get_row_data(balance_sheet, ["Stockholders Equity", "Total Stockholders Equity"])
    # Total Assets
    assets_dict = get_row_data(balance_sheet, ["Total Assets"])
    # Current Liabilities
    current_liab_dict = get_row_data(balance_sheet, ["Total Current Liabilities", "Current Liabilities"])
    # Cash
    cash_dict = get_row_data(balance_sheet, ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments", "Cash"])
    
    # Free Cash Flow
    fcf_dict = get_row_data(cashflow, ["Free Cash Flow"])
    # Operating Cash Flow
    ocf_dict = get_row_data(cashflow, ["Operating Cash Flow", "Cash Flow From Operating Activities"])
    # Capex
    capex_dict = get_row_data(cashflow, ["Capital Expenditure", "Net PPE Purchase And Sale"])
    # Depreciation & Amortization (for EBITDA calculation)
    da_dict = get_row_data(cashflow, ["Depreciation And Amortization", "Depreciation & Amortization"])
    
    # Sort dates to ensure chronological order (ascending)
    dates = sorted(list(revenue_dict.keys())) if revenue_dict else []
    # If dates list is empty, find dates from other tables
    if not dates and net_income_dict:
        dates = sorted(list(net_income_dict.keys()))
        
    metrics_by_year = []
    
    for date in dates:
        # Helper to get value for date
        def val(d, date_str):
            v = d.get(date_str)
            return float(v) if v is not None else None
            
        rev = val(revenue_dict, date)
        net_inc = val(net_income_dict, date)
        op_inc = val(operating_income_dict, date)
        gross_prof = val(gross_profit_dict, date)
        
        debt = val(total_debt_dict, date)
        eq = val(equity_dict, date)
        assets = val(assets_dict, date)
        curr_liab = val(current_liab_dict, date)
        cash = val(cash_dict, date)
        
        fcf = val(fcf_dict, date)
        ocf = val(ocf_dict, date)
        capex = val(capex_dict, date)
        da = val(da_dict, date)
        
        # Standardize Capex (usually negative in CF statement)
        if capex is not None:
            capex_abs = abs(capex)
        else:
            capex_abs = 0.0
            
        # Calculate FCF if missing but OCF is available
        if fcf is None and ocf is not None:
            fcf = ocf - capex_abs
            
        # 1. Profitability Margins
        gross_margin = (gross_prof / rev) if (rev and gross_prof is not None) else None
        operating_margin = (op_inc / rev) if (rev and op_inc is not None) else None
        net_margin = (net_inc / rev) if (rev and net_inc is not None) else None
        
        # 2. Debt Ratios
        debt_to_equity = (debt / eq) if (eq and debt is not None) else None
        
        # EBITDA estimation
        ebitda = None
        if op_inc is not None:
            ebitda = op_inc + (da if da is not None else 0.0)
        debt_to_ebitda = (debt / ebitda) if (ebitda and debt is not None) else None
        
        # Interest coverage proxy: we'll check if interest expense is in statements,
        # otherwise we skip or use a generic indicator
        
        # 3. Efficiency Ratios (ROIC & ROCE)
        # ROCE = EBIT / (Total Assets - Current Liabilities)
        capital_employed = (assets - curr_liab) if (assets is not None and curr_liab is not None) else None
        if capital_employed is None and eq is not None:
            # Fallback: Capital Employed = Equity + Debt
            capital_employed = eq + (debt if debt is not None else 0.0)
            
        roce = (op_inc / capital_employed) if (op_inc is not None and capital_employed) else None
        
        # ROIC = Operating Income * (1 - 0.25) / (Debt + Equity - Cash)
        # NOPAT (Net Operating Profit After Tax) assuming 25% tax rate
        nopat = (op_inc * 0.75) if op_inc is not None else None
        invested_capital = None
        if eq is not None:
            invested_capital = eq + (debt if debt is not None else 0.0) - (cash if cash is not None else 0.0)
            
        roic = (nopat / invested_capital) if (nopat is not None and invested_capital and invested_capital > 0) else None
        
        metrics_by_year.append({
            "date": date,
            "revenue": rev,
            "net_income": net_inc,
            "operating_income": op_inc,
            "gross_profit": gross_prof,
            "gross_margin": gross_margin,
            "operating_margin": operating_margin,
            "net_margin": net_margin,
            "total_debt": debt,
            "total_equity": eq,
            "cash_equivalents": cash,
            "free_cash_flow": fcf,
            "debt_to_equity": debt_to_equity,
            "debt_to_ebitda": debt_to_ebitda,
            "roce": roce,
            "roic": roic
        })
        
    return {
        "dates": dates,
        "metrics": metrics_by_year
    }

def score_stock(data: dict, quant_metrics: dict, ai_scores: dict) -> dict:
    """
    Score the stock across 10 categories (out of 100).
    60% weight is given to quantitative metrics, 40% to qualitative AI analysis.
    """
    scores = {}
    metrics = quant_metrics.get("metrics", [])
    info = data.get("info", {})
    
    # Ensure we have data to calculate
    latest = metrics[-1] if metrics else {}
    oldest = metrics[0] if len(metrics) > 1 else {}
    periods = len(metrics) - 1
    
    # 1. Fundamental growth (CAGR of Revenue & Net Profit)
    rev_cagr = calculate_cagr(oldest.get("revenue"), latest.get("revenue"), periods) if periods > 0 else None
    prof_cagr = calculate_cagr(oldest.get("net_income"), latest.get("net_income"), periods) if periods > 0 else None
    
    fundamental_score = 5 # default
    if rev_cagr is not None and prof_cagr is not None:
        cagr_avg = (rev_cagr + prof_cagr) / 2
        if cagr_avg >= 0.20: fundamental_score = 10
        elif cagr_avg >= 0.15: fundamental_score = 9
        elif cagr_avg >= 0.10: fundamental_score = 8
        elif cagr_avg >= 0.05: fundamental_score = 6
        elif cagr_avg >= 0: fundamental_score = 4
        else: fundamental_score = 2
    scores["fundamentals"] = fundamental_score
    
    # 2. Valuation (P/E & P/B vs general benchmarks)
    pe = info.get("trailing_pe")
    pb = info.get("price_to_book")
    val_score = 5
    if pe is not None:
        if pe < 15: val_score = 10
        elif pe < 25: val_score = 8
        elif pe < 40: val_score = 6
        elif pe < 60: val_score = 4
        else: val_score = 2
    scores["valuation"] = val_score
    
    # 3. Profitability (ROIC / ROCE average)
    roic = latest.get("roic")
    roce = latest.get("roce")
    prof_score = 5
    vals = [v for v in [roic, roce] if v is not None]
    if vals:
        avg_val = sum(vals) / len(vals)
        if avg_val >= 0.25: prof_score = 10
        elif avg_val >= 0.20: prof_score = 9
        elif avg_val >= 0.15: prof_score = 8
        elif avg_val >= 0.10: prof_score = 6
        elif avg_val >= 0.05: prof_score = 4
        else: prof_score = 2
    scores["profitability"] = prof_score
    
    # 4. Balance Sheet Durability (Debt/Equity & Debt/EBITDA)
    de = latest.get("debt_to_equity")
    de_ebitda = latest.get("debt_to_ebitda")
    bs_score = 5
    if de is not None:
        if de <= 0.1: bs_score = 10
        elif de <= 0.5: bs_score = 9
        elif de <= 1.0: bs_score = 7
        elif de <= 2.0: bs_score = 5
        else: bs_score = 2
    # Adjust for debt-to-ebitda if available
    if de_ebitda is not None and bs_score > 5:
        if de_ebitda > 3.0:
            bs_score = max(3, bs_score - 2) # Penalize high leverage relative to earnings
    scores["balance_sheet"] = bs_score
    
    # 5. Margin Stability & Expansion
    gm = latest.get("gross_margin")
    om = latest.get("operating_margin")
    margin_score = 5
    if om is not None:
        if om >= 0.25: margin_score = 10
        elif om >= 0.15: margin_score = 8
        elif om >= 0.10: margin_score = 6
        elif om >= 0.05: margin_score = 4
        else: margin_score = 2
    scores["margins"] = margin_score
    
    # 6. Dividends & Shareholder Returns
    div_yield = info.get("dividend_yield")
    div_score = 5
    if div_yield is not None:
        # Annualized dividend yield
        if div_yield >= 0.03: div_score = 10
        elif div_yield >= 0.015: div_score = 8
        elif div_yield >= 0.005: div_score = 6
        else: div_score = 4
    else:
        div_score = 4
    scores["dividends"] = div_score
    
    # 7. Technical Strength (RSI & DMA Trend)
    rsi = data.get("technicals", {}).get("rsi_14")
    fifty_dma = data.get("technicals", {}).get("fifty_dma")
    two_hundred_dma = data.get("technicals", {}).get("two_hundred_dma")
    curr_price = info.get("current_price")
    
    tech_score = 5
    # Standard technical trend: Golden cross / price above DMA
    if curr_price and fifty_dma and two_hundred_dma:
        if curr_price > fifty_dma and fifty_dma > two_hundred_dma:
            tech_score = 9 # Strong uptrend
        elif curr_price < fifty_dma and fifty_dma < two_hundred_dma:
            tech_score = 3 # Strong downtrend
        else:
            tech_score = 6 # Consolidating
            
    # Adjust for RSI extremes
    if rsi is not None:
        if rsi > 80:
            tech_score = max(4, tech_score - 2) # Overbought warning
        elif rsi < 20:
            tech_score = min(8, tech_score + 2) # Oversold potential bounce
    scores["technical_strength"] = tech_score

    # 8. Peer Comparison (Dummy score for POC, we will rank in frontend or just score standard)
    # Typically comparison of ROIC and P/E against peers
    scores["peer_comparison"] = ai_scores.get("peer_comparison_score", 7)
    
    # 9. Moat, Megatrends & Growth Outlook (From AI Analysis)
    scores["moat_megatrends"] = ai_scores.get("moat_megatrends_score", 7)
    
    # 10. Governance, Compliance & Shareholder Alignment (From AI Analysis)
    scores["governance_compliance"] = ai_scores.get("governance_compliance_score", 7)
    
    # Compute Weighted Average Score out of 100
    # Let's say all 10 categories are weighted out of 10 points
    total_score = sum(scores.values())
    
    # Determine rating
    if total_score >= 75:
        verdict = "🟢 Strong Buy"
        color = "green"
    elif total_score >= 60:
        verdict = "🟡 Buy/Hold"
        color = "yellow"
    elif total_score >= 45:
        verdict = "🟠 Hold"
        color = "orange"
    else:
        verdict = "🔴 Avoid"
        color = "red"
        
    return {
        "category_scores": scores,
        "total_score": total_score,
        "verdict": verdict,
        "color": color,
        "metrics_summary": {
            "revenue_cagr": rev_cagr,
            "net_income_cagr": prof_cagr,
            "latest_pe": pe,
            "latest_pb": pb,
            "latest_roic": roic,
            "latest_roce": roce,
            "latest_de": de,
            "latest_fcf": latest.get("free_cash_flow"),
            "latest_op_margin": om
        }
    }
