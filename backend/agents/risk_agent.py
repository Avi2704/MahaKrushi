"""
Hyperlocal Risk Radar Agent
Aggregates pest, disease, weather, market, and flood risk signals
into a structured risk summary for farmer's district.
"""
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from agents.base_agent import BaseAgent
import json

# Risk rules: condition checks → risk level
PEST_RISK_RULES = {
    "Cotton": [
        {"pest": "Pink Bollworm", "condition": lambda w: w.get("temperature", 28) > 27 and w.get("humidity", 65) > 55,
         "severity": "high", "actions": ["Set pheromone traps", "Inspect bolls weekly", "Apply Chlorpyrifos if >5 moths/trap"]},
        {"pest": "Whitefly", "condition": lambda w: w.get("temperature", 28) > 30 and w.get("humidity", 65) < 50,
         "severity": "medium", "actions": ["Apply neem oil spray 5ml/L", "Use yellow sticky traps"]},
    ],
    "Onion": [
        {"pest": "Thrips", "condition": lambda w: w.get("temperature", 28) > 25 and w.get("humidity", 65) < 60,
         "severity": "medium", "actions": ["Spray Imidacloprid 0.5ml/L", "Remove crop debris"]},
    ],
    "Tomato": [
        {"pest": "Fruit Borer", "condition": lambda w: w.get("humidity", 65) > 65,
         "severity": "high", "actions": ["Apply Spinosad 0.3ml/L", "Use pheromone traps"]},
    ],
    "Grapes": [
        {"pest": "Mealybug", "condition": lambda w: w.get("humidity", 65) > 60,
         "severity": "medium", "actions": ["Apply DANITOL spray", "Destroy ant colonies nearby"]},
    ],
    "Soybean": [
        {"pest": "Soybean Looper", "condition": lambda w: w.get("rainfall_mm", 0) > 10,
         "severity": "low", "actions": ["Scout fields 2x per week", "Apply Chlorantraniliprole if >1 larva/plant"]},
    ],
}

DISEASE_RISK_RULES = {
    "Cotton": [
        {"disease": "Root Rot", "condition": lambda w: w.get("rainfall_mm", 0) > 30 and w.get("temperature", 28) > 25,
         "severity": "high", "actions": ["Improve drainage", "Apply Metalaxyl fungicide"]},
    ],
    "Onion": [
        {"disease": "Purple Blotch", "condition": lambda w: w.get("humidity", 65) > 70,
         "severity": "medium", "actions": ["Apply Mancozeb 2.5g/L", "Avoid evening irrigation"]},
        {"disease": "Stemphylium Blight", "condition": lambda w: w.get("humidity", 65) > 80 and w.get("temperature", 28) > 22,
         "severity": "high", "actions": ["Apply Iprodione fungicide", "Increase spacing"]},
    ],
    "Tomato": [
        {"disease": "Early Blight", "condition": lambda w: w.get("humidity", 65) > 65 and w.get("temperature", 28) > 24,
         "severity": "medium", "actions": ["Remove infected leaves", "Spray Chlorothalonil"]},
        {"disease": "Late Blight", "condition": lambda w: w.get("humidity", 65) > 80 and w.get("temperature", 28) < 25,
         "severity": "critical", "actions": ["Spray Cymoxanil+Mancozeb immediately", "Remove affected plants"]},
    ],
    "Grapes": [
        {"disease": "Downy Mildew", "condition": lambda w: w.get("humidity", 65) > 75 and w.get("rainfall_mm", 0) > 5,
         "severity": "high", "actions": ["Spray Fosetyl-Al 2g/L", "Improve canopy ventilation"]},
        {"disease": "Powdery Mildew", "condition": lambda w: 55 < w.get("humidity", 65) < 75 and w.get("temperature", 28) > 25,
         "severity": "medium", "actions": ["Spray wettable sulfur 3g/L", "Prune overcrowded shoots"]},
    ],
    "Pomegranate": [
        {"disease": "Bacterial Blight", "condition": lambda w: w.get("rainfall_mm", 0) > 20 and w.get("humidity", 65) > 75,
         "severity": "high", "actions": ["Spray Copper Oxychloride", "Avoid overhead irrigation"]},
    ],
    "Wheat": [
        {"disease": "Rust", "condition": lambda w: w.get("humidity", 65) > 70 and 15 < w.get("temperature", 28) < 25,
         "severity": "medium", "actions": ["Spray Propiconazole 1ml/L", "Use resistant varieties"]},
    ],
}

