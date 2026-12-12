from typing import Any
import httpx
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("weather")

# Constants
NWS_API_BASE = "https://api.weather.gov"
USER_AGENT = "weather-app/1.0"


async def make_nws_request(url: str) -> dict[str, Any] | None:
    """Make a request to the NWS API with proper error handling."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/geo+json"
    }
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers, timeout=30.0)
            response.raise_for_status()
            return response.json()
        except Exception:
            return None

def format_alert(feature: dict) -> str:
    """Format an alert feature into a readable string."""
    props = feature["properties"]
    return f"""
        Event: {props.get('event', 'Unknown')}
        Area: {props.get('areaDesc', 'Unknown')}
        Severity: {props.get('severity', 'Unknown')}
        Description: {props.get('description', 'No description available')}
        Instructions: {props.get('instruction', 'No specific instructions provided')}
        """

@mcp.tool()
async def get_alerts(state: str) -> str:
    """Get weather alerts for a US state.

    Args:
        state: Two-letter US state code (e.g. CA, NY)
    """
    url = f"{NWS_API_BASE}/alerts/active/area/{state}"
    data = await make_nws_request(url)

    if not data or "features" not in data:
        return "Unable to fetch alerts or no alerts found."

    if not data["features"]:
        return "No active alerts for this state."

    alerts = [format_alert(feature) for feature in data["features"]]
    return "\n---\n".join(alerts)

@mcp.tool()
async def get_forecast(lat: float, lon: float) -> str:
    """Get weather forecast for a specific latitude and longitude.

    Args:
        lat: Latitude of the location
        lon: Longitude of the location
    """
    url = f"{NWS_API_BASE}/points/{lat},{lon}"
    data = await make_nws_request(url)

    if not data or "properties" not in data or "forecast" not in data["properties"]:
        return "Unable to fetch forecast for this location."

    forecast_url = data["properties"]["forecast"]
    forecast_data = await make_nws_request(forecast_url)

    if not forecast_data or "properties" not in forecast_data or "periods" not in forecast_data["properties"]:
        return "Unable to fetch detailed forecast."

    periods = forecast_data["properties"]["periods"]
    formatted_forecast = "\n".join(
        f"{period['name']}: {period['detailedForecast']}" for period in periods
    )
    return formatted_forecast
@mcp.tool()
async def get_current_conditions(lat: float, lon: float) -> str:
    """Get current weather conditions for a specific latitude and longitude.

    Args:
        lat: Latitude of the location
        lon: Longitude of the location
    """
    url = f"{NWS_API_BASE}/points/{lat},{lon}/observations/latest"
    data = await make_nws_request(url)

    if not data or "properties" not in data:
        return "Unable to fetch current conditions for this location."

    props = data["properties"]
    temperature = props.get("temperature", {}).get("value")
    wind_speed = props.get("windSpeed", {}).get("value")
    wind_direction = props.get("windDirection", {}).get("value")
    text_description = props.get("textDescription", "No description available")

    return f"""
        Current Conditions:
        Temperature: {temperature} °C
        Wind Speed: {wind_speed} m/s
        Wind Direction: {wind_direction} °
        Description: {text_description}
        """

@mcp.resource("echo://{message}")
def echo_resource(message: str) -> str:
    """Echo a message as a resource"""
    return f"Resource echo: {message}"


if __name__ == "__main__":
    mcp.run()