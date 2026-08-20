import os
import sys
import json
import asyncio
import logging
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logger = logging.getLogger("mcp_client")
logging.basicConfig(level=logging.INFO)

class MCPStockClient:
    def __init__(self):
        current_dir = os.path.dirname(os.path.abspath(__file__))
        server_path = os.path.join(current_dir, "mcp_server.py")
        
        self.server_params = StdioServerParameters(
            command=sys.executable,
            args=["-u", server_path],
            env=os.environ.copy()
        )

    async def fetch_stock_report_data(self, ticker: str) -> dict:
        """Connects once and fetches all required stock data points in a single session."""
        logger.info(f"Connecting to MCP server to fetch comprehensive real-time data for '{ticker}'...")
        try:
            async with stdio_client(self.server_params) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    
                    # 1. Company Info
                    logger.info("Calling get_company_info...")
                    info_res = await session.call_tool("get_company_info", arguments={"ticker": ticker})
                    info = json.loads(info_res.content[0].text) if (info_res.content and hasattr(info_res.content[0], 'text')) else {}
                    company_name = info.get("name") or ticker
                    sector = info.get("sector") or ""
                    industry = info.get("industry") or ""
                    
                    # 2. Financial Statements
                    logger.info("Calling get_financial_statements...")
                    fin_res = await session.call_tool("get_financial_statements", arguments={"ticker": ticker})
                    financials = json.loads(fin_res.content[0].text) if (fin_res.content and hasattr(fin_res.content[0], 'text')) else {}
                    
                    # 3. Technical Data
                    logger.info("Calling get_technical_data...")
                    tech_res = await session.call_tool("get_technical_data", arguments={"ticker": ticker})
                    technicals = json.loads(tech_res.content[0].text) if (tech_res.content and hasattr(tech_res.content[0], 'text')) else {}
                    
                    # 4. Dividends
                    logger.info("Calling get_dividends_history...")
                    div_res = await session.call_tool("get_dividends_history", arguments={"ticker": ticker})
                    dividends = json.loads(div_res.content[0].text) if (div_res.content and hasattr(div_res.content[0], 'text')) else []
                    
                    # 5. Forensic & Fraud Screening
                    logger.info("Calling get_forensic_and_governance_screening...")
                    forensic_res = await session.call_tool("get_forensic_and_governance_screening", arguments={
                        "ticker": ticker,
                        "company_name": company_name
                    })
                    forensics = json.loads(forensic_res.content[0].text) if (forensic_res.content and hasattr(forensic_res.content[0], 'text')) else {}
                    
                    # 6. Management Commentary & Concall Guidance
                    logger.info("Calling get_management_commentary_and_guidance...")
                    mgmt_res = await session.call_tool("get_management_commentary_and_guidance", arguments={
                        "ticker": ticker,
                        "company_name": company_name
                    })
                    management = json.loads(mgmt_res.content[0].text) if (mgmt_res.content and hasattr(mgmt_res.content[0], 'text')) else {}
                    
                    # 7. Peer & Sector Comparison
                    logger.info("Calling get_peer_and_sector_comparison...")
                    peer_res = await session.call_tool("get_peer_and_sector_comparison", arguments={
                        "ticker": ticker,
                        "sector": sector,
                        "industry": industry
                    })
                    peers = json.loads(peer_res.content[0].text) if (peer_res.content and hasattr(peer_res.content[0], 'text')) else {}
                    
                    return {
                        "info": info,
                        "financials": financials,
                        "technicals": technicals,
                        "dividends": dividends,
                        "forensics": forensics,
                        "management": management,
                        "peers": peers
                    }
                    
        except Exception as e:
            logger.error(f"Error communicating with MCP server: {str(e)}")
            return {"error": f"MCP communication error: {str(e)}"}

# Singleton instance
mcp_client = MCPStockClient()

# Test runner
async def test_client():
    client = MCPStockClient()
    data = await client.fetch_stock_report_data("TCS.NS")
    print("Fetch completed successfully!")
    print("Company:", data.get("info", {}).get("name"))
    print("Forensic Alerts Count:", len(data.get("forensics", {}).get("forensic_alerts", [])))
    print("Concall Highlights Count:", len(data.get("management", {}).get("concall_highlights", [])))
    print("Peers Count:", len(data.get("peers", {}).get("peers", [])))

if __name__ == "__main__":
    asyncio.run(test_client())
