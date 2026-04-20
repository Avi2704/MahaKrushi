"""
MahaKrushi AI — Agents Router
All AI agent endpoints: farm decision, harvest, profit, risk, buyer match, farm health.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from database import get_db
from core.deps import get_current_user
from models.user import User
from agents.orchestrator import AgentOrchestrator
from agents.farm_decision_agent import FarmDecisionAgent
from agents.harvest_agent import HarvestAgent
from agents.profit_agent import ProfitAgent
from agents.risk_agent import RiskAgent
from agents.buyer_agent import BuyerAgent
from typing import Optional

router = APIRouter(prefix="/api/agents", tags=["AI Agents"])

orchestrator = AgentOrchestrator()


async def _get_farmer_context(db: AsyncSession, user: User) -> dict:
    """Helper: load farmer context for any agent endpoint."""
    try:
        from models.geography import FarmerProfile, District
        from models.data_models import WeatherSnapshot, MandiPrice
        from models.agri_intelligence import CropCycle
        import json

        profile_res = await db.execute(
            select(FarmerProfile).where(FarmerProfile.user_id == user.id)
        )
        profile = profile_res.scalar_one_or_none()

        district = "Nashik"
        primary_crop = user.preferred_language and "Onion" or "Onion"
        lang = user.preferred_language or "en"

        if profile:
            if profile.district_id:
                dist_res = await db.execute(select(District).where(District.id == profile.district_id))
                d = dist_res.scalar_one_or_none()
                if d:
                    district = d.name
            primary_crop = profile.primary_crop or "Onion"

        # Latest weather
        wx_res = await db.execute(
            select(WeatherSnapshot)
            .where(WeatherSnapshot.district_name == district)
            .order_by(desc(WeatherSnapshot.fetched_at))
            .limit(1)
        )
        wx = wx_res.scalar_one_or_none()
        weather = {}
        if wx:
            weather = {
                "temperature": wx.temperature,
                "humidity": wx.humidity,
                "rainfall_mm": wx.rainfall_mm,
                "wind_speed_kmh": wx.wind_speed_kmh,
                "condition": wx.condition,
                "forecast": json.loads(wx.forecast_json or "[]"),
                "alerts": json.loads(wx.alerts_json or "[]"),
            }

        # Active crop cycles
        if profile:
            cycles_res = await db.execute(
                select(CropCycle)
                .where(CropCycle.farmer_profile_id == profile.id, CropCycle.is_active == True)
                .limit(10)
            )
            cycles = [
                {
                    "id": c.id, "crop": c.crop, "variety": c.variety,
                    "plot_acres": c.plot_acres, "stage": c.stage,
                    "sowing_date": c.sowing_date,
                    "expected_harvest_date": c.expected_harvest_date,
                    "expected_qty_qtl": c.expected_qty_qtl,
                }
                for c in cycles_res.scalars().all()
            ]
        else:
            cycles = []

        # Mandi prices
        mp_res = await db.execute(
            select(MandiPrice).order_by(desc(MandiPrice.fetched_at)).limit(40)
        )
        mandi_prices = [
            {"crop": mp.crop, "mandi_name": mp.mandi_name, "modal_price": mp.modal_price,
             "min_price": mp.min_price, "max_price": mp.max_price, "trend": mp.trend}
            for mp in mp_res.scalars().all()
        ]

        return {
            "farmer_id": user.id,
            "district": district,
            "primary_crop": primary_crop,
            "lang": lang,
            "weather": weather,
            "active_cycles": cycles,
            "mandi_prices": mandi_prices,
            "profile": profile,
        }
    except Exception as e:
        print(f"[agents router] context error: {e}")
        return {"farmer_id": user.id, "district": "Nashik", "primary_crop": "Onion",
                "lang": "en", "weather": {}, "active_cycles": [], "mandi_prices": []}


@router.post("/run")
async def run_all_agents(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Trigger full agent orchestration for the current farmer."""
    result = await orchestrator.run_for_farmer(db, current_user.id)
    return result


