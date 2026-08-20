import os
import base64
import tempfile
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Import local modules
from backend.mcp_client import mcp_client
from backend.scorer import compute_financial_metrics, score_stock
from backend.ai_analyzer import generate_ai_analysis
from backend.pdf_generator import generate_pdf_report

logger = logging.getLogger("main")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Stock Reporter API", version="1.0.0")

# Enable CORS for standard web requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ReportRequest(BaseModel):
    ticker: str

@app.post("/api/report")
async def generate_report(request: ReportRequest):
    """
    Orchestrate the complete report generation process:
    1. Fetch stock data from Yahoo Finance via local MCP server.
    2. Calculate financial metrics and ratios.
    3. Generate qualitative insights using OpenAI GPT-4o-mini.
    4. Compute overall and category investment scores.
    5. Compile and export a professional PDF report.
    """
    ticker = request.ticker.strip().upper()
    if not ticker:
        raise HTTPException(status_code=400, detail="Ticker is required")
        
    # Auto-append .NS (NSE) if no exchange suffix is specified for Indian stocks
    if "." not in ticker:
        ticker = f"{ticker}.NS"
        logger.info(f"Auto-appended .NS suffix: {ticker}")
        
    logger.info(f"Generating report for ticker: {ticker}")
    
    # Step 1: Fetch data from MCP
    data = await mcp_client.fetch_stock_report_data(ticker)
    if "error" in data or not data.get("info") or "error" in data.get("info", {}):
        err_msg = data.get("error") or data.get("info", {}).get("error", "Unknown error")
        logger.error(f"Failed to fetch stock data: {err_msg}")
        raise HTTPException(
            status_code=404, 
            detail=f"Failed to retrieve data for ticker '{ticker}'. Please ensure it is a valid NSE/BSE ticker (e.g. TCS.NS or 500325.BO). Error: {err_msg}"
        )
        
    info = data.get("info", {})
        
    # Step 2: Compute Quantitative Metrics
    try:
        quant_metrics = compute_financial_metrics(data)
    except Exception as e:
        logger.error(f"Failed to compute quantitative metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Metrics computation error: {str(e)}")
        
    # Get a summary of metrics for prompt
    quant_summary = {}
    if quant_metrics.get("metrics"):
        latest = quant_metrics["metrics"][-1]
        quant_summary = {
            "revenue_cagr": quant_metrics.get("revenue_cagr"),
            "net_income_cagr": quant_metrics.get("net_income_cagr"),
            "latest_pe": info.get("trailing_pe"),
            "latest_pb": info.get("price_to_book"),
            "latest_roic": latest.get("roic"),
            "latest_roce": latest.get("roce"),
            "latest_de": latest.get("debt_to_equity"),
            "latest_op_margin": latest.get("operating_margin")
        }
        
    # Step 3: Generate AI Insights
    logger.info("Generating qualitative insights using OpenAI...")
    ai_analysis = generate_ai_analysis(data, quant_summary)
    
    # Step 4: Score the stock
    logger.info("Calculating stock investment scores...")
    scored_results = score_stock(data, quant_metrics, ai_analysis)
    
    # Step 5: Compile PDF Report
    logger.info("Compiling ReportLab PDF report...")
    try:
        # Create a temporary file to save the PDF
        fd, temp_pdf_path = tempfile.mkstemp(suffix=".pdf")
        os.close(fd) # Close file descriptor so ReportLab can write to it
        
        generate_pdf_report(
            data=data,
            quant_metrics=quant_metrics,
            scored_results=scored_results,
            ai_analysis=ai_analysis,
            output_path=temp_pdf_path
        )
        
        # Build nice filename
        clean_ticker = ticker.replace(".", "_")
        filename = f"Stock_Report_{clean_ticker}.pdf"
        
        logger.info(f"Report successfully generated at: {temp_pdf_path}")
        
        # Read PDF bytes and encode to base64
        with open(temp_pdf_path, "rb") as f:
            pdf_bytes = f.read()
        pdf_base64 = base64.b64encode(pdf_bytes).decode("utf-8")
        
        # Clean up temp file
        try:
            os.remove(temp_pdf_path)
        except Exception:
            pass
            
        logger.info("Report JSON successfully created")
        
        return {
            "ticker": ticker,
            "name": info.get("name"),
            "total_score": scored_results.get("total_score"),
            "verdict": scored_results.get("verdict"),
            "color": scored_results.get("color"),
            "category_scores": scored_results.get("category_scores"),
            "ai_analysis": ai_analysis,
            "filename": filename,
            "pdf_base64": pdf_base64
        }
        
    except Exception as e:
        logger.error(f"PDF Generation failed: {str(e)}")
        # Try to clean up temp file if created
        if 'temp_pdf_path' in locals() and os.path.exists(temp_pdf_path):
            try:
                os.remove(temp_pdf_path)
            except Exception:
                pass
        raise HTTPException(status_code=500, detail=f"PDF generation error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
