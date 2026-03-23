from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
from database import get_db
from models.geography import FarmerProfile, District, Taluka, Village
from models.user import User
from core.deps import get_current_user, require_role
from services.weather_service import get_weather, DISTRICT_COORDS
from services.mandi_service import get_mandi_prices
import json, base64

router = APIRouter(prefix="/farmers", tags=["Farmer Profile"])

class ProfileCreate(BaseModel):
    gender: Optional[str] = None
    date_of_birth: Optional[str] = None
    district_id: Optional[int] = None
    taluka_id: Optional[int] = None
    village_id: Optional[int] = None
    full_address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    farm_size_acres: Optional[float] = None
    soil_type: Optional[str] = None
    irrigation_type: Optional[str] = None
    primary_crop: Optional[str] = None
    secondary_crop: Optional[str] = None
    preferred_language: Optional[str] = "mr"

@router.get("/me")
async def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get authenticated farmer's profile."""
    result = await db.execute(
        select(FarmerProfile).where(FarmerProfile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    
    district_name = None
    if profile and profile.district_id:
        d = await db.get(District, profile.district_id)
        district_name = d.name if d else None
    
    return {
        "user": {
            "id": current_user.id, "full_name": current_user.full_name,
            "mobile": current_user.mobile, "email": current_user.email,
            "role": current_user.role, "preferred_language": current_user.preferred_language,
            "is_verified": current_user.is_verified,
        },
        "profile": {
            "has_profile": profile is not None,
            "gender": profile.gender if profile else None,
            "date_of_birth": profile.date_of_birth if profile else None,
            "district_id": profile.district_id if profile else None,
            "district_name": district_name,
            "taluka_id": profile.taluka_id if profile else None,
            "full_address": profile.full_address if profile else None,
            "latitude": profile.latitude if profile else None,
            "longitude": profile.longitude if profile else None,
            "farm_size_acres": profile.farm_size_acres if profile else None,
            "soil_type": profile.soil_type if profile else None,
            "irrigation_type": profile.irrigation_type if profile else None,
            "primary_crop": profile.primary_crop if profile else None,
            "secondary_crop": profile.secondary_crop if profile else None,
            "profile_photo_url": profile.profile_photo_url if profile else None,
            "created_at": profile.created_at.isoformat() if profile and profile.created_at else None,
        }
    }

@router.post("/profile")
async def create_profile(
    data: ProfileCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create or update farmer profile."""
    existing = await db.execute(
        select(FarmerProfile).where(FarmerProfile.user_id == current_user.id)
    )
    profile = existing.scalar_one_or_none()
    
    if profile:
        # Update existing
        for key, value in data.dict(exclude_none=True).items():
            setattr(profile, key, value)
        msg = "Profile updated"
    else:
        profile = FarmerProfile(user_id=current_user.id, **data.dict(exclude_none=True))
        db.add(profile)
        msg = "Profile created"
    
    if data.preferred_language:
        current_user.preferred_language = data.preferred_language
    
    await db.flush()
    return {"message": msg, "profile_id": profile.id}

@router.put("/profile")
async def update_profile(
    data: ProfileCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    return await create_profile(data, current_user, db)

@router.get("/dashboard")
async def farmer_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Personalized dashboard: weather + mandi prices for farmer's crops/district."""
    result = await db.execute(
        select(FarmerProfile).where(FarmerProfile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    
    district_name = "Nashik"
    primary_crop = "Onion"
    lat, lon = DISTRICT_COORDS.get("Nashik")
    
    if profile:
        if profile.district_id:
            d = await db.get(District, profile.district_id)
            district_name = d.name if d else district_name
        if profile.latitude and profile.longitude:
            lat, lon = profile.latitude, profile.longitude
        primary_crop = profile.primary_crop or primary_crop
    
    # Fetch personalized data
    weather = await get_weather(district_name, lat, lon)
    safe_weather = {k: v for k, v in weather.items() if k != "_cached_at"}
    
    mandi_prices = await get_mandi_prices(db, crop=primary_crop, district=district_name, limit=5)
    
    return {
        "farmer_name": current_user.full_name,
        "district": district_name,
        "primary_crop": primary_crop,
        "weather": safe_weather,
        "mandi_prices": mandi_prices,
        "alerts": weather.get("alerts", []),
    }
