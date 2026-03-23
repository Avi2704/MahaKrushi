from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from pydantic import BaseModel
from typing import Optional, List
from database import get_db
from models.equipment import Equipment, RentalInquiry
from models.geography import District
from models.user import User
from core.deps import get_current_user, require_role
import json, math
from datetime import datetime

router = APIRouter(prefix="/equipment", tags=["Equipment Rental"])

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    a = math.sin(math.radians(lat2-lat1)/2)**2 + math.cos(math.radians(lat1))*math.cos(math.radians(lat2))*math.sin(math.radians(lon2-lon1)/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

class EquipmentCreate(BaseModel):
    equipment_name: str
    category: str
    brand: Optional[str] = None
    model: Optional[str] = None
    description: Optional[str] = None
    price_per_day: float
    price_per_hour: Optional[float] = None
    district_id: Optional[int] = None
    taluka_id: Optional[int] = None
    village_id: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    contact_number: Optional[str] = None
    available_from: Optional[str] = None
    available_to: Optional[str] = None

class InquiryCreate(BaseModel):
    start_date: str
    end_date: str
    message: Optional[str] = None

@router.get("")
async def list_equipment(
    category: str = Query(None),
    district: str = Query(None),
    max_price: float = Query(None),
    availability: str = Query(None),
    search: str = Query(None),
    lat: float = Query(None), lon: float = Query(None),
    radius_km: float = Query(None),
    limit: int = Query(30, le=100),
    db: AsyncSession = Depends(get_db)
):
    query = select(Equipment).where(Equipment.is_active == True)
    conditions = []
    if category:
        conditions.append(Equipment.category.ilike(f"%{category}%"))
    if district:
        subq = select(District.id).where(District.name.ilike(f"%{district}%"))
        conditions.append(Equipment.district_id.in_(subq))
    if max_price:
        conditions.append(Equipment.price_per_day <= max_price)
    if availability:
        conditions.append(Equipment.availability_status == availability)
    if search:
        conditions.append(Equipment.equipment_name.ilike(f"%{search}%"))
    if conditions:
        query = query.where(and_(*conditions))
    
    result = await db.execute(query.limit(200))
    all_eq = result.scalars().all()
    
    # Geospatial filter if lat/lon provided
    if lat and lon and radius_km:
        all_eq = [e for e in all_eq if e.latitude and e.longitude and haversine(lat, lon, e.latitude, e.longitude) <= radius_km]
    
    return {"total": len(all_eq[:limit]), "data": [_eq_dict(e) for e in all_eq[:limit]]}

@router.get("/nearby")
async def nearby_equipment(
    lat: float = Query(...), lon: float = Query(...),
    category: str = Query(None),
    radius_km: float = Query(30),
    limit: int = Query(10),
    db: AsyncSession = Depends(get_db)
):
    query = select(Equipment).where(Equipment.is_active == True)
    if category:
        query = query.where(Equipment.category.ilike(f"%{category}%"))
    
    result = await db.execute(query)
    all_eq = result.scalars().all()
    
    with_dist = []
    for e in all_eq:
        if e.latitude and e.longitude:
            d = haversine(lat, lon, e.latitude, e.longitude)
            if d <= radius_km:
                with_dist.append((d, e))
    
    with_dist.sort(key=lambda x: x[0])
    return {"data": [{"distance_km": round(d, 2), **_eq_dict(e)} for d, e in with_dist[:limit]]}

@router.get("/{eq_id}")
async def get_equipment(eq_id: int, db: AsyncSession = Depends(get_db)):
    e = await db.get(Equipment, eq_id)
    if not e or not e.is_active:
        raise HTTPException(404, "Equipment not found")
    return _eq_dict(e)

@router.post("")
async def create_listing(
    data: EquipmentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Equipment owner creates a new listing."""
    if current_user.role not in ["equipment_owner", "admin"]:
        raise HTTPException(403, "Only equipment owners can list equipment")
    
    contact = data.contact_number or current_user.mobile
    eq = Equipment(owner_id=current_user.id, contact_number=contact, image_urls="[]", **data.dict(exclude={"contact_number"}))
    eq.contact_number = contact
    db.add(eq)
    await db.flush()
    return {"message": "Equipment listed", "equipment_id": eq.id}

@router.put("/{eq_id}")
async def update_listing(
    eq_id: int,
    data: EquipmentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    e = await db.get(Equipment, eq_id)
    if not e:
        raise HTTPException(404, "Not found")
    if e.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(403, "Not authorized")
    for k, v in data.dict(exclude_none=True).items():
        setattr(e, k, v)
    return {"message": "Updated"}

@router.delete("/{eq_id}")
async def deactivate_listing(
    eq_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    e = await db.get(Equipment, eq_id)
    if not e or (e.owner_id != current_user.id and current_user.role != "admin"):
        raise HTTPException(403, "Not authorized")
    e.is_active = False
    return {"message": "Deactivated"}

@router.post("/{eq_id}/inquire")
async def send_inquiry(
    eq_id: int,
    data: InquiryCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Farmer sends rental inquiry to equipment owner."""
    inquiry = RentalInquiry(
        equipment_id=eq_id, farmer_id=current_user.id,
        start_date=data.start_date, end_date=data.end_date,
        message=data.message, status="pending"
    )
    db.add(inquiry)
    await db.flush()
    return {"message": "Inquiry sent", "inquiry_id": inquiry.id}

@router.get("/owner/listings")
async def owner_listings(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Equipment owner's own listings."""
    result = await db.execute(
        select(Equipment).where(Equipment.owner_id == current_user.id).order_by(desc(Equipment.created_at))
    )
    return {"data": [_eq_dict(e) for e in result.scalars().all()]}

def _eq_dict(e: Equipment) -> dict:
    try:
        imgs = json.loads(e.image_urls) if e.image_urls else []
    except Exception:
        imgs = []
    return {
        "id": e.id, "equipment_name": e.equipment_name, "category": e.category,
        "brand": e.brand, "model": e.model, "description": e.description,
        "price_per_day": e.price_per_day, "price_per_hour": e.price_per_hour,
        "availability_status": e.availability_status,
        "available_from": e.available_from, "available_to": e.available_to,
        "contact_number": e.contact_number, "image_urls": imgs,
        "latitude": e.latitude, "longitude": e.longitude,
        "district_id": e.district_id, "owner_id": e.owner_id,
        "google_maps_url": f"https://www.google.com/maps/dir/?api=1&destination={e.latitude},{e.longitude}" if e.latitude else None,
    }
