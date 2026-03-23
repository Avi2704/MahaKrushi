from fastapi import APIRouter
from data.maharashtra_data import CROP_CALENDAR

router = APIRouter()

RECOMMENDATIONS = {
    "Nashik": {"primary": ["Grapes", "Onion", "Tomato"], "secondary": ["Wheat", "Maize"], "reason": "High rainfall, fertile soil, proximity to Mumbai market."},
    "Pune": {"primary": ["Sugarcane", "Wheat", "Vegetables"], "secondary": ["Onion", "Maize"], "reason": "Good irrigation, diverse markets, favorable climate."},
    "Nagpur": {"primary": ["Orange", "Cotton", "Soybean"], "secondary": ["Wheat", "Tur"], "reason": "Vidarbha cotton belt, famous Nagpur orange region."},
    "Amravati": {"primary": ["Cotton", "Soybean", "Tur"], "secondary": ["Wheat", "Jowar"], "reason": "Black cotton soil, Vidarbha's prime cotton zone."},
    "Kolhapur": {"primary": ["Sugarcane", "Rice", "Vegetables"], "secondary": ["Banana", "Turmeric"], "reason": "High rainfall, proximity to cooperatives, good irrigation."},
    "Latur": {"primary": ["Soybean", "Tur", "Cotton"], "secondary": ["Jowar", "Wheat"], "reason": "Marathwada dryland farming. Drought-resistant crops preferred."},
    "Solapur": {"primary": ["Pomegranate", "Onion", "Jowar"], "secondary": ["Cotton", "Groundnut"], "reason": "Semi-arid conditions, pomegranate thrives here."},
    "Aurangabad": {"primary": ["Cotton", "Soybean", "Maize"], "secondary": ["Tur", "Wheat"], "reason": "Marathwada region, mix of Kharif and Rabi crops."},
    "Sangli": {"primary": ["Grapes", "Sugarcane", "Turmeric"], "secondary": ["Onion", "Chickpea"], "reason": "Export-quality grapes, major turmeric production center."},
    "Jalgaon": {"primary": ["Banana", "Cotton", "Maize"], "secondary": ["Wheat", "Tur"], "reason": "Banana capital of India. North Maharashtra banana belt."},
}

@router.get("/recommend")
def recommend_crops(district: str = "Nashik", season: str = "Kharif"):
    reco = RECOMMENDATIONS.get(district, RECOMMENDATIONS.get("Pune"))
    return {"district": district, "season": season, "recommendations": reco, "crop_calendar": CROP_CALENDAR}

@router.get("/profitability")
def calculate_profitability(crop: str = "Onion", area_acres: float = 1.0, irrigation: str = "drip"):
    yield_data = {
        "Onion": {"yield_per_acre": 120, "price_per_quintal": 1000, "cost_per_acre": 25000},
        "Cotton": {"yield_per_acre": 8, "price_per_quintal": 6000, "cost_per_acre": 35000},
        "Soybean": {"yield_per_acre": 12, "price_per_quintal": 4200, "cost_per_acre": 15000},
        "Grapes": {"yield_per_acre": 100, "price_per_quintal": 4500, "cost_per_acre": 80000},
        "Sugarcane": {"yield_per_acre": 350, "price_per_quintal": 300, "cost_per_acre": 40000},
        "Pomegranate": {"yield_per_acre": 80, "price_per_quintal": 6000, "cost_per_acre": 60000},
        "Wheat": {"yield_per_acre": 18, "price_per_quintal": 2250, "cost_per_acre": 12000},
        "Tur": {"yield_per_acre": 6, "price_per_quintal": 6500, "cost_per_acre": 18000},
        "Banana": {"yield_per_acre": 280, "price_per_quintal": 1100, "cost_per_acre": 45000},
        "Maize": {"yield_per_acre": 25, "price_per_quintal": 1750, "cost_per_acre": 14000},
    }
    d = yield_data.get(crop, yield_data["Onion"])
    irr_bonus = 1.2 if irrigation == "drip" else 1.0
    total_yield = d["yield_per_acre"] * area_acres * irr_bonus
    gross_revenue = total_yield * d["price_per_quintal"]
    total_cost = d["cost_per_acre"] * area_acres
    net_profit = gross_revenue - total_cost
    return {
        "crop": crop, "area_acres": area_acres, "irrigation": irrigation,
        "expected_yield_quintals": round(total_yield, 1),
        "gross_revenue_inr": round(gross_revenue, 0),
        "total_cost_inr": round(total_cost, 0),
        "net_profit_inr": round(net_profit, 0),
        "roi_percent": round((net_profit / total_cost) * 100, 1),
        "break_even_price": round(total_cost / total_yield, 0),
    }

@router.get("/calendar")
def get_crop_calendar():
    return {"calendar": CROP_CALENDAR}
