"""
Weather Service – uses Open-Meteo (free, no API key required)
https://open-meteo.com/en/docs
"""
import httpx
import json
from datetime import datetime
from typing import Optional

# Open-Meteo WMO weather codes → human readable
WMO_CODES = {
    0: ("Clear Sky", "☀️"), 1: ("Mainly Clear", "🌤️"), 2: ("Partly Cloudy", "⛅"),
    3: ("Overcast", "☁️"), 45: ("Fog", "🌫️"), 48: ("Icy Fog", "🌫️"),
    51: ("Light Drizzle", "🌦️"), 53: ("Moderate Drizzle", "🌦️"), 55: ("Dense Drizzle", "🌧️"),
    61: ("Slight Rain", "🌧️"), 63: ("Moderate Rain", "🌧️"), 65: ("Heavy Rain", "🌧️"),
    71: ("Slight Snowfall", "🌨️"), 73: ("Moderate Snow", "🌨️"), 75: ("Heavy Snow", "❄️"),
    80: ("Slight Showers", "🌦️"), 81: ("Moderate Showers", "🌧️"), 82: ("Violent Showers", "⛈️"),
    95: ("Thunderstorm", "⛈️"), 96: ("Thunderstorm w/ Hail", "⛈️"), 99: ("Thunderstorm", "⛈️"),
}

DISTRICT_COORDS = {
    "Nashik": (19.9975, 73.7898), "Pune": (18.5204, 73.8567),
    "Nagpur": (21.1458, 79.0882), "Aurangabad": (19.8762, 75.3433),
    "Solapur": (17.6599, 75.9064), "Kolhapur": (16.7050, 74.2433),
    "Amravati": (20.9320, 77.7523), "Nanded": (19.1383, 77.3210),
    "Jalgaon": (21.0077, 75.5626), "Ahmednagar": (19.0948, 74.7480),
    "Satara": (17.6805, 73.9872), "Sangli": (16.8524, 74.5815),
    "Latur": (18.4088, 76.5604), "Yavatmal": (20.3888, 78.1204),
    "Osmanabad": (18.1860, 76.0415), "Beed": (18.9890, 75.7606),
    "Akola": (20.7002, 77.0082), "Buldhana": (20.5292, 76.1842),
    "Wardha": (20.7453, 78.5990), "Chandrapur": (19.9615, 79.2961),
    "Dhule": (20.9042, 74.7749), "Thane": (19.2183, 72.9781),
    "Ratnagiri": (16.9902, 73.3120), "Kolhapur": (16.7050, 74.2433),
}

def get_condition(code: int):
    info = WMO_CODES.get(code, ("Unknown", "🌡️"))
    return info[0], info[1]

def generate_alerts(temp: float, rainfall: float, wind: float, code: int) -> list:
    alerts = []
    if temp >= 40:
        alerts.append({"type": "Heatwave", "severity": "high", "msg": f"Extreme heat {temp}°C. Avoid outdoor farm work 11AM–4PM."})
    elif temp >= 37:
        alerts.append({"type": "Heatwave", "severity": "medium", "msg": f"High temperature {temp}°C. Ensure irrigation."})
    if rainfall >= 50:
        alerts.append({"type": "Heavy Rain", "severity": "high", "msg": f"Heavy rainfall {rainfall}mm. Postpone spraying operations."})
    elif rainfall >= 20:
        alerts.append({"type": "Moderate Rain", "severity": "medium", "msg": f"Moderate rain {rainfall}mm. Check field drainage."})
    if wind >= 50:
        alerts.append({"type": "Strong Wind", "severity": "high", "msg": f"Wind {wind}km/h. Risk of crop lodging and drone issues."})
    if code in [95, 96, 99]:
        alerts.append({"type": "Thunderstorm", "severity": "high", "msg": "Thunderstorm warning. Stay indoors. Do NOT operate farm machinery."})
    return alerts

