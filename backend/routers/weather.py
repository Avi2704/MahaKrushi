from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from services.weather_service import get_weather, DISTRICT_COORDS
from core.deps import get_current_user, get_current_user_optional
from core.websocket_manager import manager
from models.user import User
import asyncio, json

router = APIRouter(prefix="/weather", tags=["Weather"])

@router.get("")
@router.get("/")
async def get_all_weather():
    """Get current weather for all tracked districts."""
    results = {}
    for district, coords in DISTRICT_COORDS.items():
        try:
            data = await get_weather(district, coords[0], coords[1])
            results[district] = {k: v for k, v in data.items() if k != "_cached_at"}
        except Exception as e:
            results[district] = {"error": str(e)}
    return results

@router.get("/{district}")
async def get_district_weather(district: str):
    """Get live weather for a specific district using Open-Meteo (free API)."""
    try:
        data = await get_weather(district)
        return {k: v for k, v in data.items() if k != "_cached_at"}
    except Exception as e:
        raise HTTPException(500, f"Weather fetch failed: {e}")

@router.get("/{district}/forecast")
async def get_forecast(district: str):
    """Get 7-day forecast for district."""
    data = await get_weather(district)
    return {"district": district, "forecast": data.get("forecast", []), "hourly": data.get("hourly", [])}

@router.get("/{district}/alerts")
async def get_alerts(district: str):
    """Get active weather alerts for a district."""
    data = await get_weather(district)
    return {"district": district, "alerts": data.get("alerts", []), "fetched_at": data.get("fetched_at")}

@router.websocket("/ws/{district}")
async def weather_websocket(websocket: WebSocket, district: str):
    """WebSocket: push weather updates every 60 seconds."""
    await websocket.accept()
    try:
        while True:
            data = await get_weather(district)
            safe = {k: v for k, v in data.items() if k != "_cached_at"}
            await websocket.send_text(json.dumps(safe))
            await asyncio.sleep(60)
    except WebSocketDisconnect:
        pass
