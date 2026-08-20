import os
import base64
import requests
import streamlit as st
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Page Setup
st.set_page_config(
    page_title="ValuSight — 10-Year Stock Research & Quarterly Review",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling (Deep Navy & Slate Blue Theme)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Outfit', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    .hero-header {
        background: linear-gradient(135deg, #1A365D 0%, #2A4365 50%, #2B6CB0 100%);
        padding: 2.2rem;
        border-radius: 16px;
        color: white;
        margin-bottom: 2rem;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
    }
    .hero-title {
        font-size: 2.2rem;
        font-weight: 800;
        margin: 0 0 0.4rem 0;
        letter-spacing: -0.025em;
    }
    .hero-subtitle {
        font-size: 1.05rem;
        font-weight: 300;
        opacity: 0.9;
        margin: 0;
    }
    
    .metric-card {
        background: rgba(255, 255, 255, 0.95);
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1.2rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        margin-bottom: 1rem;
        transition: transform 0.2s;
    }
    .metric-card:hover {
        transform: translateY(-2px);
        border-color: #CBD5E0;
    }
    
    .score-circle-container {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 1.5rem;
        border-radius: 16px;
        color: white;
        text-align: center;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
    }
    
    .forensic-card {
        padding: 1.2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
    }
    
    .analysis-section {
        background-color: #F8FAFC;
        border-left: 4px solid #2B6CB0;
        padding: 1.2rem 1.6rem;
        border-radius: 0 8px 8px 0;
        margin-bottom: 1.5rem;
        line-height: 1.6;
    }
    
    .stButton>button {
        background: linear-gradient(135deg, #2B6CB0 0%, #1A365D 100%) !important;
        color: white !important;
        border-radius: 8px !important;
        border: none !important;
        padding: 0.5rem 2rem !important;
        font-weight: 600 !important;
        box-shadow: 0 4px 6px -1px rgba(43, 108, 176, 0.3) !important;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.image("https://site.financialmodelingprep.com//images/logo/fmp-new-logo.svg", width=50)
    st.markdown("### **ValuSight Settings**")
    
    openai_env_key = os.getenv("OPENAI_API_KEY", "")
    openai_key_input = st.text_input(
        "OpenAI API Key",
        value=openai_env_key,
        type="password",
        help="Used to generate in-depth qualitative analysis, forensic screening, and concall summaries."
    )
    if openai_key_input:
        os.environ["OPENAI_API_KEY"] = openai_key_input
        
    st.markdown("---")
    st.markdown("""
    **Quarterly Review Framework:**
    1. **Forensic Integrity Check**: Screen SEBI orders, promoter pledge & auditor flags.
    2. **Concall & Guidance**: Leadership demand outlook & margin preservation.
    3. **Peer Outperformance**: Market share gains vs sector competitors.
    4. **Capital Efficiency**: Consistent high ROIC (>15%) and clean debt (<0.5 D/E).
    """)
    st.info("Supported: NSE (`.NS`) and BSE (`.BO`) tickers (e.g. `TCS.NS`, `RELIANCE.NS`, `HDFCBANK.NS`).")

# Main Header
st.markdown("""
<div class="hero-header">
    <h1 class="hero-title">📈 ValuSight: 10-Year Holdability & Quarterly Review</h1>
    <p class="hero-subtitle">Comprehensive institutional-grade research with real-time fundamental, forensic screening, concall guidance & peer benchmarking for Indian equities.</p>
</div>
""", unsafe_allow_html=True)

# Input Section
col_in1, col_in2 = st.columns([3, 1])
with col_in1:
    ticker = st.text_input("Enter NSE/BSE Stock Ticker", placeholder="e.g. TCS, RELIANCE, HDFCBANK, INFY").strip().upper()
with col_in2:
    exchange = st.selectbox("Exchange Suffix", [".NS (NSE)", ".BO (BSE)", "None (already included)"])

if ticker:
    if exchange == ".NS (NSE)" and "." not in ticker:
        ticker = f"{ticker}.NS"
    elif exchange == ".BO (BSE)" and "." not in ticker:
        ticker = f"{ticker}.BO"

# Run Button
if st.button("Generate Detailed Investment Report", use_container_width=True):
    if not ticker:
        st.error("Please enter a valid stock ticker.")
    else:
        with st.status("📊 Analyzing Stock and Running Forensic & Concall Engine...", expanded=True) as status:
            try:
                status.write("📡 Connecting to local MCP Server...")
                backend_url = "http://localhost:8000/api/report"
                
                status.write("🔍 Harvesting 5-yr financials, real-time news, concall commentary & peer metrics...")
                response = requests.post(backend_url, json={"ticker": ticker}, timeout=120)
                
                if response.status_code != 200:
                    error_detail = response.json().get("detail", "Unknown server error")
                    st.error(f"API Error: {error_detail}")
                    status.update(label="Analysis Failed", state="error")
                else:
                    status.write("🧠 Performing forensic fraud screening & GPT-4o-mini concall synthesis...")
                    result = response.json()
                    status.write("🎨 Compiling detailed ReportLab 5-page PDF report...")
                    status.update(label="Comprehensive Analysis Completed!", state="complete")
                    
                    st.session_state["report_data"] = result
            except Exception as e:
                st.error(f"Connection Failed: {str(e)}. Ensure backend is running at http://localhost:8000.")
                status.update(label="Connection Error", state="error")

# Display Results
if "report_data" in st.session_state:
    report = st.session_state["report_data"]
    ai_analysis = report.get("ai_analysis", {})
    
    # Format list fields to strings if model returned lists
    for k, v in list(ai_analysis.items()):
        if isinstance(v, list):
            ai_analysis[k] = "\n\n".join([f"• {x}" if not str(x).startswith("•") else str(x) for x in v])
    
    # 1. Executive Summary & Verdict
    st.markdown("## 🎯 10-Year Conviction & Executive Summary")
    col_ver1, col_ver2 = st.columns([1, 2.5])
    
    v_color = report.get("color", "gray")
    bg_gradient = "linear-gradient(135deg, #2F855A 0%, #22543D 100%)"
    if v_color == "yellow":
        bg_gradient = "linear-gradient(135deg, #D69E2E 0%, #975A16 100%)"
    elif v_color == "orange":
        bg_gradient = "linear-gradient(135deg, #ED8936 0%, #C05621 100%)"
    elif v_color == "red":
        bg_gradient = "linear-gradient(135deg, #E53E3E 0%, #9B2C2C 100%)"
        
    with col_ver1:
        st.markdown(f"""
        <div class="score-circle-container" style="background: {bg_gradient};">
            <span style="font-size: 0.95rem; font-weight: 300; opacity: 0.95;">OVERALL SCORE</span>
            <span style="font-size: 3.2rem; font-weight: 800; margin: 0.4rem 0;">{report.get('total_score')}</span>
            <span style="font-size: 1rem; font-weight: 700; padding: 0.25rem 0.75rem; background: rgba(255,255,255,0.2); border-radius: 30px;">
                {report.get('verdict').split(' ')[-1]}
            </span>
        </div>
        """, unsafe_allow_html=True)
        
        pdf_bytes = base64.b64decode(report.get("pdf_base64", ""))
        st.markdown("<div style='margin-top: 1rem;'></div>", unsafe_allow_html=True)
        st.download_button(
            label="⬇️ Download Detailed 5-Page PDF Report",
            data=pdf_bytes,
            file_name=report.get("filename", "Stock_Report.pdf"),
            mime="application/pdf",
            use_container_width=True
        )
        
    with col_ver2:
        st.markdown(f"### {report.get('name')} ({report.get('ticker')})")
        st.markdown(f"**10-Year Long-Term Holdability Thesis:**")
        st.markdown(ai_analysis.get("ten_year_verdict", "N/A"))
        
    st.markdown("---")
    
    # 2. Forensic Management Check & Concall Guidance
    st.markdown("## 🛡️ Forensic Management Check & Concall Guidance")
    col_mg1, col_mg2 = st.columns(2)
    
    with col_mg1:
        f_status = ai_analysis.get("forensic_risk_status", "🟢 Clean (Low Forensic Risk)")
        card_bg = "#F0FFF4" if "Clean" in f_status else "#FFFAF0"
        border_col = "#2F855A" if "Clean" in f_status else "#D69E2E"
        st.markdown(f"""
        <div class="forensic-card" style="background-color: {card_bg}; border: 1px solid {border_col};">
            <h4 style="margin: 0 0 0.5rem 0; color: #1A365D;">Forensic & Fraud Risk Audit</h4>
            <div style="font-weight: 700; margin-bottom: 0.5rem;">{f_status}</div>
        </div>
        """, unsafe_allow_html=True)
        st.markdown(ai_analysis.get("management_integrity_forensic", "N/A"))
        
    with col_mg2:
        st.markdown(f"""
        <div class="forensic-card" style="background-color: #EBF8FF; border: 1px solid #2B6CB0;">
            <h4 style="margin: 0 0 0.5rem 0; color: #1A365D;">Quarterly Concall Guidance & Commentary</h4>
            <div style="font-weight: 700; margin-bottom: 0.5rem;">Leadership Outlook</div>
        </div>
        """, unsafe_allow_html=True)
        st.markdown(ai_analysis.get("management_commentary_guidance", "N/A"))
        
    st.markdown("---")
    
    # 3. Qualitative Dimensions Tabs
    st.markdown("## 📊 In-Depth Research Dimensions")
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🏰 Unaccessible Moat & Proof Points", 
        "🚀 Megatrends & 10-Yr TAM", 
        "👥 Peer & Sector Outperformance",
        "💰 Balance Sheet & Cash Flow Durability",
        "⚠️ Key Risks to Monitor"
    ])
    
    with tab1:
        st.markdown("<div class='analysis-section'>", unsafe_allow_html=True)
        st.markdown("### Competitive Moat & Pricing Power")
        st.markdown(ai_analysis.get("moat_analysis", "N/A"))
        st.markdown("</div>", unsafe_allow_html=True)
        
    with tab2:
        st.markdown("<div class='analysis-section' style='border-left-color: #2F855A;'>", unsafe_allow_html=True)
        st.markdown("### Secular Industry Megatrends & Total Addressable Market (TAM)")
        st.markdown(ai_analysis.get("megatrends_tam", "N/A"))
        st.markdown("</div>", unsafe_allow_html=True)
        
    with tab3:
        st.markdown("<div class='analysis-section' style='border-left-color: #3182CE;'>", unsafe_allow_html=True)
        st.markdown("### Sector & Peer Outperformance Assessment")
        st.markdown(ai_analysis.get("peer_sector_outperformance", "N/A"))
        st.markdown("</div>", unsafe_allow_html=True)
        
    with tab4:
        st.markdown("<div class='analysis-section' style='border-left-color: #D69E2E;'>", unsafe_allow_html=True)
        st.markdown("### Balance Sheet Durability & Free Cash Flow (FCF)")
        st.markdown(ai_analysis.get("financial_health_audit", "N/A"))
        st.markdown("</div>", unsafe_allow_html=True)
        
    with tab5:
        st.markdown("<div class='analysis-section' style='border-left-color: #E53E3E;'>", unsafe_allow_html=True)
        st.markdown("### Key Quarterly Risks to Monitor")
        st.markdown(ai_analysis.get("key_risks_to_monitor", "N/A"))
        st.markdown("</div>", unsafe_allow_html=True)
        
    st.markdown("---")
    
    # 4. Category Score Breakdown
    st.markdown("## 🔢 10-Category Score Matrix (out of 10)")
    scores = report.get("category_scores", {})
    col_sc1, col_sc2, col_sc3 = st.columns(3)
    
    category_names = {
        "fundamentals": ("Fundamentals & CAGR", "📊"),
        "valuation": ("Valuation Multiples", "🏷️"),
        "profitability": ("ROIC / ROCE Efficiency", "💰"),
        "balance_sheet": ("Balance Sheet Debt Safety", "🛡️"),
        "margins": ("Operating Margins", "📈"),
        "dividends": ("Dividends & Returns", "💵"),
        "technical_strength": ("Technical Momentum", "⚡"),
        "peer_comparison": ("Peer Standing", "👥"),
        "moat_megatrends": ("Moat & TAM Growth", "🏰"),
        "governance_compliance": ("Forensics & Governance", "⚖️")
    }
    
    idx = 0
    for key, (label, emoji) in category_names.items():
        score_val = scores.get(key, 5)
        target_col = col_sc1 if idx % 3 == 0 else (col_sc2 if idx % 3 == 1 else col_sc3)
        with target_col:
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size: 1.3rem; float: right;">{emoji}</div>
                <div style="font-size: 0.82rem; font-weight: 600; color: #718096; text-transform: uppercase;">{label}</div>
                <div style="font-size: 1.5rem; font-weight: 700; color: #1A365D; margin-top: 0.25rem;">{score_val} <font size=3 color="#A0AEC0">/ 10</font></div>
            </div>
            """, unsafe_allow_html=True)
        idx += 1
