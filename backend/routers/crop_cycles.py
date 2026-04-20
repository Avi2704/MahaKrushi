"""
MahaKrushi AI — Crop Cycles Router
CRUD for farmer crop lifecycle tracking (sowing to harvest).
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from database import get_db
from core.deps import get_current_user
from models.user import User
from models.agri_intelligence import CropCycle
from models.geography import FarmerProfile
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

router = APIRouter(prefix="/api/crop-cycles", tags=["Crop Cycles"])


class CropCycleCreate(BaseModel):
    crop: str
    variety: Optional[str] = None
    plot_acres: Optional[float] = 1.0
    soil_type: Optional[str] = None
    irrigation_type: Optional[str] = None
    sowing_date: str                           # "YYYY-MM-DD"
    expected_harvest_date: Optional[str] = None
    expected_qty_qtl: Optional[float] = None
    notes: Optional[str] = None


class CropCycleUpdate(BaseModel):
    stage: Optional[str] = None               # sowing/germination/growth/flowering/maturity/harvested
    actual_harvest_date: Optional[str] = None
    actual_qty_qtl: Optional[float] = None
    quality_grade: Optional[str] = None
    expected_qty_qtl: Optional[float] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


@router.post("", status_code=201)
async def create_crop_cycle(
    data: CropCycleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new crop sowing cycle."""
    # Get farmer profile
    profile_res = await db.execute(
        select(FarmerProfile).where(FarmerProfile.user_id == current_user.id)
    )
    profile = profile_res.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=400, detail="Farmer profile not found. Please complete your profile first.")

    # Auto-estimate expected harvest date if not provided
    expected_harvest = data.expected_harvest_date
    if not expected_harvest:
        from agents.harvest_agent import CROP_MATURITY_DAYS
        from datetime import timedelta
        try:
            sowing = datetime.strptime(data.sowing_date, "%Y-%m-%d")
            harvest_days = CROP_MATURITY_DAYS.get(data.crop, CROP_MATURITY_DAYS["default"])["harvest"]
            expected_harvest = (sowing + timedelta(days=harvest_days)).strftime("%Y-%m-%d")
        except Exception:
            expected_harvest = None

    cycle = CropCycle(
        farmer_profile_id=profile.id,
        crop=data.crop,
        variety=data.variety,
        plot_acres=data.plot_acres,
        soil_type=data.soil_type,
        irrigation_type=data.irrigation_type,
        sowing_date=data.sowing_date,
        expected_harvest_date=expected_harvest,
        expected_qty_qtl=data.expected_qty_qtl,
        notes=data.notes,
        stage="sowing",
        is_active=True,
    )
    db.add(cycle)
    await db.commit()
    await db.refresh(cycle)

    return {
        "id": cycle.id,
        "crop": cycle.crop,
        "variety": cycle.variety,
        "plot_acres": cycle.plot_acres,
        "sowing_date": cycle.sowing_date,
        "expected_harvest_date": cycle.expected_harvest_date,
        "stage": cycle.stage,
        "is_active": cycle.is_active,
        "message": f"Crop cycle for {cycle.crop} created successfully!",
    }


@router.get("")
async def list_crop_cycles(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all crop cycles for the current farmer."""
    profile_res = await db.execute(
        select(FarmerProfile).where(FarmerProfile.user_id == current_user.id)
    )
    profile = profile_res.scalar_one_or_none()
    if not profile:
        return {"total": 0, "cycles": [], "message": "No farmer profile found."}

    cycles_res = await db.execute(
        select(CropCycle)
        .where(CropCycle.farmer_profile_id == profile.id)
        .order_by(desc(CropCycle.created_at))
    )
    cycles = cycles_res.scalars().all()

    return {
        "total": len(cycles),
        "active": sum(1 for c in cycles if c.is_active),
        "cycles": [
            {
                "id": c.id,
                "crop": c.crop,
                "variety": c.variety,
                "plot_acres": c.plot_acres,
                "stage": c.stage,
                "sowing_date": c.sowing_date,
                "expected_harvest_date": c.expected_harvest_date,
                "actual_harvest_date": c.actual_harvest_date,
                "expected_qty_qtl": c.expected_qty_qtl,
                "actual_qty_qtl": c.actual_qty_qtl,
                "quality_grade": c.quality_grade,
                "is_active": c.is_active,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in cycles
        ]
    }


@router.patch("/{cycle_id}")
async def update_crop_cycle(
    cycle_id: int,
    data: CropCycleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update crop cycle stage or harvest details."""
    profile_res = await db.execute(
        select(FarmerProfile).where(FarmerProfile.user_id == current_user.id)
    )
    profile = profile_res.scalar_one_or_none()

    cycle_res = await db.execute(
        select(CropCycle).where(
            CropCycle.id == cycle_id,
            CropCycle.farmer_profile_id == (profile.id if profile else -1)
        )
    )
    cycle = cycle_res.scalar_one_or_none()
    if not cycle:
        raise HTTPException(status_code=404, detail="Crop cycle not found.")

    if data.stage is not None:
        cycle.stage = data.stage
    if data.actual_harvest_date is not None:
        cycle.actual_harvest_date = data.actual_harvest_date
    if data.actual_qty_qtl is not None:
        cycle.actual_qty_qtl = data.actual_qty_qtl
    if data.quality_grade is not None:
        cycle.quality_grade = data.quality_grade
    if data.expected_qty_qtl is not None:
        cycle.expected_qty_qtl = data.expected_qty_qtl
    if data.notes is not None:
        cycle.notes = data.notes
    if data.is_active is not None:
        cycle.is_active = data.is_active

    cycle.updated_at = datetime.utcnow()
    await db.commit()

    return {"message": "Crop cycle updated successfully.", "id": cycle_id, "stage": cycle.stage}


@router.delete("/{cycle_id}")
async def delete_crop_cycle(
    cycle_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Soft-delete (deactivate) a crop cycle."""
    profile_res = await db.execute(
        select(FarmerProfile).where(FarmerProfile.user_id == current_user.id)
    )
    profile = profile_res.scalar_one_or_none()

    cycle_res = await db.execute(
        select(CropCycle).where(
            CropCycle.id == cycle_id,
            CropCycle.farmer_profile_id == (profile.id if profile else -1)
        )
    )
    cycle = cycle_res.scalar_one_or_none()
    if not cycle:
        raise HTTPException(status_code=404, detail="Crop cycle not found.")

    cycle.is_active = False
    await db.commit()
    return {"message": "Crop cycle deactivated.", "id": cycle_id}