@router.get("/farm-decision")
async def get_farm_decision(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get today's AI-generated farm action plan."""
    ctx = await _get_farmer_context(db, current_user)
    agent = FarmDecisionAgent()
    result = await agent.run(
        db, current_user.id,
        district=ctx["district"],
        crop=ctx["primary_crop"],
        weather=ctx["weather"],
        active_cycles=ctx["active_cycles"],
        lang=ctx["lang"],
    )
    return result


@router.get("/farm-health")
async def get_farm_health(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get current farm health score and breakdown."""
    ctx = await _get_farmer_context(db, current_user)
    agent = FarmDecisionAgent()
    result = await agent.run(
        db, current_user.id,
        district=ctx["district"],
        crop=ctx["primary_crop"],
        weather=ctx["weather"],
        active_cycles=ctx["active_cycles"],
        lang=ctx["lang"],
    )
    # Return just the health score part + full actions as context
    return {
        "farm_health_score": result.get("farm_health_score", 0),
        "farm_health_breakdown": result.get("farm_health_breakdown", {}),
        "district": ctx["district"],
        "primary_crop": ctx["primary_crop"],
        "active_cycles_count": len(ctx["active_cycles"]),
        "action_count": result.get("action_count", 0),
        "actions": result.get("actions", []),
        "weather_summary": result.get("weather_summary", {}),
        "explanation_en": result.get("explanation_en", ""),
        "explanation_mr": result.get("explanation_mr", ""),
        "explanation_hi": result.get("explanation_hi", ""),
    }


@router.get("/harvest-intel")
async def get_harvest_intel(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get harvest readiness and forecast for all active crop cycles."""
    ctx = await _get_farmer_context(db, current_user)
    agent = HarvestAgent()
    result = await agent.run(
        db, current_user.id,
        active_cycles=ctx["active_cycles"],
        weather=ctx["weather"],
        lang=ctx["lang"],
    )
    return result


@router.get("/profit-engine")
async def get_profit_engine(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get 5 profit scenarios for each active crop cycle."""
    ctx = await _get_farmer_context(db, current_user)
    agent = ProfitAgent()
    result = await agent.run(
        db, current_user.id,
        active_cycles=ctx["active_cycles"],
        mandi_prices=ctx["mandi_prices"],
        district=ctx["district"],
        lang=ctx["lang"],
    )
    return result


@router.get("/risk-radar")
async def get_risk_radar(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get hyperlocal risk assessment (pest, disease, weather, market)."""
    ctx = await _get_farmer_context(db, current_user)
    agent = RiskAgent()
    result = await agent.run(
        db, current_user.id,
        district=ctx["district"],
        crop=ctx["primary_crop"],
        weather=ctx["weather"],
        mandi_prices=ctx["mandi_prices"],
        active_cycles=ctx["active_cycles"],
        lang=ctx["lang"],
    )
    return result


@router.get("/buyer-match")
async def get_buyer_match(
    crop: Optional[str] = Query(None),
    qty_qtl: Optional[float] = Query(10.0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get AI-matched buyers for farmer's produce."""
    ctx = await _get_farmer_context(db, current_user)
    target_crop = crop or ctx["primary_crop"]
    target_qty = qty_qtl or 10.0

    # Get current price for the crop
    current_price = 1000.0
    for mp in ctx["mandi_prices"]:
        if mp.get("crop", "").lower() == target_crop.lower():
            current_price = mp.get("modal_price", 1000.0)
            break

    agent = BuyerAgent()
    result = await agent.run(
        db, current_user.id,
        crop=target_crop,
        qty_qtl=target_qty,
        current_price=current_price,
        district=ctx["district"],
        active_cycles=ctx["active_cycles"],
        lang=ctx["lang"],
    )
    return result


@router.get("/actions")
async def get_agent_actions(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get audit log of all agent actions for current farmer."""
    from models.agri_intelligence import AgentAction
    res = await db.execute(
        select(AgentAction)
        .where(AgentAction.farmer_id == current_user.id)
        .order_by(desc(AgentAction.executed_at))
        .limit(limit)
    )
    actions = res.scalars().all()
    return {
        "total": len(actions),
        "actions": [
            {
                "id": a.id,
                "agent_name": a.agent_name,
                "action_type": a.action_type,
                "input_summary": a.input_summary,
                "output_summary": a.output_summary,
                "confidence_pct": a.confidence_pct,
                "executed_at": a.executed_at.isoformat() if a.executed_at else None,
            }
            for a in actions
        ]
    }


@router.get("/command-center")
async def get_command_center(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Single aggregated endpoint for the AI Command Center.
    Returns: farm health + today's actions + risk summary + harvest summary + profit best option.
    """
    ctx = await _get_farmer_context(db, current_user)

    # Run lightweight versions of all agents
    fd_agent = FarmDecisionAgent()
    risk_agent = RiskAgent()

    fd_result = await fd_agent.run(
        db, current_user.id,
        district=ctx["district"], crop=ctx["primary_crop"],
        weather=ctx["weather"], active_cycles=ctx["active_cycles"], lang=ctx["lang"],
    )

    risk_result = await risk_agent.run(
        db, current_user.id,
        district=ctx["district"], crop=ctx["primary_crop"],
        weather=ctx["weather"], mandi_prices=ctx["mandi_prices"],
        active_cycles=ctx["active_cycles"], lang=ctx["lang"],
    )

    # Get latest 5 agent actions  
    from models.agri_intelligence import AgentAction, FarmRiskAlert
    actions_res = await db.execute(
        select(AgentAction)
        .where(AgentAction.farmer_id == current_user.id)
        .order_by(desc(AgentAction.executed_at))
        .limit(5)
    )
    recent_actions = [
        {"agent": a.agent_name, "action": a.action_type,
         "summary": a.output_summary, "at": a.executed_at.isoformat() if a.executed_at else None}
        for a in actions_res.scalars().all()
    ]

    return {
        "farmer": {
            "id": current_user.id,
            "name": current_user.full_name,
            "district": ctx["district"],
            "primary_crop": ctx["primary_crop"],
            "active_cycles": len(ctx["active_cycles"]),
        },
        "farm_health": {
            "score": fd_result.get("farm_health_score", 0),
            "breakdown": fd_result.get("farm_health_breakdown", {}),
        },
        "today_actions": fd_result.get("actions", [])[:5],
        "risk_summary": {
            "overall_score": risk_result.get("overall_risk_score", 0),
            "total_risks": risk_result.get("total_risks", 0),
            "critical_count": risk_result.get("critical_count", 0),
            "high_count": risk_result.get("high_count", 0),
            "top_risks": risk_result.get("risks", [])[:3],
        },
        "active_cycles_summary": ctx["active_cycles"],
        "recent_agent_actions": recent_actions,
        "weather": ctx["weather"],
        "generated_at": __import__("datetime").datetime.utcnow().isoformat(),
    }
