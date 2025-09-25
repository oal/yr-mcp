# Yr.no Weather MCP Server

A Model Context Protocol (MCP) server that provides access to weather data from the Norwegian Meteorological Institute's Yr.no API. Built with FastMCP and managed with uv.

## Features

- 🌤️ **Current Weather**: Get real-time weather conditions for any location
- 📅 **Detailed Forecasts**: Up to 9-day weather predictions with hourly data  
- 📊 **Weather Comparisons**: Compare conditions across multiple locations
- 🎯 **High Accuracy**: Optional altitude parameter for precise temperature readings
- ⚡ **Fast Response**: Built-in caching to minimize API calls
- 🔒 **Compliant**: Proper User-Agent handling per Yr.no requirements

## Quick Start

### Prerequisites

- Python 3.10+
- [uv](https://github.com/astral-sh/uv) package manager

### Installation

1. **Setup project**:
   ```bash
   cd yr-mcp
   uv venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

2. **Install dependencies**:
   ```bash
   uv pip install -e .
   ```

3. **Configure User-Agent** (Required):
   ```bash
   cp .env.example .env
   # Edit .env with your application details
   ```

4. **Run the server**:
   ```bash
   python -m yr_mcp.server
   ```

## Configuration

### Environment Variables

Create a `.env` file with:

```bash
# Required: Unique User-Agent for Yr.no API
YR_USER_AGENT="your-app/1.0 (https://your-website.com; your-email@example.com)"

# Optional: Cache duration in seconds (default: 300)
YR_CACHE_TTL=300
```

**Important**: The User-Agent must be descriptive and unique. Avoid generic terms like "python", "bot", or "client".

### User-Agent Requirements

The Yr.no API requires a proper User-Agent header:
- Be unique and descriptive
- Include your application name and version
- Include your website and contact email
- NOT contain banned terms: "okhttp", "dalvik", "fhttp", "java"

Example: `"weather-assistant/2.1 (https://myweatherapp.com; admin@myweatherapp.com)"`

## Available MCP Tools

### Core Weather Tools

#### `get_current_weather(latitude, longitude, altitude?)`
Get current weather conditions for a specific location.

**Parameters**:
- `latitude` (float): Latitude in decimal degrees (-90 to 90)
- `longitude` (float): Longitude in decimal degrees (-180 to 180)  
- `altitude` (float, optional): Altitude in meters above sea level

**Example**:
```python
# Current weather for Oslo, Norway
await get_current_weather(59.9139, 10.7522)
```

#### `get_detailed_forecast(latitude, longitude, altitude?, days?)`
Get detailed weather forecast for multiple days.

**Parameters**:
- `latitude` (float): Latitude in decimal degrees
- `longitude` (float): Longitude in decimal degrees
- `altitude` (float, optional): Altitude in meters
- `days` (int, optional): Number of days to forecast (1-9, default: 5)

#### `get_weather_summary(latitude, longitude, altitude?)`
Get a human-readable weather summary with current conditions and 3-day forecast.

### Utility Tools

#### `get_weather_by_location(location_name)`
Helper tool that provides coordinate lookup guidance for named locations.

#### `compare_locations(locations)`
Compare weather conditions between multiple locations (up to 5).

**Parameters**:
- `locations` (list): List of coordinate strings in "lat,lon" format

#### `get_api_status()`
Check the status of the Yr.no API service.

#### `clear_weather_cache()`
Clear the weather data cache to force fresh API requests.

## Integration with Claude

### Claude Desktop

Add to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "yr-weather": {
      "command": "python",
      "args": ["-m", "yr_mcp.server"],
      "cwd": "/absolute/path/to/yr-mcp",
      "env": {
        "VIRTUAL_ENV": "/absolute/path/to/yr-mcp/.venv"
      }
    }
  }
}
```

**Note**: Replace `/absolute/path/to/yr-mcp` with the actual full path to your yr-mcp directory.

### Claude Code

When using Claude Code, you can run the MCP server in several ways:

#### Method 1: Direct module execution
```bash
python -m yr_mcp.server
```

#### Method 2: Using the script entry point
```bash
yr-mcp
```

#### Method 3: With uv (if preferred)
```bash
uv run python -m yr_mcp.server
```

The server will start and be available for weather queries through the MCP protocol.

## Usage Examples

### Basic Weather Query
```bash
# Get current weather for New York City
get_current_weather(40.7128, -74.0060)
```

### Advanced Forecast
```bash
# 7-day forecast for Bergen, Norway with altitude
get_detailed_forecast(60.3913, 5.3221, altitude=100, days=7)
```

### Location Comparison
```bash
# Compare weather across Scandinavian capitals
compare_locations([
    "59.9139,10.7522",   # Oslo, Norway
    "59.3293,18.0686",   # Stockholm, Sweden  
    "55.6761,12.5683"    # Copenhagen, Denmark
])
```

## Common Coordinates

**Norway**:
- Oslo: `59.9139, 10.7522`
- Bergen: `60.3913, 5.3221`
- Trondheim: `63.4305, 10.3951`
- Stavanger: `58.9700, 5.7331`
- Tromsø: `69.6492, 18.9553`

**Other Nordic Countries**:
- Stockholm: `59.3293, 18.0686`
- Copenhagen: `55.6761, 12.5683`
- Helsinki: `60.1699, 24.9384`
- Reykjavik: `64.1466, -21.9426`

## Troubleshooting

### 403 Forbidden Error
Usually indicates a User-Agent issue:
- Ensure your User-Agent is unique and descriptive
- Avoid banned terms: "okhttp", "dalvik", "fhttp", "java"
- Include your website and contact information

### Connection Errors
- Check internet connection
- Verify Yr.no API status with `get_api_status()`
- Try clearing cache with `clear_weather_cache()`

### Invalid Coordinates
- Latitude: -90 to 90
- Longitude: -180 to 180
- Use decimal degrees format

## Development

### Project Structure
```
yr-mcp/
├── src/yr_mcp/
│   ├── __init__.py     # Package initialization
│   ├── server.py       # MCP server with tools
│   ├── client.py       # Yr.no API client
│   └── models.py       # Data models
├── pyproject.toml      # Project configuration
├── README.md           # This file
├── plan.md             # Implementation plan
└── .env.example        # Environment template
```

## License

This project respects the Norwegian Meteorological Institute's terms of service for the Yr.no API.

## Acknowledgments

- [Norwegian Meteorological Institute](https://www.met.no/) for the Yr.no API
- [FastMCP](https://github.com/jlowin/fastmcp) for the MCP framework
- [Astral](https://github.com/astral-sh) for the uv package manager