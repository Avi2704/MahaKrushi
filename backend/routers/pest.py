from fastapi import APIRouter

router = APIRouter()

PEST_RISK = {
    "Nagpur": {"pest": "Pink Bollworm", "risk_level": "Very High", "risk_score": 0.88, "crop": "Cotton", "advice": "Install pheromone traps immediately. Spray Chlorpyrifos. Monitor daily."},
    "Amravati": {"pest": "Pink Bollworm", "risk_level": "High", "risk_score": 0.75, "crop": "Cotton", "advice": "Preventive Bt sprays. Avoid late sowing of cotton."},
    "Yavatmal": {"pest": "Bollworm Complex", "risk_level": "High", "risk_score": 0.72, "crop": "Cotton", "advice": "Regular scouting. Use light traps. Application of NPV @ 250 LE/ha."},
    "Nashik": {"pest": "Grape Berry Moth", "risk_level": "Medium", "risk_score": 0.55, "crop": "Grapes", "advice": "Spray Imidacloprid. Maintain vineyard hygiene. Remove mummified berries."},
    "Latur": {"pest": "Pod Borer", "risk_level": "Medium", "risk_score": 0.60, "crop": "Tur", "advice": "Install light traps. Spray Quinalphos during 50% flowering."},
    "Pune": {"pest": "Onion Thrips", "risk_level": "Low", "risk_score": 0.35, "crop": "Onion", "advice": "Monitor field regularly. Spray Fipronil if threshold reached."},
    "Aurangabad": {"pest": "Soybean Stem Fly", "risk_level": "Medium", "risk_score": 0.58, "crop": "Soybean", "advice": "Seed treatment with Imidacloprid. Spray Dimethoate at 15 days."},
    "Kolhapur": {"pest": "Sugarcane Pyrilla", "risk_level": "Low", "risk_score": 0.30, "crop": "Sugarcane", "advice": "Release Epipyrops parasites. Spray Malathion 5% dust."},
}

@router.get("/risk/{district}")
def get_pest_risk(district: str):
    data = PEST_RISK.get(district, {"pest": "No High Risk", "risk_level": "Low", "risk_score": 0.20, "crop": "General", "advice": "Regular field monitoring recommended."})
    return {"district": district, **data}

@router.get("/risk/all")
def get_all_pest_risks():
    return {"pest_risks": PEST_RISK}