WEATHER_RISK_RULES = [
    {"risk": "Extreme Heat", "condition": lambda w: w.get("temperature", 28) >= 42,
     "severity": "critical", "crops": "All",
     "actions": ["Shade sensitive crops", "Increase irrigation frequency", "Avoid outdoor work 11AM-4PM"]},
    {"risk": "Heavy Rainfall", "condition": lambda w: w.get("rainfall_mm", 0) >= 50,
     "severity": "high", "crops": "All",
     "actions": ["Check field drainage", "Delay harvesting", "Protect stored produce"]},
    {"risk": "High Wind", "condition": lambda w: w.get("wind_speed_kmh", 0) >= 40,
     "severity": "medium", "crops": "Grapes, Banana, Tomato",
     "actions": ["Stake tall crops", "Delay spraying operations", "Check greenhouse covers"]},
    {"risk": "Cold Wave", "condition": lambda w: w.get("temperature", 28) <= 8,
     "severity": "high", "crops": "All",
     "actions": ["Use crop covers/mulching", "Delay planting", "Protect seedlings"]},
    {"risk": "Drought Stress", "condition": lambda w: w.get("temperature", 28) > 38 and w.get("humidity", 65) < 35 and w.get("rainfall_mm", 0) < 1,
     "severity": "high", "crops": "All",
     "actions": ["Increase irrigation", "Apply mulch to conserve moisture", "Harvest if crop is mature"]},
]

MARKET_RISK_RULES = [
    {"risk": "Price Crash Risk", "condition": lambda prices: sum(1 for p in prices if p.get("trend") == "down") > 2,
     "severity": "high",
     "actions": ["Consider cold storage for perishables", "Explore direct buyer channels", "Split into multiple mandis"]},
    {"risk": "Price Volatility", "condition": lambda prices: any(p.get("trend") == "down" for p in prices),
     "severity": "medium",
     "actions": ["Monitor mandi prices daily", "Set price alerts", "Negotiate with buyers in advance"]},
]


