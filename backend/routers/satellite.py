from fastapi import APIRouter
from data.maharashtra_data import CROP_HEALTH

router = APIRouter()

@router.get("/{district}")
def get_satellite_data(district: str):
    data = CROP_HEALTH.get(district, CROP_HEALTH.get("Pune"))
    return {"district": district, **data}

@router.get("/")
def get_all_satellite():
    return {"crop_health": CROP_HEALTH}
