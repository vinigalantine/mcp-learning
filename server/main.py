import logging
# from fastapi import FastAPI, HTTPException
from mcp.server.fastmcp import FastMCP
from schemas import WeatherRequest, WeatherResponse
from tools import get_weather as _get_weather

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

mcp = FastMCP(name="weather-server")

@mcp.tool()
def get_weather(request: WeatherRequest) -> WeatherResponse:
    """
    Call the get_weather tool

    Args:
        payload (WeatherRequest): The information needed for the tool
    """
    logger.info(f"[MCP] Tool called: get_weather | Input: city={request.city}")
    
    result = _get_weather(request.city)
    
    logger.info(f"[MCP] Tool result: {result}")
    
    return result
       
if __name__ == "__main__":
    mcp.run()