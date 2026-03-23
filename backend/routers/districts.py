from fastapi import APIRouter
from data.maharashtra_data import DISTRICTS, TALUKAS

router = APIRouter()

@router.get("/districts")
def get_districts():
    return {"districts": DISTRICTS, "total": len(DISTRICTS)}

@router.get("/districts/{district_id}")
def get_district(district_id: int):
    d = next((x for x in DISTRICTS if x["id"] == district_id), None)
    if not d:
        return {"error": "District not found"}
    return d

@router.get("/talukas")
def get_talukas(district_name: str = None):
    if district_name:
        t = TALUKAS.get(district_name, [])
        return {"district": district_name, "talukas": t, "total": len(t)}
    return {"talukas": TALUKAS}

@router.get("/villages")
def get_villages(district: str = "Nashik"):
    sample = [
        {"name": "Lasalgaon", "district": district, "lat": 20.1180, "lng": 74.2080, "soil": "Black Cotton", "rainfall_zone": "Medium"},
        {"name": "Dindori", "district": district, "lat": 20.2027, "lng": 73.9826, "soil": "Red Laterite", "rainfall_zone": "High"},
        {"name": "Sinnar", "district": district, "lat": 19.8470, "lng": 74.0022, "soil": "Black Cotton", "rainfall_zone": "Medium"},
    ]
    return {"district": district, "villages": sample}
