"""MCP server: lets Claude Desktop, Cursor or any MCP client call FieldNote tools.
Run: python mcp_server.py   (stdio). Needs `pip install mcp`."""
from mcp.server.fastmcp import FastMCP
from app import bms
from app.agents import view

mcp = FastMCP("fieldnote-ai")

@mcp.tool()
def analyze_bms(rows: list[dict]) -> dict:
    """Superheat and subcooling for R-410A from rows with suction_psig, suction_temp_f, discharge_psig, liquid_temp_f."""
    return bms.analyze(rows)

@mcp.tool()
def search_manuals(query: str, k: int = 5) -> list[dict]:
    """Late-fusion search across ingested manuals, job photos and support calls. Returns cited snippets."""
    from app import retrieval
    return [{"cite": view(h)["cite"], "text": h["payload"].get("text", "")[:600], "score": round(h["score"], 4)}
            for h in retrieval.retrieve(query, None, 20, max(1, min(k, 10)))]

if __name__ == "__main__":
    mcp.run()
