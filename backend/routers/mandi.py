from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from services.mandi_service import get_mandi_prices, get_price_trend, normalize_crop

router = APIRouter(prefix="/mandi", tags=["Mandi Prices"])

@router.get("/prices")
async def list_prices(
    crop: str = Query(None, description="Crop name (Marathi/Hindi/English)"),
    district: str = Query(None, description="District name"),
    limit: int = Query(30, le=100),
    db: AsyncSession = Depends(get_db)
):
    """Live mandi prices – tries data.gov.in first, falls back to DB."""
    prices = await get_mandi_prices(db, crop=crop, district=district, limit=limit)
    return {
        "total": len(prices),
        "filters": {"crop": crop, "district": district},
        "data": prices,
    }

@router.get("/prices/{crop}")
async def crop_prices(crop: str, district: str = Query(None), db: AsyncSession = Depends(get_db)):
    """Live prices for a specific crop across all/specific district mandis."""
    prices = await get_mandi_prices(db, crop=crop, district=district)
    if not prices:
        return {"crop": crop, "data": [], "message": "No prices available"}
    
    modal_prices = [p["modal_price"] for p in prices if p.get("modal_price")]
    best = max(prices, key=lambda p: p.get("modal_price", 0)) if prices else None
    
    return {
        "crop": normalize_crop(crop),
        "data": prices,
        "best_mandi": best,
        "avg_modal": round(sum(modal_prices) / len(modal_prices), 0) if modal_prices else 0,
        "market_count": len(prices),
    }

@router.get("/trend/{crop}")
async def price_trend(crop: str, days: int = Query(7, le=30), db: AsyncSession = Depends(get_db)):
    """7–30 day price trend for charting."""
    trend = await get_price_trend(db, crop=crop, days=days)
    return {"crop": normalize_crop(crop), "days": days, "trend": trend}

@router.get("/best/{crop}")
async def best_mandi(crop: str, district: str = Query(None), db: AsyncSession = Depends(get_db)):
    """Find best mandi (highest modal price) for a crop."""
    prices = await get_mandi_prices(db, crop=crop, district=district)
    if not prices:
        return {"message": "No data available"}
    best = max(prices, key=lambda p: p.get("modal_price", 0))
    return {"crop": normalize_crop(crop), "best_mandi": best, "total_mandis_checked": len(prices)}

@router.get("/mandis")
async def list_mandis(district: str = Query(None), db: AsyncSession = Depends(get_db)):
    """List all mandis, optionally filtered by district."""
    prices = await get_mandi_prices(db, district=district, limit=100)
    mandis = list({p["mandi_name"] for p in prices if p.get("mandi_name")})
    return {"total": len(mandis), "district": district, "mandis": mandis}

@router.get("/crops")
async def list_crops(db: AsyncSession = Depends(get_db)):
    """List all crops available in mandi."""
    prices = await get_mandi_prices(db, limit=100)
    crops = sorted(list({p["crop"] for p in prices if p.get("crop")}))
    return {"total": len(crops), "crops": crops}
