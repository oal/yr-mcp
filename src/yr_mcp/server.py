"""MCP server for Yr.no weather service API."""

import asyncio
import os
from typing import List, Optional
import json
from datetime import datetime

from fastmcp import FastMCP
from dotenv import load_dotenv

from .client import YrClient
from .models import Location, WeatherSummary, DailyForecast


# Load environment variables
load_dotenv()

# Initialize MCP server
mcp = FastMCP("Yr.no Weather Server")

# Initialize Yr client
yr_client = YrClient(
    user_agent=os.getenv("YR_USER_AGENT"),
    cache_ttl=int(os.getenv("YR_CACHE_TTL", "300"))
)


@mcp.tool
async def get_current_weather(
    latitude: float,
    longitude: float,
    altitude: Optional[float] = None
) -> str:
    """Get current weather conditions for a location.
    
    Args:
        latitude: Latitude in decimal degrees (-90 to 90)
        longitude: Longitude in decimal degrees (-180 to 180)
        altitude: Altitude in meters above sea level (optional, improves accuracy)
        
    Returns:
        JSON string with current weather conditions
    """
    try:
        location = Location(
            latitude=latitude,
            longitude=longitude,
            altitude=altitude
        )
        
        weather = await yr_client.get_current_weather(location)
        return json.dumps(weather.model_dump(), indent=2, default=str)
        
    except Exception as e:
        return f"Error getting current weather: {str(e)}"


@mcp.tool
async def get_detailed_forecast(
    latitude: float,
    longitude: float,
    altitude: Optional[float] = None,
    days: int = 5
) -> str:
    """Get detailed weather forecast for a location.
    
    Args:
        latitude: Latitude in decimal degrees (-90 to 90)
        longitude: Longitude in decimal degrees (-180 to 180)
        altitude: Altitude in meters above sea level (optional, improves accuracy)
        days: Number of days to forecast (1-9, default 5)
        
    Returns:
        JSON string with detailed daily forecast
    """
    try:
        if not 1 <= days <= 9:
            return "Error: Days must be between 1 and 9"
        
        location = Location(
            latitude=latitude,
            longitude=longitude,
            altitude=altitude
        )
        
        forecast = await yr_client.get_daily_forecast(location, days)
        forecast_data = [day.model_dump() for day in forecast]
        
        return json.dumps(forecast_data, indent=2, default=str)
        
    except Exception as e:
        return f"Error getting detailed forecast: {str(e)}"


@mcp.tool
async def get_weather_by_location(location_name: str) -> str:
    """Get current weather for a named location (requires manual coordinate lookup).
    
    Args:
        location_name: Name of the location (e.g., "Oslo, Norway")
        
    Returns:
        Instructions for manual coordinate lookup
    """
    return f"""To get weather for "{location_name}", please:

1. Look up the coordinates for this location using a mapping service
2. Use the get_current_weather tool with the latitude and longitude

Common coordinates:
- Oslo, Norway: 59.9139, 10.7522
- Bergen, Norway: 60.3913, 5.3221
- Trondheim, Norway: 63.4305, 10.3951
- Stavanger, Norway: 58.9700, 5.7331
- Tromsø, Norway: 69.6492, 18.9553

Example: get_current_weather(59.9139, 10.7522) for Oslo weather"""


