"""WebSocket connection manager for real-time notifications."""
from fastapi import WebSocket
from typing import Dict, List, Set
import json
from datetime import datetime

class ConnectionManager:
    def __init__(self):
        # user_id → list of WebSocket connections
        self.active_connections: Dict[int, List[WebSocket]] = {}
        # district → set of user_ids for weather alerts
        self.district_subscribers: Dict[str, Set[int]] = {}

    async def connect(self, websocket: WebSocket, user_id: int):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)

    def disconnect(self, websocket: WebSocket, user_id: int):
        if user_id in self.active_connections:
            self.active_connections[user_id] = [
                ws for ws in self.active_connections[user_id] if ws != websocket
            ]

    async def send_to_user(self, user_id: int, message: dict):
        connections = self.active_connections.get(user_id, [])
        dead = []
        for ws in connections:
            try:
                await ws.send_text(json.dumps(message))
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.active_connections[user_id].remove(ws)

    async def broadcast_weather_alert(self, district: str, alert: dict):
        user_ids = self.district_subscribers.get(district, set())
        for uid in user_ids:
            await self.send_to_user(uid, {
                "type": "weather_alert",
                "district": district,
                "alert": alert,
                "timestamp": datetime.utcnow().isoformat()
            })

    def subscribe_district(self, user_id: int, district: str):
        if district not in self.district_subscribers:
            self.district_subscribers[district] = set()
        self.district_subscribers[district].add(user_id)

manager = ConnectionManager()