class RiskAgent(BaseAgent):
    name = "RiskAgent"

    async def run(self, db: AsyncSession, farmer_id: int, **kwargs) -> dict:
        district = kwargs.get("district", "Nashik")
        crop = kwargs.get("crop", "Onion")
        weather = kwargs.get("weather", {})
        mandi_prices = kwargs.get("mandi_prices", [])
        active_cycles = kwargs.get("active_cycles", [])
        lang = kwargs.get("lang", "en")

        all_risks = []

        # Collect all crops from active cycles
        crops = list({c.get("crop", crop) for c in active_cycles}) or [crop]

        # Pest risks
        for c in crops:
            for rule in PEST_RISK_RULES.get(c, []):
                if rule["condition"](weather):
                    all_risks.append({
                        "risk_type": "pest",
                        "crop": c,
                        "title": f"{rule['pest']} — {c}",
                        "severity": rule["severity"],
                        "affected_crops": [c],
                        "recommended_actions": rule["actions"],
                        "description_en": f"Weather conditions (Temp: {weather.get('temperature', 28)}°C, Humidity: {weather.get('humidity', 65)}%) are favorable for {rule['pest']} attack on {c}.",
                        "description_mr": f"हवामान ({weather.get('temperature', 28)}°C, आर्द्रता {weather.get('humidity', 65)}%) {c} वर {rule['pest']} साठी अनुकूल आहे.",
                        "description_hi": f"मौसम ({weather.get('temperature', 28)}°C, नमी {weather.get('humidity', 65)}%) {c} पर {rule['pest']} के लिए अनुकूल है।",
                    })

        # Disease risks
        for c in crops:
            for rule in DISEASE_RISK_RULES.get(c, []):
                if rule["condition"](weather):
                    all_risks.append({
                        "risk_type": "disease",
                        "crop": c,
                        "title": f"{rule['disease']} — {c}",
                        "severity": rule["severity"],
                        "affected_crops": [c],
                        "recommended_actions": rule["actions"],
                        "description_en": f"{rule['disease']} risk detected for {c} due to current weather conditions.",
                        "description_mr": f"सध्याच्या हवामानात {c} वर {rule['disease']} चा धोका आहे.",
                        "description_hi": f"वर्तमान मौसम में {c} पर {rule['disease']} का खतरा है।",
                    })

        # Weather risks
        for rule in WEATHER_RISK_RULES:
            if rule["condition"](weather):
                all_risks.append({
                    "risk_type": "weather",
                    "crop": rule.get("crops", "All"),
                    "title": rule["risk"],
                    "severity": rule["severity"],
                    "affected_crops": crops,
                    "recommended_actions": rule["actions"],
                    "description_en": f"{rule['risk']} detected based on current weather data.",
                    "description_mr": f"सध्याच्या हवामानानुसार {rule['risk']} धोका आहे.",
                    "description_hi": f"वर्तमान मौसम डेटा के आधार पर {rule['risk']} का खतरा है।",
                })

        # Market risks
        for rule in MARKET_RISK_RULES:
            if rule["condition"](mandi_prices):
                all_risks.append({
                    "risk_type": "market",
                    "crop": "Multiple",
                    "title": rule["risk"],
                    "severity": rule["severity"],
                    "affected_crops": crops,
                    "recommended_actions": rule["actions"],
                    "description_en": f"{rule['risk']} detected from mandi price trend analysis.",
                    "description_mr": f"मंडी भाव विश्लेषणातून {rule['risk']} आढळला.",
                    "description_hi": f"मंडी मूल्य प्रवृत्ति से {rule['risk']} का पता चला।",
                })

        # Severity scoring
        severity_weight = {"critical": 4, "high": 3, "medium": 2, "low": 1}
        overall_risk_score = min(100, sum(severity_weight.get(r["severity"], 1) * 10 for r in all_risks))

        # Save critical/high alerts to DB
        try:
            from models.agri_intelligence import FarmRiskAlert
            for risk in all_risks:
                if risk["severity"] in ("critical", "high"):
                    alert = FarmRiskAlert(
                        farmer_id=farmer_id,
                        district_name=district,
                        risk_type=risk["risk_type"],
                        severity=risk["severity"],
                        title=risk["title"],
                        description_en=risk["description_en"],
                        description_mr=risk["description_mr"],
                        description_hi=risk["description_hi"],
                        affected_crops=json.dumps(risk["affected_crops"]),
                        recommended_actions=json.dumps(risk["recommended_actions"]),
                        is_active=True,
                        expires_at=datetime.utcnow() + timedelta(days=3),
                    )
                    db.add(alert)
            await db.commit()
        except Exception as e:
            print(f"[RiskAgent] DB save error: {e}")

        result = {
            "agent": self.name,
            "generated_at": datetime.utcnow().isoformat(),
            "district": district,
            "overall_risk_score": overall_risk_score,
            "total_risks": len(all_risks),
            "critical_count": sum(1 for r in all_risks if r["severity"] == "critical"),
            "high_count": sum(1 for r in all_risks if r["severity"] == "high"),
            "medium_count": sum(1 for r in all_risks if r["severity"] == "medium"),
            "low_count": sum(1 for r in all_risks if r["severity"] == "low"),
            "risks": all_risks,
            "explanation_en": f"Identified {len(all_risks)} risk(s) for {', '.join(crops)} in {district}. Overall risk score: {overall_risk_score}/100.",
            "explanation_mr": f"{district} मध्ये {', '.join(crops)} साठी {len(all_risks)} धोके आढळले. एकूण धोका स्कोअर: {overall_risk_score}/100.",
            "explanation_hi": f"{district} में {', '.join(crops)} के लिए {len(all_risks)} जोखिम पहचाने गए। कुल जोखिम स्कोर: {overall_risk_score}/100।",
        }

        await self.log_action(
            db, farmer_id,
            action_type="risk_assessment",
            input_summary=f"district={district}, crops={crops}",
            output_summary=f"risks={len(all_risks)}, score={overall_risk_score}",
            confidence_pct=80,
        )
        return result
