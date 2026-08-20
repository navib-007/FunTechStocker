import os
import re
import tempfile
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

# Color Palette (Dark Navy & Slate Blue Premium theme)
PRIMARY = colors.HexColor("#1A365D")   # Deep Navy
SECONDARY = colors.HexColor("#2B6CB0") # Slate Blue
TEXT_COLOR = colors.HexColor("#2D3748")# Charcoal
MUTED_TEXT = colors.HexColor("#718096")# Cool Gray
BG_LIGHT = colors.HexColor("#F7FAFC")  # Cool Off-White
BORDER = colors.HexColor("#E2E8F0")    # Light Gray

# Status Colors
GREEN = colors.HexColor("#2F855A")
YELLOW = colors.HexColor("#D69E2E")
RED = colors.HexColor("#C53030")

def format_text(text) -> str:
    """Format markdown text (bolding, bullet points, line breaks) for ReportLab HTML-like paragraphs."""
    if text is None:
        return ""
    if isinstance(text, list):
        text = "\n".join([f"• {str(item)}" if not str(item).startswith("•") else str(item) for item in text])
    elif not isinstance(text, str):
        text = str(text)
        
    # Convert **bold** to <b>bold</b>
    formatted = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    # Convert *italic* to <i>italic</i>
    formatted = re.sub(r'\*(.*?)\*', r'<i>\1</i>', formatted)
    # Convert standard bullet points
    formatted = formatted.replace("•", "&bull;")
    # Convert line breaks
    formatted = formatted.replace("\n", "<br/>")
    return formatted

