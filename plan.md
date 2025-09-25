# Yr.no Weather MCP Server Implementation Plan

## Project Overview

This MCP (Model Context Protocol) server provides access to the Yr.no weather service API through FastMCP, allowing AI assistants to retrieve current weather conditions, forecasts, and comparative weather data for any location worldwide.

## Architecture

### Project Structure
```
yr-mcp/
├── pyproject.toml          # Project configuration with uv
├── src/
│   └── yr_mcp/
│       ├── __init__.py     # Package initialization
│       ├── server.py       # Main MCP server with tools
│       ├── client.py       # HTTP client for Yr.no API
│       └── models.py       # Pydantic data models
├── README.md               # Setup and usage documentation
├── .env.example            # Environment configuration template
└── plan.md                 # This implementation plan
```

### Core Components

#### 1. Data Models (`models.py`)
- **Location**: Coordinate handling with validation
- **WeatherData**: Raw weather measurements
- **WeatherSummary**: Simplified current conditions
- **DailyForecast**: Daily weather predictions
- **LocationForecast**: Complete API response structure

#### 2. HTTP Client (`client.py`)
- **YrClient**: Async HTTP client for Yr.no API
- Features:
  - Response caching (configurable TTL)
  - User-Agent validation and enforcement
  - Error handling for 403/rate limiting
  - Support for both compact and complete endpoints
  - Coordinate validation

#### 3. MCP Server (`server.py`)
- **FastMCP Integration**: Web server with tool definitions
- **Available Tools**:
  - `get_current_weather`: Current conditions for coordinates
  - `get_detailed_forecast`: Multi-day detailed forecast
  - `get_weather_by_location`: Helper for named locations
  - `get_weather_summary`: Formatted summary with forecast
  - `compare_locations`: Side-by-side weather comparison
  - `get_api_status`: API health check
  - `clear_weather_cache`: Cache management

## API Integration Details

### Yr.no API Requirements
- **Base URL**: `https://api.met.no/weatherapi/locationforecast/2.0`
- **Required Headers**: User-Agent (descriptive and unique)
- **Banned User-Agents**: okhttp, Dalvik, fhttp, Java
- **Endpoints Used**:
  - `/compact`: Simplified forecast data
  - `/complete`: Full forecast with all parameters
  - `/status`: API health monitoring

### User-Agent Configuration
The server enforces proper User-Agent headers to comply with Yr.no requirements:
```
Format: "application-name/version (website; contact-email)"
Example: "yr-mcp/1.0 (https://github.com/example/yr-mcp; contact@example.com)"
```

### Response Caching
- Default cache TTL: 300 seconds (5 minutes)
- Cache key: URL + parameters
- Automatic cache invalidation
- Manual cache clearing available

## Implementation Features

### Error Handling
- **403 Forbidden**: User-Agent validation and helpful error messages
- **Network Errors**: Connection timeout and retry logic
- **Data Validation**: Pydantic model validation for all responses
- **Coordinate Validation**: Latitude/longitude bounds checking

### Performance Optimizations
- **Async Operations**: All API calls use async/await
- **Request Caching**: Reduces API calls and improves response times
- **Efficient Endpoints**: Uses compact endpoint when full data not needed
- **Batch Processing**: Multiple location comparisons in single request cycle

### Data Processing
- **Temperature Aggregation**: Daily min/max calculation
- **Precipitation Summation**: 24-hour accumulation
- **Wind Analysis**: Maximum daily wind speed extraction
- **Time Series Handling**: Proper datetime parsing and timezone handling

## MCP Tools Implemented

### Core Weather Tools
1. **get_current_weather(lat, lon, altitude?)**
   - Returns current temperature, wind, humidity, pressure
   - Uses compact endpoint for efficiency
   - Supports altitude parameter for accuracy

2. **get_detailed_forecast(lat, lon, altitude?, days?)**
   - Multi-day forecast (1-9 days)
   - Daily min/max temperatures
   - Precipitation and wind predictions
   - Uses complete endpoint for full data

3. **get_weather_summary(lat, lon, altitude?)**
   - Human-readable formatted output
   - Current conditions + 3-day forecast
   - Ideal for conversational interfaces

### Utility Tools
4. **get_weather_by_location(name)**
   - Helper for named locations
   - Provides coordinate lookup guidance
   - Includes common Norwegian city coordinates

5. **compare_locations(coordinates[])**
   - Side-by-side weather comparison
   - Supports up to 5 locations
   - Formatted comparison output

6. **get_api_status()**
   - Yr.no API health monitoring
   - Service availability check
   - Debugging assistance

7. **clear_weather_cache()**
   - Manual cache management
   - Force fresh data retrieval
   - Useful for debugging

## Setup and Configuration

### Dependencies
- **fastmcp**: MCP server framework
- **httpx**: Async HTTP client
- **pydantic**: Data validation and serialization
- **python-dotenv**: Environment variable management

### Environment Variables
```bash
YR_USER_AGENT="your-app/1.0 (https://your-domain.com; your-email@example.com)"
YR_CACHE_TTL=300  # Cache duration in seconds
```

### Installation Commands
```bash
# Initialize project with uv
uv init --name yr-mcp

# Install dependencies
uv pip install -e .

# Run MCP server
uv run fastmcp run src/yr_mcp/server.py

# Or direct execution
uv run python src/yr_mcp/server.py
```

## Usage Examples

### Basic Weather Query
```python
# Get current weather for Oslo, Norway
result = await get_current_weather(59.9139, 10.7522)
```

### Detailed Forecast
```python
# Get 7-day forecast with altitude
result = await get_detailed_forecast(59.9139, 10.7522, altitude=100, days=7)
```

### Location Comparison
```python
# Compare weather in multiple cities
result = await compare_locations([
    "59.9139,10.7522",  # Oslo
    "60.3913,5.3221",   # Bergen
    "63.4305,10.3951"   # Trondheim
])
```

## Integration with AI Assistants

The MCP server provides structured weather data that AI assistants can use to:
- Answer weather-related questions
- Provide travel recommendations
- Compare conditions between locations
- Generate weather reports and summaries
- Assist with outdoor activity planning

## Compliance and Best Practices

### API Usage Guidelines
- Respectful caching to minimize API calls
- Proper User-Agent identification
- Error handling for service interruptions
- No abuse of rate limits

### Data Accuracy
- Altitude parameter usage for precision
- Timezone-aware datetime handling
- Proper unit conversions and formatting
- Validation of coordinate inputs

### Security Considerations
- Environment variable configuration
- No hardcoded credentials
- Input validation and sanitization
- Error message sanitization

## Future Enhancements

### Potential Additions
- Geocoding integration for location name lookup
- Weather alerts and warnings
- Historical weather data (where available)
- Weather map and radar integration
- Multiple location monitoring
- Webhook notifications for weather changes

### Performance Improvements
- Redis caching for production deployments
- Request rate limiting and queuing
- Metric collection and monitoring
- API response compression

This implementation provides a robust, production-ready MCP server for weather data access while respecting the Yr.no API terms of service and providing excellent user experience for AI assistants.