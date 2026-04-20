"""
Harvest Prediction Agent
Predicts harvest date, quantity, quality grade, and readiness score
for a farmer's active crop cycles using crop stage + weather data.
"""
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from agents.base_agent import BaseAgent
import json

# Approximate days-from-sowing for each crop at each stage
CROP_MATURITY_DAYS = {
    "Onion":       {"germination": 15, "growth": 45, "flowering": 75, "maturity": 110, "harvest": 120},
    "Cotton":      {"germination": 20, "growth": 60, "flowering": 90, "maturity": 150, "harvest": 160},
    "Soybean":     {"germination": 10, "growth": 40, "flowering": 65, "maturity": 95,  "harvest": 100},
    "Tomato":      {"germination": 12, "growth": 35, "flowering": 60, "maturity": 80,  "harvest": 90},
    "Grapes":      {"germination": 20, "growth": 90, "flowering": 120,"maturity": 150, "harvest": 160},
    "Pomegranate": {"germination": 30, "growth": 90, "flowering": 150,"maturity": 200, "harvest": 210},
    "Wheat":       {"germination": 8,  "growth": 45, "flowering": 75, "maturity": 110, "harvest": 120},
    "Jowar":       {"germination": 7,  "growth": 40, "flowering": 65, "maturity": 95,  "harvest": 105},
    "Maize":       {"germination": 8,  "growth": 35, "flowering": 55, "maturity": 85,  "harvest": 95},
    "Tur":         {"germination": 10, "growth": 50, "flowering": 100,"maturity": 150, "harvest": 160},
    "Banana":      {"germination": 30, "growth": 90, "flowering": 240,"maturity": 330, "harvest": 365},
    "Sugarcane":   {"germination": 30, "growth": 120,"flowering": 270,"maturity": 330, "harvest": 365},
    "Gram":        {"germination": 7,  "growth": 35, "flowering": 55, "maturity": 80,  "harvest": 90},
    "default":     {"germination": 12, "growth": 45, "flowering": 75, "maturity": 110, "harvest": 120},
}

# Expected yield per acre (quintals)
CROP_YIELD_PER_ACRE = {
    "Onion": 80, "Cotton": 12, "Soybean": 10, "Tomato": 120, "Grapes": 80,
    "Pomegranate": 50, "Wheat": 18, "Jowar": 12, "Maize": 20, "Tur": 8,
    "Banana": 200, "Sugarcane": 400, "Gram": 8, "default": 15,
}


