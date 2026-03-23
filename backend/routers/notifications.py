from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc, func
from pydantic import BaseModel
from typing import Optional
from database import get_db
from models.data_models import Notification
from models.user import User
from core.deps import get_current_user
from core.websocket_manager import manager
import json

router = APIRouter(prefix="/notifications", tags=["Notifications"])

@router.get("")
async def get_notifications(
    unread_only: bool = Query(False),
    limit: int = Query(30, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(Notification).where(Notification.user_id == current_user.id)
    if unread_only:
        query = query.where(Notification.is_read == False)
    query = query.order_by(desc(Notification.created_at)).limit(limit)
    
    result = await db.execute(query)
    notifs = result.scalars().all()
    
    return {
        "total": len(notifs),
        "data": [{
            "id": n.id, "type": n.notification_type, "title": n.title,
            "message": n.message, "entity_type": n.entity_type,
            "entity_id": n.entity_id, "is_read": n.is_read,
            "created_at": n.created_at.isoformat()
        } for n in notifs]
    }

@router.get("/unread-count")
async def unread_count(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(func.count()).where(
            and_(Notification.user_id == current_user.id, Notification.is_read == False)
        )
    )
    count = result.scalar()
    return {"unread_count": count}

@router.post("/read/{notification_id}")
async def mark_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    n = await db.get(Notification, notification_id)
    if n and n.user_id == current_user.id:
        n.is_read = True
    return {"message": "Marked as read"}

@router.post("/read-all")
async def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Notification).where(
            and_(Notification.user_id == current_user.id, Notification.is_read == False)
        )
    )
    for n in result.scalars().all():
        n.is_read = True
    return {"message": "All notifications marked as read"}

@router.websocket("/ws/{user_id}")
async def notification_websocket(websocket: WebSocket, user_id: int):
    """WebSocket for real-time notification push."""
    await manager.connect(websocket, user_id)
    try:
        while True:
            # Keep alive ping
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