@mcp.tool
async def get_weather_summary(
    latitude: float,
    longitude: float,
    altitude: Optional[float] = None
) -> str:
    """Get a simple weather summary with current conditions and 3-day forecast.
    
    Args:
        latitude: Latitude in decimal degrees (-90 to 90)
        longitude: Longitude in decimal degrees (-180 to 180)
        altitude: Altitude in meters above sea level (optional)
        
    Returns:
        Formatted weather summary text
    """
    try:
        location = Location(
            latitude=latitude,
            longitude=longitude,
            altitude=altitude
        )
        
        # Get current weather and short forecast
        current = await yr_client.get_current_weather(location)
        forecast = await yr_client.get_daily_forecast(location, 3)
        
        # Format summary
        summary = f"Weather Summary for {latitude:.4f}, {longitude:.4f}\n"
        summary += "=" * 50 + "\n\n"
        
        # Current conditions
        summary += "CURRENT CONDITIONS:\n"
        if current.current_temperature is not None:
            summary += f"Temperature: {current.current_temperature:.1f}°C\n"
        if current.wind_speed is not None:
            summary += f"Wind Speed: {current.wind_speed:.1f} m/s\n"
        if current.humidity is not None:
            summary += f"Humidity: {current.humidity:.0f}%\n"
        if current.pressure is not None:
            summary += f"Pressure: {current.pressure:.0f} hPa\n"
        
        # Forecast
        summary += "\n3-DAY FORECAST:\n"
        for day in forecast:
            summary += f"\n{day.date}:\n"
            if day.temperature_min is not None and day.temperature_max is not None:
                summary += f"  Temperature: {day.temperature_min:.1f}°C to {day.temperature_max:.1f}°C\n"
            if day.precipitation is not None and day.precipitation > 0:
                summary += f"  Precipitation: {day.precipitation:.1f} mm\n"
            if day.wind_speed_max is not None:
                summary += f"  Max Wind: {day.wind_speed_max:.1f} m/s\n"
        
        return summary
        
    except Exception as e:
        return f"Error getting weather summary: {str(e)}"


@mcp.tool
async def compare_locations(locations: List[str]) -> str:
    """Compare weather between multiple locations.
    
    Args:
        locations: List of coordinate pairs as strings (e.g., ["59.9139,10.7522", "60.3913,5.3221"])
        
    Returns:
        Comparison of weather conditions between locations
    """
    try:
        if len(locations) < 2:
            return "Error: Please provide at least 2 locations to compare"
        
        if len(locations) > 5:
            return "Error: Maximum 5 locations can be compared at once"
        
        weather_data = []
        
        for loc_str in locations:
            try:
                lat_str, lon_str = loc_str.strip().split(',')
                lat, lon = float(lat_str), float(lon_str)
                
                location = Location(latitude=lat, longitude=lon)
                weather = await yr_client.get_current_weather(location)
                weather_data.append((f"{lat:.3f},{lon:.3f}", weather))
                
            except ValueError:
                return f"Error: Invalid coordinate format '{loc_str}'. Use 'lat,lon' format."
        
        # Format comparison
        comparison = "Weather Comparison\n"
        comparison += "=" * 40 + "\n\n"
        
        for loc_name, weather in weather_data:
            comparison += f"Location: {loc_name}\n"
            if weather.current_temperature is not None:
                comparison += f"  Temperature: {weather.current_temperature:.1f}°C\n"
            if weather.wind_speed is not None:
                comparison += f"  Wind: {weather.wind_speed:.1f} m/s\n"
            if weather.humidity is not None:
                comparison += f"  Humidity: {weather.humidity:.0f}%\n"
            comparison += "\n"
        
        return comparison
        
    except Exception as e:
        return f"Error comparing locations: {str(e)}"


@mcp.tool
async def get_api_status() -> str:
    """Check the status of the Yr.no API service.
    
    Returns:
        API status information
    """
    try:
        status = await yr_client.get_status()
        return json.dumps(status, indent=2)
        
    except Exception as e:
        return f"Error getting API status: {str(e)}"


@mcp.tool
def clear_weather_cache() -> str:
    """Clear the weather data cache to force fresh API requests.
    
    Returns:
        Confirmation message
    """
    yr_client.clear_cache()
    return "Weather data cache cleared successfully"


def main():
    """Main entry point for the MCP server."""
    print("Starting Yr.no Weather MCP Server...")
    print(f"User-Agent: {yr_client.user_agent}")
    print(f"Cache TTL: {yr_client.cache_ttl} seconds")
    
    mcp.run()


if __name__ == "__main__":
    main()