class NumberedCanvas(canvas.Canvas):
    """Canvas that draws header, footer, and page numbers dynamically in a two-pass render."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []
        self._ticker = "STOCK"

    def set_ticker(self, ticker: str):
        self._ticker = ticker

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_elements(num_pages)
            super().showPage()
        super().save()

    def draw_page_elements(self, page_count):
        self.saveState()
        if self._pageNumber > 1:
            # Header
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(PRIMARY)
            self.drawString(54, 800, "10-YEAR INVESTMENT RESEARCH & QUARTERLY AUDIT")
            self.setFont("Helvetica", 8)
            self.setFillColor(MUTED_TEXT)
            self.drawRightString(541, 800, f"Ticker: {self._ticker}")
            
            # Header divider
            self.setStrokeColor(BORDER)
            self.setLineWidth(0.5)
            self.line(54, 792, 541, 792)
            
            # Footer
            self.line(54, 55, 541, 55)
            self.setFont("Helvetica", 8)
            self.setFillColor(MUTED_TEXT)
            self.drawString(54, 40, "Confidential - Retail Investor Long-Term Research")
            self.drawRightString(541, 40, f"Page {self._pageNumber} of {page_count}")
        self.restoreState()

def create_charts(quant_metrics: dict) -> tuple:
    """Generate Matplotlib charts for the PDF and return their file paths."""
    metrics = quant_metrics.get("metrics", [])
    if not metrics:
        return None, None
        
    dates = [m["date"][:7] for m in metrics]
    revenue = [m["revenue"] / 1e7 if m["revenue"] else 0 for m in metrics]
    net_income = [m["net_income"] / 1e7 if m["net_income"] else 0 for m in metrics]
    roic = [m["roic"] * 100 if m["roic"] else 0 for m in metrics]
    op_margin = [m["operating_margin"] * 100 if m["operating_margin"] else 0 for m in metrics]
    
    # Chart 1: Revenue & Profit Trend
    fd_rev, rev_path = tempfile.mkstemp(suffix=".png")
    os.close(fd_rev)
    
    fig, ax1 = plt.subplots(figsize=(6, 2.2))
    color = '#2B6CB0'
    ax1.set_xlabel('Financial Period', color='#2D3748', fontsize=8)
    ax1.set_ylabel('Revenue (INR Cr)', color=color, fontsize=8)
    bars = ax1.bar(dates, revenue, color=color, alpha=0.6, width=0.4, label='Revenue')
    ax1.tick_params(axis='y', labelcolor=color, labelsize=7)
    ax1.tick_params(axis='x', labelsize=7)
    
    ax2 = ax1.twinx()
    color = '#C53030'
    ax2.set_ylabel('Net Profit (INR Cr)', color=color, fontsize=8)
    line = ax2.plot(dates, net_income, color=color, marker='o', linewidth=2, label='Net Profit')
    ax2.tick_params(axis='y', labelcolor=color, labelsize=7)
    
    plt.title('Historical Revenue & Net Profit Growth (INR Crores)', fontsize=9.5, fontweight='bold', color='#1A365D')
    fig.tight_layout()
    plt.savefig(rev_path, dpi=300)
    plt.close()
    
    # Chart 2: Profitability & Returns Trend
    fd_prof, prof_path = tempfile.mkstemp(suffix=".png")
    os.close(fd_prof)
    
    fig, ax = plt.subplots(figsize=(6, 2.2))
    ax.plot(dates, roic, color='#2F855A', marker='s', linewidth=2, label='ROIC (%)')
    ax.plot(dates, op_margin, color='#D69E2E', marker='^', linewidth=2, label='Operating Margin (%)')
    ax.set_ylabel('Percentage (%)', fontsize=8, color='#2D3748')
    ax.set_xlabel('Financial Period', fontsize=8, color='#2D3748')
    ax.tick_params(axis='both', labelsize=7)
    ax.legend(loc='upper left', fontsize=7)
    ax.grid(True, linestyle='--', alpha=0.5)
    
    plt.title('Capital Efficiency (ROIC) & Operating Margin Trends (%)', fontsize=9.5, fontweight='bold', color='#1A365D')
    fig.tight_layout()
    plt.savefig(prof_path, dpi=300)
    plt.close()
    
    return rev_path, prof_path

def generate_pdf_report(data: dict, quant_metrics: dict, scored_results: dict, ai_analysis: dict, output_path: str):
    """Generate the comprehensive 5-page ReportLab PDF report."""
    
    info = data.get("info", {})
    ticker = info.get("ticker", "STOCK")
    peers_data = data.get("peers", {})
    quant_summary = scored_results.get("metrics_summary", {})
    
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=54,
        rightMargin=54,
        topMargin=70,
        bottomMargin=70
    )
    
    styles = getSampleStyleSheet()
    
    style_normal = ParagraphStyle(
        'NormalText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12.5,
        textColor=TEXT_COLOR
    )
    
    style_h1 = ParagraphStyle(
        'Heading1_Custom',
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=19,
        textColor=PRIMARY,
        spaceAfter=10
    )
    
    style_h2 = ParagraphStyle(
        'Heading2_Custom',
        fontName='Helvetica-Bold',
        fontSize=10.5,
        leading=14,
        textColor=PRIMARY,
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True
    )
    
    style_score = ParagraphStyle(
        'ScoreText',
        fontName='Helvetica-Bold',
        fontSize=9.5,
        leading=13,
        textColor=colors.white
    )
    
    style_callout = ParagraphStyle(
        'CalloutText',
        fontName='Helvetica-Oblique',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#4A5568")
    )
    
    story = []
    
    # ---------------- PAGE 1: TITLE & EXECUTIVE SUMMARY ----------------
    story.append(Paragraph(f"{info.get('name', 'Company')} — 10-Year Investment Report", style_h1))
    story.append(Paragraph(f"<b>Ticker:</b> {ticker} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Sector:</b> {info.get('sector', 'N/A')} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Industry:</b> {info.get('industry', 'N/A')}", style_normal))
    story.append(Spacer(1, 8))
    
    # Score Summary Banner
    verdict_color = GREEN if scored_results.get("color") == "green" else (YELLOW if scored_results.get("color") == "yellow" else (colors.HexColor("#ED8936") if scored_results.get("color") == "orange" else RED))
    score_table_data = [
        [
            Paragraph(f"<font size=15 color='white'><b>{scored_results.get('total_score')} / 100</b></font>", style_score),
            Paragraph(f"<font size=13 color='white'><b>{scored_results.get('verdict')}</b></font><br/><font size=8 color='white'>10-Year Buy-and-Hold Conviction</font>", style_score)
        ]
    ]
    score_table = Table(score_table_data, colWidths=[120, 367])
    score_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), verdict_color),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
        ('RIGHTPADDING', (0,0), (-1,-1), 12),
    ]))
    story.append(score_table)
    story.append(Spacer(1, 10))
    
    # Company Valuation Snapshot
    story.append(Paragraph("Valuation & Financial Snapshot", style_h2))
    snap_data = [
        ["Current Price:", f"₹{info.get('current_price', 'N/A')}", "Market Cap:", f"₹{(info.get('market_cap', 0) or 0) / 1e7:,.2f} Cr" if info.get('market_cap') else "N/A"],
        ["P/E Ratio:", f"{info.get('trailing_pe', 'N/A'):.2f}x" if info.get('trailing_pe') else "N/A", "P/B Ratio:", f"{info.get('price_to_book', 'N/A'):.2f}x" if info.get('price_to_book') else "N/A"],
        ["52-Week High:", f"₹{info.get('fifty_two_week_high', 'N/A')}", "52-Week Low:", f"₹{info.get('fifty_two_week_low', 'N/A')}"],
        ["Promoter Stake:", f"{(info.get('held_percent_insiders', 0) or 0)*100:.1f}%" if info.get('held_percent_insiders') else "N/A", "Div Yield:", f"{(info.get('dividend_yield', 0) or 0)*100:.2f}%" if info.get('dividend_yield') else "N/A"]
    ]
    snap_table = Table(snap_data, colWidths=[90, 153, 90, 154])
    snap_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), BG_LIGHT),
        ('TEXTCOLOR', (0,0), (-1,-1), TEXT_COLOR),
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTNAME', (2,0), (2,-1), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER),
    ]))
    story.append(snap_table)
    story.append(Spacer(1, 10))
    
    # 10-Year Long-Term Holdability Thesis
    story.append(Paragraph("10-Year Long-Term Holdability Verdict", style_h2))
    story.append(Paragraph(format_text(ai_analysis.get("ten_year_verdict", "N/A")), style_normal))
    
    story.append(PageBreak())
    
    # ---------------- PAGE 2: FORENSIC AUDIT & CONCALL GUIDANCE ----------------
    story.append(Paragraph("Management Integrity, Forensics & Concall Guidance", style_h1))
    
    # Forensic Check Box
    story.append(Paragraph("Quarterly Forensic & Fraud Screening Audit", style_h2))
    forensic_status = ai_analysis.get("forensic_risk_status", "🟢 Clean (Low Forensic Risk)")
    forensic_box = [
        [Paragraph(f"<b>Integrity & Governance Status:</b> {forensic_status}", style_normal)],
        [Paragraph(format_text(ai_analysis.get("management_integrity_forensic", "Clean public regulatory record.")), style_normal)]
    ]
    forensic_table = Table(forensic_box, colWidths=[487])
    forensic_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F0FFF4") if "Clean" in forensic_status else colors.HexColor("#FFFAF0")),
        ('BOX', (0,0), (-1,-1), 1, GREEN if "Clean" in forensic_status else YELLOW),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
    ]))
    story.append(forensic_table)
    story.append(Spacer(1, 10))
    
    # Management Concall Commentary
    story.append(Paragraph("Latest Management Commentary & Concall Guidance", style_h2))
    story.append(Paragraph(format_text(ai_analysis.get("management_commentary_guidance", "N/A")), style_normal))
    story.append(Spacer(1, 10))
    
    # Balance Sheet & Capital Allocation Durability
    story.append(Paragraph("Balance Sheet Durability & Capital Allocation Audit", style_h2))
    story.append(Paragraph(format_text(ai_analysis.get("financial_health_audit", "N/A")), style_normal))
    
    story.append(PageBreak())
    
    # ---------------- PAGE 3: MOAT & MEGATRENDS DEEP DIVE ----------------
    story.append(Paragraph("Competitive Moat & 10-Year Secular Megatrends", style_h1))
    
    # Moat Deep Dive
    story.append(Paragraph("1. Unaccessible Moat & Pricing Power", style_h2))
    story.append(Paragraph(format_text(ai_analysis.get("moat_analysis", "N/A")), style_normal))
    story.append(Spacer(1, 10))
    
    # Megatrends & TAM
    story.append(Paragraph("2. Secular Megatrends & Total Addressable Market (TAM)", style_h2))
    story.append(Paragraph(format_text(ai_analysis.get("megatrends_tam", "N/A")), style_normal))
    
    story.append(PageBreak())
    
    # ---------------- PAGE 4: PEER MATRIX & KEY RISKS ----------------
    story.append(Paragraph("Peer Benchmarking & Key Investment Risks", style_h1))
    
    # Peer Benchmarking Table
    story.append(Paragraph("Peer Benchmarking Matrix", style_h2))
    peer_list = peers_data.get("peers", [])
    if peer_list:
        peer_headers = ["Company", "Price (₹)", "P/E", "P/B", "OP Margin", "ROE"]
        peer_rows = [peer_headers]
        
        target_pe = f"{info.get('trailing_pe'):.1f}x" if info.get('trailing_pe') else "N/A"
        target_pb = f"{info.get('price_to_book'):.1f}x" if info.get('price_to_book') else "N/A"
        target_opm = f"{quant_summary.get('latest_op_margin')*100:.1f}%" if quant_summary.get('latest_op_margin') is not None else "N/A"
        target_roe = f"{quant_summary.get('latest_roce')*100:.1f}%" if quant_summary.get('latest_roce') is not None else "N/A"
        
        peer_rows.append([
            f"★ {info.get('name', ticker)[:18]}",
            f"₹{info.get('current_price', 0):,.1f}",
            target_pe, target_pb, target_opm, target_roe
        ])
        
        for p in peer_list:
            p_pe = f"{p['pe_ratio']:.1f}x" if p.get('pe_ratio') else "N/A"
            p_pb = f"{p['pb_ratio']:.1f}x" if p.get('pb_ratio') else "N/A"
            p_opm = f"{p['operating_margin']*100:.1f}%" if p.get('operating_margin') else "N/A"
            p_roe = f"{p['return_on_equity']*100:.1f}%" if p.get('return_on_equity') else "N/A"
            peer_rows.append([
                p['name'][:18],
                f"₹{p.get('current_price', 0):,.1f}" if p.get('current_price') else "N/A",
                p_pe, p_pb, p_opm, p_roe
            ])
            
        peer_table = Table(peer_rows, colWidths=[150, 70, 60, 60, 77, 70])
        peer_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), PRIMARY),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('BACKGROUND', (0,1), (-1,1), colors.HexColor("#EBF8FF")),
            ('FONTNAME', (0,1), (-1,1), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 8),
            ('ALIGN', (1,0), (-1,-1), 'CENTER'),
            ('GRID', (0,0), (-1,-1), 0.5, BORDER),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]))
        story.append(peer_table)
    story.append(Spacer(1, 10))
    
    # Peer Outperformance Analysis
    story.append(Paragraph("Sector & Peer Outperformance Assessment", style_h2))
    story.append(Paragraph(format_text(ai_analysis.get("peer_sector_outperformance", "Company matches industry averages.")), style_normal))
    story.append(Spacer(1, 10))
    
    # Key Risks to Monitor
    story.append(Paragraph("Key Quarterly Risks to Monitor", style_h2))
    story.append(Paragraph(format_text(ai_analysis.get("key_risks_to_monitor", "N/A")), style_normal))
    
    story.append(PageBreak())
    
    # ---------------- PAGE 5: FINANCIAL CHARTS & SCORE MATRIX ----------------
    story.append(Paragraph("Financial Statement Trends & Scoring Matrix", style_h1))
    
    rev_chart, prof_chart = create_charts(quant_metrics)
    if rev_chart:
        story.append(Image(rev_chart, width=400, height=145))
        story.append(Spacer(1, 6))
    if prof_chart:
        story.append(Image(prof_chart, width=400, height=145))
        story.append(Spacer(1, 8))
        
    # Historical Indicators Table
    story.append(Paragraph("Historical Financial Statements (Past 4-5 Periods)", style_h2))
    headers = ["Metric / Date"]
    metrics_list = quant_metrics.get("metrics", [])
    for m in metrics_list:
        headers.append(m["date"][:7])
        
    row_rev = ["Revenue (Cr)"]
    row_profit = ["Net Profit (Cr)"]
    row_margin = ["Operating Margin"]
    row_de = ["Debt-to-Equity"]
    row_roic = ["ROIC (%)"]
    
    for m in metrics_list:
        row_rev.append(f"{m['revenue']/1e7:,.1f}" if m['revenue'] else "N/A")
        row_profit.append(f"{m['net_income']/1e7:,.1f}" if m['net_income'] else "N/A")
        row_margin.append(f"{m['operating_margin']*100:.1f}%" if m['operating_margin'] is not None else "N/A")
        row_de.append(f"{m['debt_to_equity']:.2f}" if m['debt_to_equity'] is not None else "N/A")
        row_roic.append(f"{m['roic']*100:.1f}%" if m['roic'] is not None else "N/A")
        
    fin_table_data = [headers, row_rev, row_profit, row_margin, row_de, row_roic]
    col_w = 487 / len(fin_table_data[0])
    fin_table = Table(fin_table_data, colWidths=[col_w]*len(fin_table_data[0]))
    fin_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 7.5),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('ALIGN', (0,0), (0,-1), 'LEFT'),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT])
    ]))
    story.append(fin_table)
    story.append(Spacer(1, 8))
    
    # Category score matrix
    category_names = {
        "fundamentals": "Fundamental Growth & CAGR",
        "valuation": "Valuation Multiples Feasibility",
        "profitability": "Capital Efficiency (ROIC/ROCE)",
        "balance_sheet": "Balance Sheet Debt & Durability",
        "margins": "Operating Margins & Pricing Power",
        "dividends": "Dividends & Shareholder Returns",
        "technical_strength": "Technical Price Momentum",
        "peer_comparison": "Peer & Sector Outperformance",
        "moat_megatrends": "Unaccessible Moat & TAM",
        "governance_compliance": "Forensics & Governance Safety"
    }
    
    story.append(Paragraph("10-Category Score Breakdown (Out of 10)", style_h2))
    scores = scored_results.get("category_scores", {})
    score_rows = []
    keys_list = list(category_names.keys())
    for i in range(0, len(keys_list), 2):
        k1, k2 = keys_list[i], keys_list[i+1]
        score_rows.append([
            category_names[k1], f"{scores.get(k1, 5)} / 10",
            category_names[k2], f"{scores.get(k2, 5)} / 10"
        ])
        
    score_table_break = Table(score_rows, colWidths=[180, 63, 180, 64])
    score_table_break.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), BG_LIGHT),
        ('FONTNAME', (1,0), (1,-1), 'Helvetica-Bold'),
        ('FONTNAME', (3,0), (3,-1), 'Helvetica-Bold'),
        ('ALIGN', (1,0), (1,-1), 'CENTER'),
        ('ALIGN', (3,0), (3,-1), 'CENTER'),
        ('FONTSIZE', (0,0), (-1,-1), 7.5),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(score_table_break)
    story.append(Spacer(1, 8))
    
    # Disclaimer Box
    disclaimer_data = [[
        Paragraph("<b>Quarterly Review Disclosures:</b><br/>"
                  "This report is compiled for personal long-term investment monitoring and educational purposes. "
                  "It incorporates real-time news, public filings, and automated quantitative metrics. Not registered financial advice. "
                  "SEBI guidelines apply.", style_callout)
    ]]
    disclaimer_table = Table(disclaimer_data, colWidths=[487])
    disclaimer_table.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(disclaimer_table)
    
    # Build Document
    canvasmaker = lambda *args, **kwargs: NumberedCanvas(*args, **kwargs)
    def on_page(canv, doc_obj):
        canv.set_ticker(ticker)
    doc.build(story, canvasmaker=canvasmaker, onFirstPage=on_page, onLaterPages=on_page)
    
    # Clean up charts
    try:
        if rev_chart and os.path.exists(rev_chart): os.remove(rev_chart)
        if prof_chart and os.path.exists(prof_chart): os.remove(prof_chart)
    except Exception:
        pass
