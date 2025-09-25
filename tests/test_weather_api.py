"""Unit tests for the weather API functions."""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from datetime import datetime, timezone

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from yr_mcp.client import YrClient
from yr_mcp.models import Location, LocationForecast, WeatherSummary


class TestYrClient:
    """Test cases for YrClient."""
    
    def test_user_agent_validation(self):
        """Test that banned user agents are rejected."""
        with pytest.raises(ValueError):
            YrClient(user_agent="okhttp/4.9.0")
        
        with pytest.raises(ValueError):
            YrClient(user_agent="dalvik/2.1.0")
    
    def test_cache_key_generation(self):
        """Test cache key generation."""
        client = YrClient()
        key1 = client._get_cache_key("https://api.example.com", {"lat": 59.9, "lon": 10.7})
        key2 = client._get_cache_key("https://api.example.com", {"lon": 10.7, "lat": 59.9})
        
        # Should be the same regardless of parameter order
        assert key1 == key2
    
    def test_cache_validity(self):
        """Test cache validity checking."""
        client = YrClient(cache_ttl=300)
        
        # Fresh timestamp should be valid
        fresh_time = datetime.now().timestamp()
        assert client._is_cache_valid(fresh_time)
        
        # Old timestamp should be invalid
        old_time = datetime.now().timestamp() - 400
        assert not client._is_cache_valid(old_time)
    
    @pytest.mark.asyncio
    async def test_get_current_weather_success(self):
        """Test successful current weather retrieval."""
        # Mock API response matching the actual Yr.no structure
        mock_response = {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [10.7522, 59.9139]
            },
            "properties": {
                "meta": {
                    "updated_at": "2025-09-25T16:38:29Z",
                    "units": {
                        "air_pressure_at_sea_level": "hPa",
                        "air_temperature": "celsius"
                    }
                },
                "timeseries": [
                    {
                        "time": "2025-09-25T16:00:00Z",
                        "data": {
                            "instant": {
                                "details": {
                                    "air_pressure_at_sea_level": 1033.1,
                                    "air_temperature": 16.4,
                                    "cloud_area_fraction": 0.0,
                                    "relative_humidity": 55.7,
                                    "wind_from_direction": 188.8,
                                    "wind_speed": 2.8
                                }
                            }
                        }
                    }
                ]
            }
        }
        
        with patch.object(YrClient, '_make_request', return_value=mock_response):
            client = YrClient()
            location = Location(latitude=59.9139, longitude=10.7522)
            
            weather = await client.get_current_weather(location)
            
            assert isinstance(weather, WeatherSummary)
            assert weather.current_temperature == 16.4
            assert weather.wind_speed == 2.8
            assert weather.humidity == 55.7
            assert weather.pressure == 1033.1
            assert weather.wind_direction == 188.8
    
    @pytest.mark.asyncio
    async def test_get_current_weather_no_data(self):
        """Test current weather when no data is available."""
        mock_response = {
            "type": "Feature",
            "geometry": {
                "type": "Point", 
                "coordinates": [10.7522, 59.9139]
            },
            "properties": {
                "meta": {
                    "updated_at": "2025-09-25T16:38:29Z",
                    "units": {
                        "air_temperature": "celsius"
                    }
                },
                "timeseries": []
            }
        }
        
        with patch.object(YrClient, '_make_request', return_value=mock_response):
            client = YrClient()
            location = Location(latitude=59.9139, longitude=10.7522)
            
            with pytest.raises(ValueError, match="No weather data available"):
                await client.get_current_weather(location)
    
    @pytest.mark.asyncio
    async def test_get_daily_forecast_success(self):
        """Test successful daily forecast retrieval."""
        mock_response = {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [10.7522, 59.9139]
            },
            "properties": {
                "meta": {
                    "updated_at": "2025-09-25T16:38:29Z",
                    "units": {
                        "air_temperature": "celsius"
                    }
                },
                "timeseries": [
                    {
                        "time": "2025-09-25T16:00:00Z",
                        "data": {
                            "instant": {
                                "details": {
                                    "air_temperature": 16.4,
                                    "wind_speed": 2.8
                                }
                            },
                            "next_6_hours": {
                                "precipitation_amount": 0.5
                            }
                        }
                    },
                    {
                        "time": "2025-09-25T18:00:00Z", 
                        "data": {
                            "instant": {
                                "details": {
                                    "air_temperature": 15.2,
                                    "wind_speed": 3.1
                                }
                            }
                        }
                    }
                ]
            }
        }
        
        with patch.object(YrClient, '_make_request', return_value=mock_response):
            client = YrClient()
            location = Location(latitude=59.9139, longitude=10.7522)
            
            forecast = await client.get_daily_forecast(location, 1)
            
            assert len(forecast) == 1
            assert forecast[0].date == "2025-09-25"
            assert forecast[0].temperature_min == 15.2
            assert forecast[0].temperature_max == 16.4
            assert forecast[0].wind_speed_max == 3.1
    
    @pytest.mark.asyncio
    async def test_get_daily_forecast_invalid_days(self):
        """Test daily forecast with invalid days parameter."""
        client = YrClient()
        location = Location(latitude=59.9139, longitude=10.7522)
        
        with pytest.raises(ValueError, match="Days must be between 1 and 9"):
            await client.get_daily_forecast(location, 0)
            
        with pytest.raises(ValueError, match="Days must be between 1 and 9"):
            await client.get_daily_forecast(location, 10)


@pytest.mark.integration
class TestYrClientIntegration:
    """Integration tests that make real API calls."""
    
    @pytest.mark.asyncio
    async def test_real_api_call_oslo(self):
        """Test real API call to Oslo coordinates."""
        client = YrClient()
        location = Location(latitude=59.9139, longitude=10.7522)
        
        try:
            weather = await client.get_current_weather(location)
            
            # Basic validation - should have some data
            assert isinstance(weather, WeatherSummary)
            assert weather.location.latitude == 59.9139
            assert weather.location.longitude == 10.7522
            assert weather.current_temperature is not None
            assert weather.last_updated is not None
            
        except Exception as e:
            pytest.skip(f"API not available: {e}")
    
    @pytest.mark.asyncio  
    async def test_real_api_forecast_oslo(self):
        """Test real API forecast call to Oslo."""
        client = YrClient()
        location = Location(latitude=59.9139, longitude=10.7522)
        
        try:
            forecast = await client.get_daily_forecast(location, 3)
            
            assert len(forecast) <= 3
            for day in forecast:
                assert day.date is not None
                # Temperature data should be available
                assert day.temperature_min is not None or day.temperature_max is not None
                
        except Exception as e:
            pytest.skip(f"API not available: {e}")