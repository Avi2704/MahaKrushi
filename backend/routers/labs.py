from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from pydantic import BaseModel
from typing import Optional, List
from database import get_db
from models.infrastructure import Lab
from models.geography import District
from core.deps import get_current_user_optional
import json, math

router = APIRouter(prefix="/labs", tags=["Lab Directory"])

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

@router.get("")
async def list_labs(
    district: str = Query(None),
    lab_type: str = Query(None, description="Soil / Seed / Both"),
    ownership: str = Query(None, description="Government / Private / University"),
    search: str = Query(None),
    limit: int = Query(50, le=100),
    db: AsyncSession = Depends(get_db)
):
    query = select(Lab)
    conditions = []
    if district:
        subq = select(District.id).where(District.name.ilike(f"%{district}%"))
        conditions.append(Lab.district_id.in_(subq))
    if lab_type:
        conditions.append(Lab.lab_type.ilike(f"%{lab_type}%"))
    if ownership:
        conditions.append(Lab.ownership.ilike(f"%{ownership}%"))
    if search:
        conditions.append(Lab.name.ilike(f"%{search}%"))
    if conditions:
        query = query.where(and_(*conditions))
    
    result = await db.execute(query.limit(limit))
    labs = result.scalars().all()
    
    return {
        "total": len(labs),
        "data": [_lab_dict(lab) for lab in labs]
    }

@router.get("/nearest")
async def nearest_labs(
    lat: float = Query(...), lon: float = Query(...),
    lab_type: str = Query(None),
    radius_km: float = Query(100),
    limit: int = Query(5),
    db: AsyncSession = Depends(get_db)
):
    query = select(Lab).where(Lab.latitude.isnot(None))
    if lab_type:
        query = query.where(Lab.lab_type.ilike(f"%{lab_type}%"))
    
    result = await db.execute(query)
    labs = result.scalars().all()
    
    with_distance = []
    for lab in labs:
        if lab.latitude and lab.longitude:
            dist = haversine(lat, lon, lab.latitude, lab.longitude)
            if dist <= radius_km:
                with_distance.append((dist, lab))
    
    with_distance.sort(key=lambda x: x[0])
    return {
        "location": {"lat": lat, "lon": lon},
        "radius_km": radius_km,
        "data": [{"distance_km": round(d, 2), **_lab_dict(lab)} for d, lab in with_distance[:limit]]
    }

@router.get("/{lab_id}")
async def get_lab(lab_id: int, db: AsyncSession = Depends(get_db)):
    lab = await db.get(Lab, lab_id)
    if not lab:
        raise HTTPException(404, "Lab not found")
    return _lab_dict(lab)

def _lab_dict(lab: Lab) -> dict:
    try:
        services = json.loads(lab.services) if lab.services else []
    except Exception:
        services = []
    return {
        "id": lab.id, "name": lab.name, "lab_type": lab.lab_type,
        "ownership": lab.ownership, "certification": lab.certification,
        "city": lab.city, "phone": lab.phone, "alt_phone": lab.alt_phone,
        "email": lab.email, "website": lab.website,
        "services": services, "operating_hours": lab.operating_hours,
        "latitude": lab.latitude, "longitude": lab.longitude,
        "district_id": lab.district_id, "is_verified": lab.is_verified,
        "google_maps_url": f"https://www.google.com/maps/dir/?api=1&destination={lab.latitude},{lab.longitude}" if lab.latitude else None,
    }
