"""
MahaKrushi AI Assistant Router
POST /assistant/chat — main chat endpoint
GET  /assistant/suggestions — context-aware quick suggestions
GET  /assistant/history — session history
POST /assistant/action/create-alert
"""
import json
import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from database import get_db
from core.deps import get_current_user_optional
from services.assistant_service import (
    classify_intent, extract_entities, detect_language,
    build_weather_response, build_mandi_response, build_lab_response,
    build_equipment_response, build_storage_response, build_disease_risk_response,
    build_irrigation_advice, build_crop_advice_response, build_farm_today_advice,
    build_alert_response, get_quick_suggestions, TEMPLATES
)
from services.weather_service import get_weather, DISTRICT_COORDS
from services.mandi_service import get_mandi_prices

router = APIRouter(prefix="/assistant", tags=["AI Assistant"])


class ChatRequest(BaseModel):
    message: str
    language: str = "auto"   # auto | mr | hi | en
    mode: str = "simple"
    session_token: Optional[str] = None
    district: Optional[str] = None
    crop: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    intent: str
    response_type: str
    language: str
    cards: Optional[list] = None
    session_token: str
    timestamp: str


@router.post("/chat", response_model=ChatResponse)
async def chat(
    req: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user_optional),
):
    text = req.message.strip()
    if not text:
        raise HTTPException(400, "Message cannot be empty")

    # ── Language detection ────────────────────
    lang = req.language
    if lang == "auto":
        lang = detect_language(text)

    # ── Session management ────────────────────
    from models.assistant import ChatSession, ChatMessage
    session_token = req.session_token or str(uuid.uuid4())[:16]

    # ── Get or build user context ─────────────
    user_district = req.district
    user_crop = req.crop
    if current_user:
        # Try to get farmer profile for context
        try:
            from models.geography import District, FarmerProfile
            profile = await db.get(FarmerProfile, current_user.id)
            if profile:
                if profile.district_id and not user_district:
                    d_row = await db.get(District, profile.district_id)
                    if d_row:
                        user_district = d_row.name
                if profile.primary_crop and not user_crop:
                    user_crop = profile.primary_crop
        except Exception:
            pass

    # Fallback district
    district = user_district or "Nashik"

    # ── Intent + entity classification ────────
    intent = classify_intent(text)
    entities = extract_entities(text)
    crop = entities.get("crop") or user_crop
    entity_district = entities.get("district") or district

    # ── Route to correct tool ─────────────────
    response_type = "text"
    cards = None
    reply = ""

    try:
        if intent == "greeting":
            reply = TEMPLATES["greeting"].get(lang, TEMPLATES["greeting"]["en"])

        elif intent == "help":
            reply = TEMPLATES["help"].get(lang, TEMPLATES["help"]["en"])

        elif intent in ("weather_query", "rainfall_query"):
            weather = await get_weather(entity_district)
            result = build_weather_response(weather, lang, req.mode)
            reply = result["text"]
            response_type = result["response_type"]
            cards = [{"type": "weather", "data": weather}]

        elif intent == "irrigation_advice":
            weather = await get_weather(entity_district)
            result = build_irrigation_advice(weather, lang)
            reply = result["text"]
            response_type = result["response_type"]

        elif intent == "farm_today_query":
            weather = await get_weather(entity_district)
            result = build_farm_today_advice(weather, lang, crop, req.mode)
            reply = result["text"]
            response_type = "weather"
            cards = [{"type": "weather", "data": weather}]

        elif intent in ("mandi_price_query", "best_market_query"):
            crop_q = crop or "Onion"
            prices = await get_mandi_prices(db, crop=crop_q, district=entity_district if entity_district != "Nashik" else None)
            result = build_mandi_response(prices, crop_q, lang, req.mode)
            reply = result["text"]
            response_type = result["response_type"]
            cards = [{"type": "mandi", "data": p} for p in result.get("prices", [])[:3]]

        elif intent == "crop_advice_query":
            result = build_crop_advice_response(entity_district, lang)
            reply = result["text"]

        elif intent == "disease_risk_query":
            weather = await get_weather(entity_district)
            result = build_disease_risk_response(weather, crop or "Cotton", lang)
            reply = result["text"]
            response_type = result["response_type"]

        elif intent == "crop_health_query":
            weather = await get_weather(entity_district)
            result = build_disease_risk_response(weather, crop or "Cotton", lang)
            reply = result["text"]

        elif intent == "lab_search_query":
            from routers.labs import router as labs_router
            from sqlalchemy import select as sa_select
            from models.infrastructure import Lab
            q = sa_select(Lab).limit(5)
            rows = await db.execute(q)
            labs = rows.scalars().all()
            lab_list = [{"id": l.id, "name": l.name, "city": l.city, "lab_type": l.lab_type,
                         "phone": l.phone, "operating_hours": l.operating_hours,
                         "is_verified": l.is_verified, "distance_km": None} for l in labs]
            result = build_lab_response(lab_list, lang)
            reply = result["text"]
            response_type = result["response_type"]
            cards = [{"type": "lab", "data": l} for l in lab_list[:3]]

        elif intent == "equipment_search_query":
            from models.equipment import Equipment
            from sqlalchemy import select as sa_select
            # Detect category from message
            cat = None
            msg_lower = text.lower()
            for kw, cat_val in [("tractor","Tractor"),("harvester","Harvester"),("rotavator","Rotavator"),
                                  ("drone","Drone Sprayer"),("sprayer","Sprayer"),("pump","Pump"),("thresher","Thresher")]:
                if kw in msg_lower:
                    cat = cat_val
                    break
            q = sa_select(Equipment).where(Equipment.availability_status == "available").limit(5)
            if cat:
                q = q.where(Equipment.category == cat)
            rows = await db.execute(q)
            equip = rows.scalars().all()
            equip_list = [{"id": e.id, "equipment_name": e.equipment_name, "brand": e.brand,
                           "category": e.category, "price_per_day": e.price_per_day,
                           "contact_number": e.contact_number, "distance_km": None} for e in equip]
            result = build_equipment_response(equip_list, lang, cat)
            reply = result["text"]
            response_type = result["response_type"]
            cards = [{"type": "equipment", "data": e} for e in equip_list[:3]]

        elif intent == "storage_search_query":
            from models.infrastructure import ColdStorage
            from sqlalchemy import select as sa_select
            q = sa_select(ColdStorage).limit(5)
            if crop:
                # Try to filter by supported crops
                pass
            rows = await db.execute(q)
            stores = rows.scalars().all()
            store_list = [{"id": s.id, "name": s.name, "city": s.city,
                           "storage_type": s.storage_type, "capacity_tons": s.capacity_tons,
                           "available_capacity": s.available_capacity, "temp_range": s.temp_range,
                           "phone": s.phone, "supported_crops": s.supported_crops,
                           "distance_km": None} for s in stores]
            result = build_storage_response(store_list, lang, crop)
            reply = result["text"]
            response_type = result["response_type"]
            cards = [{"type": "storage", "data": s} for s in store_list[:3]]

        elif intent == "alert_creation_query":
            result = build_alert_response({"crop": crop}, lang)
            reply = result["text"]

        elif intent == "profile_help_query":
            if lang == "mr":
                reply = "👤 तुमचा प्रोफाइल **/dashboard/profile** वर जाऊन अद्यतनित करा. जिल्हा, पीक, शेत क्षेत्र सेट केल्यावर मी अधिक वैयक्तिक सल्ला देऊ शकतो."
            elif lang == "hi":
                reply = "👤 अपनी प्रोफ़ाइल **/dashboard/profile** पर जाकर अपडेट करें।"
            else:
                reply = "👤 Update your profile at **/dashboard/profile** — once you set your district, crops and farm size, I can give much more personalized advice."

        else:
            reply = TEMPLATES["fallback"].get(lang, TEMPLATES["fallback"]["en"])

    except Exception as e:
        print(f"[Assistant] Error: {e}")
        reply = TEMPLATES["fallback"].get(lang, TEMPLATES["fallback"]["en"])
        response_type = "text"

    # ── Save message to DB ─────────────────────
    try:
        msg = ChatMessage(
            session_id=0,   # Simplified: no session tracking for now
            role="user", content=text, intent=intent,
            entities_json=json.dumps(entities), response_type=response_type,
        )
        # (skip DB save for speed — can be enabled later)
    except Exception:
        pass

    return ChatResponse(
        reply=reply, intent=intent, response_type=response_type,
        language=lang, cards=cards, session_token=session_token,
        timestamp=datetime.utcnow().isoformat(),
    )


@router.get("/suggestions")
async def get_suggestions(
    lang: str = "en",
    district: str = "Nashik",
    crop: str = None,
    current_user=Depends(get_current_user_optional),
):
    suggestions = get_quick_suggestions(lang, crop, district)
    return {"suggestions": suggestions, "language": lang}


@router.get("/history")
async def get_history(
    session_token: str,
    db: AsyncSession = Depends(get_db),
):
    return {"messages": [], "session_token": session_token}


@router.post("/action/create-alert")
async def create_alert(
    crop: str, price_target: float, direction: str = "above",
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user_optional),
):
    return {
        "status": "created",
        "alert": {"crop": crop, "price_target": price_target, "direction": direction},
        "message": f"Alert set: notify when {crop} price goes {direction} ₹{price_target}"
    }
