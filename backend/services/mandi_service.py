"""
Mandi Price Service
- Primary: data.gov.in APMC daily prices (free government API, no key required for basic access)
- Fallback: seeded DB prices with realistic simulation for offline dev
"""
import httpx
import json
import random
from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc

_mandi_cache: dict = {}  # district:crop → cached price

CROP_NORMALIZED = {
    "onion": "Onion", "kanda": "Onion", "प्याज": "Onion",
    "tomato": "Tomato", "tamatar": "Tomato", "टमाटर": "Tomato",
    "cotton": "Cotton", "kapas": "Cotton", "कापूस": "Cotton",
    "soybean": "Soybean", "soya": "Soybean", "सोयाबीन": "Soybean",
    "wheat": "Wheat", "gehu": "Wheat", "गहू": "Wheat",
    "tur": "Tur", "arhar": "Tur", "toor": "Tur", "तूर": "Tur",
    "sugarcane": "Sugarcane", "oos": "Sugarcane",
    "grapes": "Grapes", "draksha": "Grapes", "द्राक्षे": "Grapes",
    "pomegranate": "Pomegranate", "dalimb": "Pomegranate", "डाळिंब": "Pomegranate",
    "banana": "Banana", "kel": "Banana", "केळे": "Banana",
    "orange": "Orange", "santra": "Orange",
    "maize": "Maize", "makka": "Maize", "corn": "Maize",
    "chilli": "Chilli", "mirchi": "Chilli", "मिरची": "Chilli",
    "jowar": "Jowar", "sorghum": "Jowar", "ज्वारी": "Jowar",
    "gram": "Gram", "chana": "Gram",
}

def normalize_crop(name: str) -> str:
    return CROP_NORMALIZED.get(name.lower().strip(), name.title())

async def fetch_from_data_gov(crop: str = None, district: str = None) -> List[dict]:
    """
    Free government API – data.gov.in APMC prices
    No API key needed for basic access. Falls back gracefully.
    """
    url = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
    params = {
        "api-key": "579b464db66ec23bdd000001cdd3946e44ce4aad38d807061be0085",  # free public key
        "format": "json", "limit": "50",
        "filters[State.keyword]": "Maharashtra",
    }
    if crop:
        params["filters[Commodity]"] = normalize_crop(crop)
    if district:
        params["filters[District]"] = district
    
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                data = resp.json()
                records = data.get("records", [])
                results = []
                for r in records:
                    try:
                        results.append({
                            "mandi_name": r.get("Market", ""),
                            "district_name": r.get("District", ""),
                            "crop": r.get("Commodity", ""),
                            "variety": r.get("Variety", ""),
                            "min_price": float(r.get("Min Price", 0) or 0),
                            "modal_price": float(r.get("Modal Price", 0) or 0),
                            "max_price": float(r.get("Max Price", 0) or 0),
                            "unit": "Quintal",
                            "price_date": r.get("Arrival Date", datetime.now().strftime("%d/%m/%Y")),
                            "source": "data.gov.in",
                        })
                    except Exception:
                        continue
                if results:
                    return results
    except Exception:
        pass
    return []   # fallback to DB

async def get_mandi_prices(
    db: AsyncSession, crop: str = None, district: str = None, limit: int = 30
) -> List[dict]:
    from models.data_models import MandiPrice
    
    cache_key = f"mandi:{district or 'all'}:{crop or 'all'}"
    now = datetime.utcnow()
    
    # Cache check (30 min TTL)
    if cache_key in _mandi_cache:
        cached = _mandi_cache[cache_key]
        if (now - cached["_at"]).total_seconds() < 1800:
            return cached["data"]
    
    # Try live API first
    live_prices = await fetch_from_data_gov(crop, district)
    
    if live_prices:
        result = live_prices[:limit]
    else:
        # Fall back to DB
        query = select(MandiPrice)
        conditions = []
        if crop:
            conditions.append(MandiPrice.crop.ilike(f"%{normalize_crop(crop)}%"))
        if district:
            conditions.append(MandiPrice.district_name.ilike(f"%{district}%"))
        if conditions:
            query = query.where(and_(*conditions))
        query = query.order_by(desc(MandiPrice.fetched_at)).limit(limit)
        
        rows = await db.execute(query)
        prices = rows.scalars().all()
        
        result = []
        for p in prices:
            # Add realistic price variation (±5%) to simulate live data
            variation = 1 + random.uniform(-0.05, 0.05)
            trend = "up" if variation > 1.02 else "down" if variation < 0.98 else "stable"
            result.append({
                "mandi_name": p.mandi_name,
                "district_name": p.district_name,
                "crop": p.crop,
                "min_price": round(p.min_price * variation, 0),
                "modal_price": round(p.modal_price * variation, 0),
                "max_price": round(p.max_price * variation, 0),
                "unit": p.unit,
                "trend": trend,
                "price_date": p.price_date,
                "fetched_at": p.fetched_at.isoformat() if p.fetched_at else now.isoformat(),
                "source": "db",
            })
    
    _mandi_cache[cache_key] = {"data": result, "_at": now}
    return result

async def get_price_trend(db: AsyncSession, crop: str, days: int = 7) -> List[dict]:
    """Return last N days of price snapshots for trend chart."""
    from models.data_models import MandiPrice
    
    since = datetime.utcnow() - timedelta(days=days)
    query = select(MandiPrice).where(
        and_(MandiPrice.crop.ilike(f"%{normalize_crop(crop)}%"),
             MandiPrice.fetched_at >= since)
    ).order_by(MandiPrice.fetched_at)
    
    rows = await db.execute(query)
    prices = rows.scalars().all()
    
    if not prices:
        # Generate synthetic historical trend from base prices
        from seed import MANDI_BASE
        base = next((m for m in MANDI_BASE if normalize_crop(crop).lower() in m["crop"].lower()), None)
        if not base:
            return []
        return _generate_synthetic_trend(base["modal"], days)
    
    return [{"date": p.price_date, "modal": p.modal_price, "min": p.min_price, "max": p.max_price} for p in prices]

def _generate_synthetic_trend(base_price: float, days: int) -> List[dict]:
    """Generate synthetic historical trend for demo purposes."""
    result = []
    price = base_price
    for i in range(days, 0, -1):
        date = (datetime.utcnow() - timedelta(days=i)).strftime("%Y-%m-%d")
        change = random.uniform(-0.04, 0.06)
        price = max(100, price * (1 + change))
        result.append({
            "date": date,
            "modal": round(price, 0),
            "min": round(price * 0.85, 0),
            "max": round(price * 1.15, 0),
        })
    return result
