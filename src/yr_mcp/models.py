"""Data models for weather data from Yr.no API."""

from datetime import datetime
from typing import Dict, List, Optional, Union
from pydantic import BaseModel, Field


class Location(BaseModel):
    """Geographical location with coordinates."""
    latitude: float = Field(..., ge=-90, le=90, description="Latitude in decimal degrees")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude in decimal degrees")
    altitude: Optional[float] = Field(None, description="Altitude in meters above sea level")


class WeatherData(BaseModel):
    """Weather data point from the API."""
    air_pressure_at_sea_level: Optional[float] = None
    air_temperature: Optional[float] = None
    cloud_area_fraction: Optional[float] = None
    relative_humidity: Optional[float] = None
    wind_from_direction: Optional[float] = None
    wind_speed: Optional[float] = None


class WeatherSymbol(BaseModel):
    """Weather symbol information."""
    symbol_code: str = Field(..., description="Weather symbol code")
    symbol_confidence: Optional[str] = None


class PrecipitationData(BaseModel):
    """Precipitation forecast data."""
    precipitation_amount: Optional[float] = None
    precipitation_amount_max: Optional[float] = None
    precipitation_amount_min: Optional[float] = None
    probability_of_precipitation: Optional[float] = None
    probability_of_thunder: Optional[float] = None


class InstantWeatherData(BaseModel):
    """Instant weather data wrapper."""
    details: WeatherData


class WeatherDetails(BaseModel):
    """Detailed weather information."""
    instant: InstantWeatherData
    next_1_hours: Optional[PrecipitationData] = None
    next_6_hours: Optional[PrecipitationData] = None
    next_12_hours: Optional[PrecipitationData] = None


class TimeseriesEntry(BaseModel):
    """Single timeseries entry from the forecast."""
    time: datetime
    data: WeatherDetails


class ForecastMeta(BaseModel):
    """Metadata about the forecast."""
    updated_at: datetime
    units: Dict[str, str]


class LocationForecast(BaseModel):
    """Complete location forecast response."""
    type: str
    geometry: Dict[str, Union[str, List[float]]]
    properties: Dict[str, Union[ForecastMeta, List[TimeseriesEntry]]]


class WeatherSummary(BaseModel):
    """Simplified weather summary."""
    location: Location
    current_temperature: Optional[float] = None
    weather_symbol: Optional[str] = None
    wind_speed: Optional[float] = None
    wind_direction: Optional[float] = None
    humidity: Optional[float] = None
    pressure: Optional[float] = None
    precipitation: Optional[float] = None
    last_updated: datetime


class DailyForecast(BaseModel):
    """Daily weather forecast summary."""
    date: str
    temperature_min: Optional[float] = None
    temperature_max: Optional[float] = None
    weather_symbol: Optional[str] = None
    precipitation: Optional[float] = None
    wind_speed_max: Optional[float] = None


class WeatherAlert(BaseModel):
    """Weather warning or alert."""
    severity: str
    title: str
    description: str
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None