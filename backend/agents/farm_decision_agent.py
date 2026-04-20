"""
Farm Decision Agent
Monitors crop stage, weather, soil, disease risk, irrigation — generates
today's priority action plan for a farmer. Runs every 2 hours via scheduler.
"""
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from agents.base_agent import BaseAgent


class FarmDecisionAgent(BaseAgent):
    name = "FarmDecisionAgent"

    async def run(self, db: AsyncSession, farmer_id: int, **kwargs) -> dict:
        """
        Generate today's farm action plan.
        Inputs: weather snapshot, active crop cycles, disease risk
        Output: priority-sorted action list with explanations
        """
        district = kwargs.get("district", "Nashik")
        crop = kwargs.get("crop", "Unknown")
        weather = kwargs.get("weather", {})
        lang = kwargs.get("lang", "en")
        active_cycles = kwargs.get("active_cycles", [])

        actions = []
        warnings = []
        tips = []

        temp = weather.get("temperature", 28)
        rain = weather.get("rainfall_mm", 0)
        humidity = weather.get("humidity", 65)
        wind = weather.get("wind_speed_kmh", 10)
        forecast = weather.get("forecast", [])
        rain_tomorrow = forecast[0]["rain"] if forecast else 0

        # ── Irrigation Decision ────────────────────────────────────────
        if rain > 10 or rain_tomorrow > 15:
            actions.append({
                "priority": 1,
                "category": "irrigation",
                "icon": "🌧️",
                "action_en": f"Skip irrigation today — rain of {rain}mm recorded (tomorrow forecast: {rain_tomorrow}mm). Check field drainage.",
                "action_mr": f"आज सिंचन टाळा — {rain}mm पाऊस झाला आहे. शेताचा निचरा तपासा.",
                "action_hi": f"आज सिंचाई न करें — {rain}mm बारिश हुई। जल निकासी जांचें।",
                "severity": "info",
            })
        elif temp > 35 and humidity < 45 and rain < 2:
            actions.append({
                "priority": 1,
                "category": "irrigation",
                "icon": "💧",
                "action_en": f"Irrigate early morning (6–8 AM) — hot and dry ({temp}°C, {humidity}% humidity). Deficit stress risk.",
                "action_mr": f"सकाळी ६–८ वाजता सिंचन करा — उन्ह ({temp}°C, आर्द्रता {humidity}%). पाण्याची कमतरता धोकादायक.",
                "action_hi": f"सुबह 6–8 बजे सिंचाई करें — गर्म मौसम ({temp}°C, नमी {humidity}%)।",
                "severity": "high",
            })

        # ── Spraying Decision ──────────────────────────────────────────
        if wind > 25 or rain > 5:
            warnings.append({
                "priority": 2,
                "category": "spraying",
                "icon": "🚫",
                "action_en": "Avoid pesticide/fungicide spraying — high wind or rain reduces effectiveness by 60%+.",
                "action_mr": "आज फवारणी टाळा — वाऱ्यामुळे/पावसामुळे परिणामकारकता ६०% कमी होते.",
                "action_hi": "आज कीटनाशक छिड़काव न करें — तेज हवा/बारिश से प्रभावशीलता ६०% कम हो जाती है।",
                "severity": "warning",
            })
        elif humidity > 80 and temp > 24:
            warnings.append({
                "priority": 2,
                "category": "disease",
                "icon": "⚠️",
                "action_en": f"High fungal disease risk — humidity {humidity}% with temp {temp}°C. Inspect crop leaves, apply preventive fungicide if spotted.",
                "action_mr": f"बुरशीजन्य रोगाचा धोका — आर्द्रता {humidity}%, तापमान {temp}°C. पानांची तपासणी करा.",
                "action_hi": f"फफूंद रोग का उच्च जोखिम — नमी {humidity}%, तापमान {temp}°C। पत्तों की जांच करें।",
                "severity": "high",
            })

        # ── Crop-stage based advice ────────────────────────────────────
        for cycle in active_cycles:
            stage = cycle.get("stage", "growth")
            crop_name = cycle.get("crop", crop)
            if stage == "flowering" and humidity > 75:
                actions.append({
                    "priority": 1,
                    "category": "crop_care",
                    "icon": "🌸",
                    "action_en": f"{crop_name} is in flowering stage — reduce humidity stress, avoid evening irrigation. Critical yield window.",
                    "action_mr": f"{crop_name} फुलोरा अवस्थेत — संध्याकाळी सिंचन टाळा. उत्पादनावर परिणाम होईल.",
                    "action_hi": f"{crop_name} फूल अवस्था में — शाम को सिंचाई न करें। उपज पर असर पड़ेगा।",
                    "severity": "high",
                })
            elif stage == "maturity":
                actions.append({
                    "priority": 1,
                    "category": "harvest",
                    "icon": "🌾",
                    "action_en": f"{crop_name} is approaching maturity — assess readiness, check moisture content, prepare harvesting equipment.",
                    "action_mr": f"{crop_name} परिपक्व होत आहे — कापणीची तयारी करा, ओलावा तपासा.",
                    "action_hi": f"{crop_name} परिपक्वता के करीब — कटाई की तैयारी करें।",
                    "severity": "medium",
                })

        # ── Heat stress ────────────────────────────────────────────────
        if temp >= 42:
            warnings.append({
                "priority": 1,
                "category": "safety",
                "icon": "🌡️",
                "action_en": f"Extreme heat {temp}°C — avoid outdoor work 11AM–4PM. Water livestock frequently. Heat stress risk for crops.",
                "action_mr": f"तीव्र उष्णता {temp}°C — सकाळी ११ ते संध्याकाळी ४ बाहेर काम टाळा. जनावरांना पाणी द्या.",
                "action_hi": f"अत्यधिक गर्मी {temp}°C — दोपहर 11-4 बजे बाहर काम न करें।",
                "severity": "critical",
            })

        # ── General positive tip ───────────────────────────────────────
        if rain < 3 and wind < 15 and 20 < temp < 35:
            tips.append({
                "priority": 3,
                "category": "general",
                "icon": "✅",
                "action_en": "Good weather for field inspection, fertilizer application, or weed management today.",
                "action_mr": "आज हवामान शेतकामासाठी उत्तम — खत, तण नियंत्रण, पीक तपासणी करा.",
                "action_hi": "आज का मौसम खेती के लिए उत्तम — खाद, खरपतवार नियंत्रण करें।",
                "severity": "info",
            })

        all_actions = sorted(actions + warnings + tips, key=lambda x: x["priority"])

        farm_health = self._compute_farm_health(weather, active_cycles)

        result = {
            "agent": self.name,
            "generated_at": datetime.utcnow().isoformat(),
            "district": district,
            "farm_health_score": farm_health["score"],
            "farm_health_breakdown": farm_health["breakdown"],
            "action_count": len(all_actions),
            "actions": all_actions,
            "weather_summary": {
                "temp": temp, "rain": rain, "humidity": humidity,
                "wind": wind, "rain_tomorrow": rain_tomorrow
            },
            "explanation_en": f"Analyzed weather data ({temp}°C, {humidity}% humidity, {rain}mm rain) and {len(active_cycles)} active crop cycle(s) to generate {len(all_actions)} priority action(s).",
            "explanation_mr": f"हवामान ({temp}°C, आर्द्रता {humidity}%, पाऊस {rain}mm) आणि {len(active_cycles)} पीक चक्र विश्लेषण करून {len(all_actions)} कृती सुचवल्या.",
            "explanation_hi": f"मौसम ({temp}°C, नमी {humidity}%, बारिश {rain}mm) और {len(active_cycles)} सक्रिय फसल चक्र का विश्लेषण कर {len(all_actions)} कार्य सुझाए।",
        }

        await self.log_action(
            db, farmer_id,
            action_type="daily_farm_plan",
            input_summary=f"district={district}, temp={temp}, rain={rain}, cycles={len(active_cycles)}",
            output_summary=f"farm_health={farm_health['score']}, actions={len(all_actions)}",
            confidence_pct=80,
        )
        return result

    def _compute_farm_health(self, weather: dict, active_cycles: list) -> dict:
        """Compute farm health score (0–100) from weather + cycle data."""
        temp = weather.get("temperature", 28)
        rain = weather.get("rainfall_mm", 0)
        humidity = weather.get("humidity", 65)
        wind = weather.get("wind_speed_kmh", 10)

        # Weather fitness (0–25)
        weather_score = 25
        if temp > 42 or temp < 5:
            weather_score -= 15
        elif temp > 38 or temp < 10:
            weather_score -= 8
        if rain > 80:
            weather_score -= 8
        if wind > 40:
            weather_score -= 5
        weather_score = max(0, weather_score)

        # Humidity / disease risk (0–25)
        humidity_score = 25
        if humidity > 85:
            humidity_score -= 15
        elif humidity > 75:
            humidity_score -= 8
        if rain > 50:
            humidity_score -= 5
        humidity_score = max(0, humidity_score)

        # Crop cycle presence (0–25)
        cycle_score = 0
        if active_cycles:
            cycle_score = min(25, len(active_cycles) * 12)
            for c in active_cycles:
                if c.get("stage") in ["maturity", "harvested"]:
                    cycle_score = min(25, cycle_score + 5)

        # Market timing proxy (0–25) — fixed moderate for now
        market_score = 18

        total = weather_score + humidity_score + cycle_score + market_score

        return {
            "score": min(100, total),
            "breakdown": {
                "weather_fitness": weather_score,
                "disease_risk_inverse": humidity_score,
                "crop_cycle_health": cycle_score,
                "market_timing": market_score,
            }
        }
