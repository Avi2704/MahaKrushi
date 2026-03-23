from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel
from typing import Optional, List
from database import get_db
from models.infrastructure import ColdStorage
from models.geography import District
import json, math

router = APIRouter(prefix="/storage", tags=["Cold Storage"])

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    a = math.sin(math.radians(lat2-lat1)/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(math.radians(lon2-lon1)/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

@router.get("")
async def list_storage(
    district: str = Query(None),
    storage_type: str = Query(None),
    crop: str = Query(None),
    min_capacity: int = Query(None),
    search: str = Query(None),
    limit: int = Query(50, le=100),
    db: AsyncSession = Depends(get_db)
):
    query = select(ColdStorage)
    conditions = []
    if district:
        subq = select(District.id).where(District.name.ilike(f"%{district}%"))
        conditions.append(ColdStorage.district_id.in_(subq))
    if storage_type:
        conditions.append(ColdStorage.storage_type.ilike(f"%{storage_type}%"))
    if search:
        conditions.append(ColdStorage.name.ilike(f"%{search}%"))
    if min_capacity:
        conditions.append(ColdStorage.capacity_tons >= min_capacity)
    if conditions:
        query = query.where(and_(*conditions))
    
    result = await db.execute(query.limit(limit))
    storages = result.scalars().all()
    
    # Filter by crop if specified
    if crop:
        storages = [s for s in storages if crop.lower() in (s.supported_crops or "").lower()]
    
    return {"total": len(storages), "data": [_storage_dict(s) for s in storages]}

@router.get("/nearest")
async def nearest_storage(
    lat: float = Query(...), lon: float = Query(...),
    crop: str = Query(None),
    radius_km: float = Query(150),
    limit: int = Query(5),
    db: AsyncSession = Depends(get_db)
):
    query = select(ColdStorage).where(ColdStorage.latitude.isnot(None))
    result = await db.execute(query)
    storages = result.scalars().all()
    
    with_distance = []
    for s in storages:
        if not (s.latitude and s.longitude):
            continue
        if crop and crop.lower() not in (s.supported_crops or "").lower():
            continue
        dist = haversine(lat, lon, s.latitude, s.longitude)
        if dist <= radius_km:
            with_distance.append((dist, s))
    
    with_distance.sort(key=lambda x: x[0])
    return {
        "data": [{"distance_km": round(d, 2), **_storage_dict(s)} for d, s in with_distance[:limit]]
    }

@router.get("/{storage_id}")
async def get_storage(storage_id: int, db: AsyncSession = Depends(get_db)):
    s = await db.get(ColdStorage, storage_id)
    if not s:
        raise HTTPException(404, "Storage not found")
    return _storage_dict(s)

def _storage_dict(s: ColdStorage) -> dict:
    try:
        crops = json.loads(s.supported_crops) if s.supported_crops else []
    except Exception:
        crops = []
    util = round((1 - s.available_capacity / s.capacity_tons) * 100, 1) if s.capacity_tons else 0
    return {
        "id": s.id, "name": s.name, "storage_type": s.storage_type,
        "city": s.city, "phone": s.phone, "alt_phone": s.alt_phone,
        "supported_crops": crops, "capacity_tons": s.capacity_tons,
        "available_capacity": s.available_capacity, "utilization_pct": util,
        "temp_range": s.temp_range, "owner_name": s.owner_name,
        "is_verified": s.is_verified, "latitude": s.latitude, "longitude": s.longitude,
        "district_id": s.district_id,
        "google_maps_url": f"https://www.google.com/maps/dir/?api=1&destination={s.latitude},{s.longitude}" if s.latitude else None,
    }