class HarvestAgent(BaseAgent):
    name = "HarvestAgent"

    async def run(self, db: AsyncSession, farmer_id: int, **kwargs) -> dict:
        active_cycles = kwargs.get("active_cycles", [])
        weather = kwargs.get("weather", {})
        lang = kwargs.get("lang", "en")

        forecasts = []
        for cycle in active_cycles:
            forecast = self._forecast_cycle(cycle, weather)
            forecasts.append(forecast)

        # Save forecasts to DB
        if forecasts:
            try:
                from models.agri_intelligence import HarvestForecast
                for fc in forecasts:
                    hf = HarvestForecast(
                        crop_cycle_id=fc["crop_cycle_id"],
                        predicted_date=fc["predicted_date"],
                        predicted_qty_qtl=fc["predicted_qty_qtl"],
                        predicted_grade=fc["predicted_grade"],
                        confidence_pct=fc["confidence_pct"],
                        weather_risk=fc["weather_risk"],
                        readiness_score=fc["readiness_score"],
                        days_to_harvest=fc["days_to_harvest"],
                        agent_reasoning=json.dumps(fc["signals"]),
                        generated_at=datetime.utcnow(),
                    )
                    db.add(hf)
                await db.commit()
            except Exception as e:
                print(f"[HarvestAgent] DB save error: {e}")

        best = max(forecasts, key=lambda x: x["readiness_score"]) if forecasts else None

        en_best = f"Most ready: {best['crop']} with readiness score {best['readiness_score']}/100." if best else "No active cycles."
        mr_best = f"{best['crop']} सर्वात तयार — {best['readiness_score']}/100 स्कोअर." if best else ""
        hi_best = f"{best['crop']} सबसे तैयार — {best['readiness_score']}/100 स्कोर।" if best else ""

        result = {
            "agent": self.name,
            "generated_at": datetime.utcnow().isoformat(),
            "total_active_cycles": len(active_cycles),
            "forecasts": forecasts,
            "most_ready": best,
            "explanation_en": f"Analyzed {len(active_cycles)} crop cycle(s). {en_best}",
            "explanation_mr": f"{len(active_cycles)} पीक चक्रांचे विश्लेषण केले. {mr_best}",
            "explanation_hi": f"{len(active_cycles)} फसल चक्र का विश्लेषण किया। {hi_best}",
        }

        await self.log_action(
            db, farmer_id,
            action_type="harvest_forecast",
            input_summary=f"cycles={len(active_cycles)}",
            output_summary=f"forecasts={len(forecasts)}, best_readiness={best['readiness_score'] if best else 0}",
            confidence_pct=73,
        )
        return result

    def _forecast_cycle(self, cycle: dict, weather: dict) -> dict:
        crop = cycle.get("crop", "default")
        sowing_date_str = cycle.get("sowing_date", "")
        plot_acres = cycle.get("plot_acres", 1.0) or 1.0
        stage = cycle.get("stage", "growth")
        cycle_id = cycle.get("id", 0)

        # Parse sowing date
        try:
            sowing_date = datetime.strptime(sowing_date_str, "%Y-%m-%d")
        except Exception:
            sowing_date = datetime.utcnow() - timedelta(days=60)

        days_elapsed = (datetime.utcnow() - sowing_date).days
        maturity_map = CROP_MATURITY_DAYS.get(crop, CROP_MATURITY_DAYS["default"])
        harvest_day = maturity_map["harvest"]
        days_to_harvest = max(0, harvest_day - days_elapsed)
        predicted_date = (datetime.utcnow() + timedelta(days=days_to_harvest)).strftime("%Y-%m-%d")

        # Readiness score
        if days_elapsed >= harvest_day:
            readiness = 100
        else:
            progress = (days_elapsed / harvest_day)
            readiness = int(progress * 100)

        # Weather risk
        temp = weather.get("temperature", 28)
        humidity = weather.get("humidity", 65)
        rain = weather.get("rainfall_mm", 0)
        weather_risk = "low"
        if humidity > 80 or rain > 15:
            weather_risk = "high"
        elif humidity > 70 or temp > 38:
            weather_risk = "medium"

        # Predicted qty — adjust for weather risk
        base_yield = CROP_YIELD_PER_ACRE.get(crop, 15)
        if weather_risk == "high":
            qty_factor = 0.82
        elif weather_risk == "medium":
            qty_factor = 0.92
        else:
            qty_factor = 1.0

        predicted_qty = round(base_yield * plot_acres * qty_factor, 1)

        # Grade prediction
        if humidity > 80 or weather_risk == "high":
            grade = "B"
        elif readiness >= 90 and weather_risk == "low":
            grade = "A"
        else:
            grade = "B"

        # Confidence
        confidence = max(50, min(90, 85 - (days_to_harvest // 10)))

        signals = {
            "days_elapsed": days_elapsed,
            "days_to_harvest": days_to_harvest,
            "weather_risk": weather_risk,
            "temp": temp,
            "humidity": humidity,
            "rain": rain,
        }

        return {
            "crop_cycle_id": cycle_id,
            "crop": crop,
            "stage": stage,
            "plot_acres": plot_acres,
            "readiness_score": readiness,
            "predicted_date": predicted_date,
            "days_to_harvest": days_to_harvest,
            "predicted_qty_qtl": predicted_qty,
            "predicted_grade": grade,
            "confidence_pct": confidence,
            "weather_risk": weather_risk,
            "signals": signals,
        }
