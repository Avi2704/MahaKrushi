"""
MahaKrushi AI — Agent Orchestrator
Coordinates all agents in the correct dependency order.
Called by APScheduler and by manual /api/agents/run endpoint.
"""
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from agents.farm_decision_agent import FarmDecisionAgent
from agents.harvest_agent import HarvestAgent
from agents.profit_agent import ProfitAgent
from agents.risk_agent import RiskAgent
from agents.buyer_agent import BuyerAgent


class AgentOrchestrator:
    """Runs all agents in correct dependency order for a given farmer."""

    def __init__(self):
        self.farm_agent = FarmDecisionAgent()
        self.harvest_agent = HarvestAgent()
        self.profit_agent = ProfitAgent()
        self.risk_agent = RiskAgent()
        self.buyer_agent = BuyerAgent()

    async def run_for_farmer(self, db: AsyncSession, farmer_id: int) -> dict:
        """
        Full pipeline for a single farmer:
        1. Load context (weather, crop cycles, mandi prices)
        2. Run Farm Decision Agent
        3. Run Harvest Agent
        4. Run Risk Agent
        5. Run Profit Agent (depends on harvest + mandi)
        6. Run Buyer Agent (depends on harvest)
        """
        t0 = datetime.utcnow()
        errors = {}
        results = {}

        # ── Step 0: Load context ─────────────────────────────────────
        ctx = await self._load_farmer_context(db, farmer_id)
        if not ctx:
            return {"error": "Farmer context not found", "farmer_id": farmer_id}

        # ── Step 1: Farm Decision Agent ──────────────────────────────
        try:
            results["farm_decision"] = await self.farm_agent.run(
                db, farmer_id,
                district=ctx["district"],
                crop=ctx["primary_crop"],
                weather=ctx["weather"],
                active_cycles=ctx["active_cycles"],
                lang=ctx["lang"],
            )
        except Exception as e:
            errors["farm_decision"] = str(e)
            print(f"[Orchestrator] FarmDecisionAgent error: {e}")

        # ── Step 2: Harvest Agent ────────────────────────────────────
        try:
            results["harvest"] = await self.harvest_agent.run(
                db, farmer_id,
                active_cycles=ctx["active_cycles"],
                weather=ctx["weather"],
                lang=ctx["lang"],
            )
        except Exception as e:
            errors["harvest"] = str(e)
            print(f"[Orchestrator] HarvestAgent error: {e}")

        # ── Step 3: Risk Agent ───────────────────────────────────────
        try:
            results["risk"] = await self.risk_agent.run(
                db, farmer_id,
                district=ctx["district"],
                crop=ctx["primary_crop"],
                weather=ctx["weather"],
                mandi_prices=ctx["mandi_prices"],
                active_cycles=ctx["active_cycles"],
                lang=ctx["lang"],
            )
        except Exception as e:
            errors["risk"] = str(e)
            print(f"[Orchestrator] RiskAgent error: {e}")

        # ── Step 4: Profit Agent ─────────────────────────────────────
        try:
            results["profit"] = await self.profit_agent.run(
                db, farmer_id,
                active_cycles=ctx["active_cycles"],
                mandi_prices=ctx["mandi_prices"],
                district=ctx["district"],
                lang=ctx["lang"],
            )
        except Exception as e:
            errors["profit"] = str(e)
            print(f"[Orchestrator] ProfitAgent error: {e}")

        # ── Step 5: Buyer Agent ──────────────────────────────────────
        try:
            # Use first active cycle for buyer matching
            if ctx["active_cycles"]:
                fc = ctx["active_cycles"][0]
                crop_price = 1000.0
                for mp in ctx["mandi_prices"]:
                    if mp.get("crop", "").lower() == fc.get("crop", "").lower():
                        crop_price = mp.get("modal_price", 1000.0)
                        break
                results["buyer_match"] = await self.buyer_agent.run(
                    db, farmer_id,
                    crop=fc.get("crop", ctx["primary_crop"]),
                    qty_qtl=fc.get("expected_qty_qtl", 10.0) or 10.0,
                    current_price=crop_price,
                    district=ctx["district"],
                    active_cycles=ctx["active_cycles"],
                    lang=ctx["lang"],
                )
        except Exception as e:
            errors["buyer_match"] = str(e)
            print(f"[Orchestrator] BuyerAgent error: {e}")

        elapsed = (datetime.utcnow() - t0).total_seconds()

        return {
            "orchestrator": "AgentOrchestrator",
            "farmer_id": farmer_id,
            "district": ctx["district"],
            "primary_crop": ctx["primary_crop"],
            "agents_run": list(results.keys()),
            "agents_failed": list(errors.keys()),
            "elapsed_seconds": round(elapsed, 2),
            "results": results,
            "errors": errors,
            "generated_at": t0.isoformat(),
        }

    async def _load_farmer_context(self, db: AsyncSession, farmer_id: int) -> dict:
        """Load all context data needed by agents."""
        try:
            from models.geography import FarmerProfile, District
            from models.user import User
            from models.data_models import WeatherSnapshot, MandiPrice
            from models.agri_intelligence import CropCycle
            from sqlalchemy import select, desc

            # Get user + profile
            user_res = await db.execute(select(User).where(User.id == farmer_id))
            user = user_res.scalar_one_or_none()
            if not user:
                return None

            profile_res = await db.execute(
                select(FarmerProfile).where(FarmerProfile.user_id == farmer_id)
            )
            profile = profile_res.scalar_one_or_none()

            district = "Nashik"
            primary_crop = "Onion"
            lang = getattr(user, "preferred_language", "en") or "en"

            if profile:
                if profile.district:
                    district = profile.district.name
                elif profile.district_id:
                    dist_res = await db.execute(select(District).where(District.id == profile.district_id))
                    d = dist_res.scalar_one_or_none()
                    if d:
                        district = d.name
                primary_crop = profile.primary_crop or "Onion"

            # Get latest weather for district
            wx_res = await db.execute(
                select(WeatherSnapshot)
                .where(WeatherSnapshot.district_name == district)
                .order_by(desc(WeatherSnapshot.fetched_at))
                .limit(1)
            )
            wx = wx_res.scalar_one_or_none()
            weather = {}
            if wx:
                import json as _json
                weather = {
                    "temperature": wx.temperature,
                    "humidity": wx.humidity,
                    "rainfall_mm": wx.rainfall_mm,
                    "wind_speed_kmh": wx.wind_speed_kmh,
                    "condition": wx.condition,
                    "forecast": _json.loads(wx.forecast_json or "[]"),
                    "alerts": _json.loads(wx.alerts_json or "[]"),
                }

            # Get active crop cycles for this farmer
            cycles_res = await db.execute(
                select(CropCycle)
                .where(
                    CropCycle.farmer_profile_id == (profile.id if profile else 0),
                    CropCycle.is_active == True
                )
                .limit(10)
            )
            cycles = cycles_res.scalars().all()
            active_cycles = [
                {
                    "id": c.id,
                    "crop": c.crop,
                    "variety": c.variety,
                    "plot_acres": c.plot_acres,
                    "stage": c.stage,
                    "sowing_date": c.sowing_date,
                    "expected_harvest_date": c.expected_harvest_date,
                    "expected_qty_qtl": c.expected_qty_qtl,
                }
                for c in cycles
            ]

            # Get latest mandi prices
            mp_res = await db.execute(
                select(MandiPrice)
                .order_by(desc(MandiPrice.fetched_at))
                .limit(40)
            )
            mandi_prices = [
                {
                    "crop": mp.crop,
                    "mandi_name": mp.mandi_name,
                    "district_name": mp.district_name,
                    "modal_price": mp.modal_price,
                    "min_price": mp.min_price,
                    "max_price": mp.max_price,
                    "trend": mp.trend,
                }
                for mp in mp_res.scalars().all()
            ]

            return {
                "farmer_id": farmer_id,
                "district": district,
                "primary_crop": primary_crop,
                "lang": lang,
                "weather": weather,
                "active_cycles": active_cycles,
                "mandi_prices": mandi_prices,
            }

        except Exception as e:
            print(f"[Orchestrator] context load error: {e}")
            return {}
