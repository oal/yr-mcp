"""HTTP client for Yr.no weather API."""

import logging
import os
from datetime import datetime, timezone
from typing import Dict, List, Optional
import httpx
from pydantic import ValidationError

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from .models import (
    Location,
    LocationForecast,
    WeatherSummary,
    DailyForecast,
    TimeseriesEntry,
    WeatherData,
    PrecipitationData
)


class YrClient:
    """Client for interacting with the Yr.no weather API."""
    
    BASE_URL = "https://api.met.no/weatherapi/locationforecast/2.0"
    
    def __init__(self, user_agent: Optional[str] = None, cache_ttl: int = 300):
        """Initialize the Yr.no client.
        
        Args:
            user_agent: Custom User-Agent string. If None, uses default.
            cache_ttl: Cache time-to-live in seconds.
        """
        self.user_agent = user_agent or self._get_default_user_agent()
        self.cache_ttl = cache_ttl
        self._cache: Dict[str, tuple] = {}  # {url: (response, timestamp)}
        
        # Validate user agent
        banned_agents = ["okhttp", "dalvik", "fhttp", "java"]
        if any(banned in self.user_agent.lower() for banned in banned_agents):
            raise ValueError(f"User-Agent contains banned terms: {self.user_agent}")
    
    def _get_default_user_agent(self) -> str:
        """Get default User-Agent from environment or use fallback."""
        return os.getenv(
            "YR_USER_AGENT",
            "yr-mcp/1.0 (https://github.com/example/yr-mcp; contact@example.com)"
        )
    
    def _get_cache_key(self, url: str, params: Dict) -> str:
        """Generate cache key for request."""
        param_str = "&".join(f"{k}={v}" for k, v in sorted(params.items()))
        return f"{url}?{param_str}"
    
    def _is_cache_valid(self, timestamp: float) -> bool:
        """Check if cached response is still valid."""
        return (datetime.now().timestamp() - timestamp) < self.cache_ttl
    
    async def _make_request(self, endpoint: str, params: Dict) -> Dict:
        """Make HTTP request to Yr.no API with caching."""
        url = f"{self.BASE_URL}/{endpoint}"
        cache_key = self._get_cache_key(url, params)
        
        # Check cache first
        if cache_key in self._cache:
            response, timestamp = self._cache[cache_key]
            if self._is_cache_valid(timestamp):
                return response
        
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json"
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, params=params, headers=headers, timeout=30.0)
                response.raise_for_status()
                
                data = response.json()
                # Cache the response
                self._cache[cache_key] = (data, datetime.now().timestamp())
                return data
                
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 403:
                    raise ValueError(
                        "403 Forbidden: User-Agent may be invalid or banned. "
                        f"Current User-Agent: {self.user_agent}"
                    )
                raise
            except httpx.RequestError as e:
                raise ConnectionError(f"Failed to connect to Yr.no API: {e}")
    
    async def get_forecast(self, location: Location, compact: bool = False) -> LocationForecast:
        """Get weather forecast for a location.
        
        Args:
            location: Location coordinates
            compact: If True, use compact endpoint with fewer parameters
            
        Returns:
            Complete location forecast
        """
        endpoint = "compact" if compact else "complete"
        params = {
            "lat": location.latitude,
            "lon": location.longitude,
        }
        
        if location.altitude is not None:
            params["altitude"] = location.altitude
        
        data = await self._make_request(endpoint, params)
        return LocationForecast(**data)
    
    async def get_current_weather(self, location: Location) -> WeatherSummary:
        """Get current weather conditions.
        
        Args:
            location: Location coordinates
            
        Returns:
            Current weather summary
        """
        try:
            logger.info(f"Getting current weather for {location.latitude}, {location.longitude}")
            forecast = await self.get_forecast(location, compact=True)
            
            # Extract current conditions from the first timeseries entry
            timeseries = forecast.properties.get("timeseries", [])
            if not timeseries:
                logger.error("No timeseries data in forecast response")
                raise ValueError("No weather data available for location")
            
            logger.info(f"Found {len(timeseries)} timeseries entries")
            current = timeseries[0]
            
            # Add null checks for nested data access
            if not hasattr(current, 'data') or not hasattr(current.data, 'instant'):
                logger.error("Missing instant data in timeseries entry")
                raise ValueError("Invalid weather data structure")
            
            instant_data = current.data.instant.details
            logger.debug(f"Instant weather data: temp={instant_data.air_temperature}, wind={instant_data.wind_speed}")
            
            return WeatherSummary(
                location=location,
                current_temperature=instant_data.air_temperature,
                wind_speed=instant_data.wind_speed,
                wind_direction=instant_data.wind_from_direction,
                humidity=instant_data.relative_humidity,
                pressure=instant_data.air_pressure_at_sea_level,
                precipitation=None,  # Not available in instant data
                last_updated=datetime.now(timezone.utc)
            )
            
        except ValidationError as e:
            logger.error(f"Pydantic validation error: {e}")
            raise ValueError(f"Invalid API response format: {e}")
        except AttributeError as e:
            logger.error(f"Data structure error: {e}")
            raise ValueError(f"Unexpected data structure in API response: {e}")
        except Exception as e:
            logger.error(f"Unexpected error getting current weather: {e}")
            raise
    
    async def get_daily_forecast(self, location: Location, days: int = 5) -> List[DailyForecast]:
        """Get daily weather forecast.
        
        Args:
            location: Location coordinates
            days: Number of days to forecast (1-9)
            
        Returns:
            List of daily forecasts
        """
        if not 1 <= days <= 9:
            raise ValueError("Days must be between 1 and 9")
        
        forecast = await self.get_forecast(location, compact=False)
        timeseries = forecast.properties.get("timeseries", [])
        
        # Group by date and find min/max temperatures
        daily_data = {}
        
        for entry in timeseries[:days * 24]:  # Rough estimate of entries per day
            date_str = entry.time.date().isoformat()
            
            if date_str not in daily_data:
                daily_data[date_str] = {
                    "temperatures": [],
                    "precipitation": 0,
                    "wind_speeds": [],
                    "symbol": None
                }
            
            # Add null checks for nested data access
            if hasattr(entry.data, 'instant') and hasattr(entry.data.instant, 'details'):
                temp = entry.data.instant.details.air_temperature
                if temp is not None:
                    daily_data[date_str]["temperatures"].append(temp)
                
                wind = entry.data.instant.details.wind_speed
                if wind is not None:
                    daily_data[date_str]["wind_speeds"].append(wind)
            else:
                logger.warning(f"Missing instant data for timeseries entry at {entry.time}")
            
            # Use first available precipitation data
            if entry.data.next_6_hours and entry.data.next_6_hours.precipitation_amount:
                daily_data[date_str]["precipitation"] += entry.data.next_6_hours.precipitation_amount
        
        # Convert to DailyForecast objects
        daily_forecasts = []
        for date_str, data in list(daily_data.items())[:days]:
            temps = data["temperatures"]
            winds = data["wind_speeds"]
            
            daily_forecasts.append(DailyForecast(
                date=date_str,
                temperature_min=min(temps) if temps else None,
                temperature_max=max(temps) if temps else None,
                precipitation=data["precipitation"] if data["precipitation"] > 0 else None,
                wind_speed_max=max(winds) if winds else None,
                weather_symbol=data["symbol"]
            ))
        
        return daily_forecasts
    
    async def get_status(self) -> Dict:
        """Get API status information."""
        url = f"{self.BASE_URL.replace('locationforecast/2.0', 'status')}"
        headers = {"User-Agent": self.user_agent}
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers, timeout=10.0)
            response.raise_for_status()
            return response.json()
    
    def clear_cache(self):
        """Clear the response cache."""
        self._cache.clear()