async def fetch_weather_live(lat: float, lon: float) -> dict:
    """Fetch from Open-Meteo – completely free, no API key needed."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat, "longitude": lon,
        "current": [
            "temperature_2m", "relative_humidity_2m", "apparent_temperature",
            "precipitation", "weather_code", "wind_speed_10m", "wind_direction_10m",
            "cloud_cover", "surface_pressure", "uv_index"
        ],
        "daily": [
            "weather_code", "temperature_2m_max", "temperature_2m_min",
            "precipitation_sum", "wind_speed_10m_max", "uv_index_max"
        ],
        "hourly": ["temperature_2m", "precipitation_probability", "weather_code"],
        "timezone": "Asia/Kolkata",
        "forecast_days": 7,
    }
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        # Return fallback data if API unavailable
        return get_fallback_weather(lat, lon)
    
    current = data.get("current", {})
    daily = data.get("daily", {})
    hourly = data.get("hourly", {})
    
    code = current.get("weather_code", 0)
    condition, icon = get_condition(code)
    temp = current.get("temperature_2m", 28.0)
    rainfall = current.get("precipitation", 0)
    wind = current.get("wind_speed_10m", 10)
    
    # Build 7-day forecast
    days = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
    forecast = []
    for i, (date, wc, tmax, tmin, rain, wmax) in enumerate(zip(
        daily.get("time", [])[:7],
        daily.get("weather_code", [])[:7],
        daily.get("temperature_2m_max", [])[:7],
        daily.get("temperature_2m_min", [])[:7],
        daily.get("precipitation_sum", [])[:7],
        daily.get("wind_speed_10m_max", [])[:7],
    )):
        cond, ic = get_condition(wc)
        forecast.append({
            "day": days[i % 7], "date": date, "icon": ic,
            "high": round(tmax, 1), "low": round(tmin, 1),
            "rain": round(rain, 1), "wind_max": round(wmax, 1), "condition": cond
        })
    
    # Hourly (next 24h)
    hourly_data = []
    for i in range(min(24, len(hourly.get("time", [])))):
        hc, ht = hourly.get("weather_code", [0]*24)[i], hourly.get("temperature_2m", [28]*24)[i]
        hp = hourly.get("precipitation_probability", [0]*24)[i]
        _, hic = get_condition(hc)
        hourly_data.append({"hour": hourly["time"][i][-5:], "temp": round(ht, 1), "rain_prob": hp, "icon": hic})
    
    alerts = generate_alerts(temp, rainfall, wind, code)
    
    return {
        "temperature": round(temp, 1),
        "feels_like": round(current.get("apparent_temperature", temp), 1),
        "humidity": current.get("relative_humidity_2m", 65),
        "rainfall_mm": round(rainfall, 1),
        "wind_speed_kmh": round(wind, 1),
        "wind_direction": current.get("wind_direction_10m", 0),
        "cloud_cover": current.get("cloud_cover", 50),
        "weather_code": code,
        "condition": condition,
        "icon": icon,
        "pressure": round(current.get("surface_pressure", 1013), 1),
        "uv_index": current.get("uv_index", 5),
        "forecast": forecast,
        "hourly": hourly_data,
        "alerts": alerts,
        "fetched_at": datetime.utcnow().isoformat(),
    }

def get_fallback_weather(lat: float, lon: float) -> dict:
    """Deterministic fallback based on location when API fails."""
    import math
    temp = 28.0 + math.sin(lat) * 2  # minor variation by lat
    return {
        "temperature": round(temp, 1), "feels_like": round(temp - 1.5, 1),
        "humidity": 65, "rainfall_mm": 0, "wind_speed_kmh": 12,
        "wind_direction": 180, "cloud_cover": 40, "weather_code": 1,
        "condition": "Mainly Clear", "icon": "🌤️", "pressure": 1013.0, "uv_index": 6,
        "forecast": [{"day": d, "date": "", "icon": "🌤️", "high": temp+2, "low": temp-5, "rain": 0, "wind_max": 15, "condition": "Clear"} for d in ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]],
        "hourly": [{"hour": f"{h:02d}:00", "temp": temp, "rain_prob": 10, "icon": "🌤️"} for h in range(24)],
        "alerts": [],
        "fetched_at": datetime.utcnow().isoformat(),
        "source": "fallback",
    }

# In-memory cache
_weather_cache: dict = {}

async def get_weather(district: str, lat: float = None, lon: float = None) -> dict:
    from datetime import timedelta
    cache_key = f"weather:{district}"
    now = datetime.utcnow()
    
    if cache_key in _weather_cache:
        cached = _weather_cache[cache_key]
        age = (now - cached["_cached_at"]).total_seconds()
        if age < 600:  # 10 min TTL
            return cached
    
    coords = (lat, lon) if lat and lon else DISTRICT_COORDS.get(district, (19.9975, 73.7898))
    data = await fetch_weather_live(coords[0], coords[1])
    data["district"] = district
    data["lat"] = coords[0]
    data["lon"] = coords[1]
    data["_cached_at"] = now
    _weather_cache[cache_key] = data
    return data

async def refresh_all_districts():
    """Refresh weather for all known districts – called by APScheduler."""
    for district, coords in DISTRICT_COORDS.items():
        try:
            await get_weather(district, coords[0], coords[1])
        except Exception:
            pass
