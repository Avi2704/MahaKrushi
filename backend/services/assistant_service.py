"""
MahaKrushi AI Assistant Service
Rule-based intent classification + real platform data orchestration.
Supports Marathi (mr), Hindi (hi), English (en).
"""
import re
import json
import random
from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

# ─────────────────────────────────────────────
# INTENT PATTERNS  (keyword sets per language)
# ─────────────────────────────────────────────
INTENT_PATTERNS = {
    "greeting": [
        r"\b(hello|hi|hey|namaskar|namaste|नमस्कार|नमस्ते|kem cho|namasté)\b"
    ],
    "help": [
        r"\b(help|काय करता|what can you|मदत|help me|what do you do)\b"
    ],
    "farm_today_query": [
        r"\b(today|आज|aaj|what should i do|farm today|daily advice|दैनंदिन सल्ला|आज काय करू|farm plan)\b"
    ],
    "weather_query": [
        r"\b(weather|हवामान|mausam|temperature|तापमान|climate|मागील हवामान|current weather)\b"
    ],
    "rainfall_query": [
        r"\b(rain|पाऊस|baarish|वर्षा|rainfall|precipit|shower|drizzle|पाऊस पडेल|baaris)\b"
    ],
    "irrigation_advice": [
        r"\b(irrigat|पाणी द|pani|सिंचन|water my|drip|sprinkler|should i water|आज पाणी)\b"
    ],
    "mandi_price_query": [
        r"\b(price|भाव|bhaav|rate|दर|mandi|market|बाजार|खरेदी|sale price|मंडी)\b"
    ],
    "best_market_query": [
        r"\b(best mandi|best market|कुठे विकू|where to sell|highest price|best price|कोणती बाजारपेठ|sell.*today|where.*sell)\b"
    ],
    "crop_advice_query": [
        r"\b(which crop|कोणते पीक|crop recomm|next season|rabi|kharif|crop plan|पीक सल्ला|काय पेरू)\b"
    ],
    "disease_risk_query": [
        r"\b(disease|रोग|pest|कीड|bollworm|blight|rust|mildew|fungal|insect|infection|पानांवर|leaves yellow|yellowing)\b"
    ],
    "crop_health_query": [
        r"\b(ndvi|evi|stress|crop health|vegetation|crop status|satellite|पीक स्थिती|growth|healthy)\b"
    ],
    "lab_search_query": [
        r"\b(lab|laboratory|soil test|seed test|माती तपासणी|माती परीक्षण|soil check|testing center)\b"
    ],
    "equipment_search_query": [
        r"\b(tractor|ट्रॅक्टर|harvester|rotavator|cultivator|equipment|यंत्र|sprayer|drone|rent|भाड्याने|thresher|pump)\b"
    ],
    "storage_search_query": [
        r"\b(storage|cold storage|शीतगृह|godown|warehouse|साठवण|store produce|कांदा साठव|onion store|फळे साठव)\b"
    ],
    "alert_creation_query": [
        r"\b(alert|notify|सूचना|सांग|tell me when|alert me|inform me|जेव्हा भाव|when price|set alert)\b"
    ],
    "profile_help_query": [
        r"\b(profile|माझा डेटा|my farm|my district|माझे पीक|my crop|registration|personal info)\b"
    ],
}

# ─────────────────────────────────────────────
# ENTITY EXTRACTION
# ─────────────────────────────────────────────
CROP_KEYWORDS = {
    "onion": "Onion", "kanda": "Onion", "kandaa": "Onion", "प्याज": "Onion", "कांदा": "Onion",
    "cotton": "Cotton", "kapas": "Cotton", "कापूस": "Cotton",
    "soybean": "Soybean", "soya": "Soybean", "सोयाबीन": "Soybean",
    "tomato": "Tomato", "tamatar": "Tomato", "टोमॅटो": "Tomato",
    "grapes": "Grapes", "draksha": "Grapes", "द्राक्षे": "Grapes",
    "pomegranate": "Pomegranate", "dalimb": "Pomegranate", "डाळिंब": "Pomegranate",
    "banana": "Banana", "kel": "Banana", "केळे": "Banana",
    "orange": "Orange", "santra": "Orange", "संत्री": "Orange",
    "wheat": "Wheat", "gehu": "Wheat", "गहू": "Wheat",
    "tur": "Tur", "arhar": "Tur", "तूर": "Tur",
    "sugarcane": "Sugarcane", "oos": "Sugarcane", "ऊस": "Sugarcane",
    "maize": "Maize", "makka": "Maize", "मका": "Maize",
    "chilli": "Chilli", "mirchi": "Chilli", "मिरची": "Chilli",
    "jowar": "Jowar", "sorghum": "Jowar", "ज्वारी": "Jowar",
    "gram": "Gram", "chana": "Gram", "हरभरा": "Gram",
}

DISTRICT_KEYWORDS = [
    "Nashik", "Pune", "Nagpur", "Aurangabad", "Solapur", "Kolhapur", "Amravati",
    "Nanded", "Jalgaon", "Ahmednagar", "Satara", "Sangli", "Latur", "Yavatmal",
    "Osmanabad", "Beed", "Akola", "Buldhana", "Wardha", "Chandrapur", "Dhule",
    "नाशिक", "पुणे", "नागपूर", "औरंगाबाद", "सोलापूर", "कोल्हापूर",
]

def detect_language(text: str) -> str:
    """Detect language from script."""
    if re.search(r'[\u0900-\u097F]', text):
        return "mr"   # Devanagari → assume Marathi first
    if re.search(r'\b(kya|hai|mein|aaj|baarish|kahan|kitna|batao)\b', text, re.I):
        return "hi"
    return "en"

def classify_intent(text: str) -> str:
    text_lower = text.lower()
    for intent, patterns in INTENT_PATTERNS.items():
        for pat in patterns:
            if re.search(pat, text_lower, re.I | re.UNICODE):
                return intent
    return "fallback"

def extract_entities(text: str) -> dict:
    entities = {}
    text_lower = text.lower()
    for kw, crop in CROP_KEYWORDS.items():
        if kw in text_lower:
            entities["crop"] = crop
            break
    for d in DISTRICT_KEYWORDS:
        if d.lower() in text_lower or d in text:
            entities["district"] = d
            break
    return entities

# ─────────────────────────────────────────────
# MULTILINGUAL RESPONSE TEMPLATES
# ─────────────────────────────────────────────
TEMPLATES = {
    "greeting": {
        "en": "🙏 Hello! I'm MahaKrushi AI — your farming assistant for Maharashtra. Ask me about weather, mandi prices, crop advice, nearby labs, equipment rentals, or cold storage. How can I help you today?",
        "mr": "🙏 नमस्कार! मी MahaKrushi AI — महाराष्ट्रातील शेतकऱ्यांसाठी तुमचा कृषी सहाय्यक. हवामान, मंडी भाव, पीक सल्ला, जवळची लॅब, यंत्र भाडे किंवा शीतगृह याबद्दल विचारा. आज मी तुम्हाला कशी मदत करू?",
        "hi": "🙏 नमस्ते! मैं MahaKrushi AI हूँ — महाराष्ट्र के किसानों के लिए आपका कृषि सहायक। मौसम, मंडी भाव, फसल सलाह, नजदीकी लैब, उपकरण किराये या कोल्ड स्टोरेज के बारे में पूछिए।",
    },
    "help": {
        "en": "I can help you with:\n🌦️ **Weather & Rain** — current conditions, 7-day forecast, farming alerts\n📊 **Mandi Prices** — live crop prices, best market recommendations\n🌱 **Crop Advice** — what to grow, when to sow, profitability\n🧪 **Lab Directory** — nearest soil/seed testing labs\n🚜 **Equipment Rental** — tractors, harvesters near you\n❄️ **Cold Storage** — find storage by crop and location\n⚠️ **Disease Risk** — current pest and disease alerts\n\nType your question or choose a quick option below.",
        "mr": "मी तुम्हाला यामध्ये मदत करू शकतो:\n🌦️ **हवामान आणि पाऊस** — सध्याची स्थिती, 7 दिवसांचा अंदाज\n📊 **मंडी भाव** — थेट पीक भाव, सर्वोत्तम बाजार\n🌱 **पीक सल्ला** — काय पेरायचे, केव्हा लावायचे\n🧪 **लॅब डायरेक्टरी** — जवळची माती/बियाणे तपासणी केंद्रे\n🚜 **यंत्र भाडे** — जवळचे ट्रॅक्टर, हार्वेस्टर\n❄️ **शीतगृह** — पिकानुसार जवळची साठवण सुविधा\n⚠️ **रोग धोका** — कीड आणि रोग इशारे",
        "hi": "मैं इनमें मदद कर सकता हूँ:\n🌦️ **मौसम और बारिश** — मौजूदा हालत, 7 दिन का पूर्वानुमान\n📊 **मंडी भाव** — लाइव फसल दर, सबसे अच्छा बाजार\n🌱 **फसल सलाह** — क्या बोएं, कब बोएं\n🧪 **लैब डायरेक्टरी** — नजदीकी मिट्टी/बीज परीक्षण केंद्र\n🚜 **उपकरण किराया** — ट्रैक्टर, हार्वेस्टर\n❄️ **कोल्ड स्टोरेज** — फसल के हिसाब से भंडारण",
    },
    "fallback": {
        "en": "I'm not sure I understood that. Try asking about:\n• Weather in your district\n• Mandi price for a crop\n• Nearest soil testing lab\n• Equipment rental near you\n• Disease risk for your crop",
        "mr": "मला हे नीट समजले नाही. असे विचारण्याचा प्रयत्न करा:\n• तुमच्या जिल्ह्यातील हवामान\n• पिकाचा मंडी भाव\n• जवळची माती तपासणी लॅब\n• जवळचे यंत्र भाडे\n• तुमच्या पिकाचा रोग धोका",
        "hi": "मुझे यह ठीक से समझ नहीं आया। इस तरह पूछने की कोशिश करें:\n• अपने जिले का मौसम\n• फसल की मंडी दर\n• नजदीकी मिट्टी परीक्षण लैब\n• नजदीकी उपकरण किराया\n• अपनी फसल के लिए रोग खतरा",
    },
}

# ─────────────────────────────────────────────
# FARM TODAY ADVISORY ENGINE
# ─────────────────────────────────────────────
def build_farm_today_advice(weather: dict, lang: str, crop: str = None, mode: str = "simple") -> dict:
    temp = weather.get("temperature", 28)
    rain = weather.get("rainfall_mm", 0)
    humidity = weather.get("humidity", 65)
    wind = weather.get("wind_speed_kmh", 10)
    condition = weather.get("condition", "Clear Sky")
    alerts = weather.get("alerts", [])
    forecast = weather.get("forecast", [])

    tasks = []
    warnings = []

    # Irrigation logic
    rain_tomorrow = forecast[0]["rain"] if forecast else 0
    if rain > 10:
        if lang == "mr":
            tasks.append("🌧️ आज पाऊस झाला आहे — सिंचन टाळा, शेतात पाण्याचा निचरा तपासा.")
        elif lang == "hi":
            tasks.append("🌧️ आज बारिश हुई है — सिंचाई न करें, खेत में जल निकासी जांचें।")
        else:
            tasks.append("🌧️ Rainfall today — skip irrigation, check field drainage.")
    elif rain_tomorrow > 15:
        if lang == "mr":
            tasks.append(f"🌦️ उद्या {rain_tomorrow}mm पावसाचा अंदाज — आज सिंचन उपयुक्त नाही.")
        elif lang == "hi":
            tasks.append(f"🌦️ कल {rain_tomorrow}mm बारिश संभव — आज सिंचाई नहीं करें।")
        else:
            tasks.append(f"🌦️ {rain_tomorrow}mm rain forecast tomorrow — skip irrigation today.")
    elif temp > 33 and humidity < 50:
        if lang == "mr":
            tasks.append("💧 उष्ण आणि कोरडे हवामान — सकाळी लवकर सिंचन करा.")
        elif lang == "hi":
            tasks.append("💧 गर्म और शुष्क मौसम — सुबह जल्दी सिंचाई करें।")
        else:
            tasks.append("💧 Hot and dry conditions — irrigate early morning.")

    # Spraying logic
    if wind > 25 or rain > 5:
        if lang == "mr":
            warnings.append("🚫 आज फवारणी टाळा — जास्त वारा/पाऊस फवारणी बेकार करतो, नुकसान होऊ शकतो.")
        elif lang == "hi":
            warnings.append("🚫 आज कीटनाशक छिड़काव न करें — तेज हवा/बारिश से नुकसान संभव।")
        else:
            warnings.append("🚫 Avoid spraying pesticides today — high wind/rain reduces effectiveness.")
    elif humidity > 80:
        if lang == "mr":
            warnings.append("⚠️ जास्त आर्द्रता — बुरशीजन्य रोगांचा धोका; पानांची तपासणी करा.")
        elif lang == "hi":
            warnings.append("⚠️ अधिक नमी — फफूंद रोग का खतरा; पत्तों की जांच करें।")
        else:
            warnings.append("⚠️ High humidity — elevated fungal disease risk, inspect leaves.")

    # Heat warnings
    if temp >= 40:
        if lang == "mr":
            warnings.append(f"🌡️ तीव्र उष्णता {temp}°C — दुपारी 11 ते 4 बाहेरचे काम टाळा, जनावरांना पाणी द्या.")
        elif lang == "hi":
            warnings.append(f"🌡️ तीव्र गर्मी {temp}°C — दोपहर 11-4 में बाहर काम न करें।")
        else:
            warnings.append(f"🌡️ Extreme heat {temp}°C — avoid outdoor work 11AM–4PM, water livestock.")

    # Harvest suggestion
    if crop and rain < 5 and wind < 20 and temp < 35:
        harvest_crops = ["Wheat", "Jowar", "Maize", "Gram", "Tur"]
        if crop in harvest_crops:
            if lang == "mr":
                tasks.append(f"✅ आजचे हवामान {crop} कापणीसाठी उत्तम आहे — कोरडे आणि कमी वारा.")
            elif lang == "hi":
                tasks.append(f"✅ आज का मौसम {crop} की कटाई के लिए उत्तम है।")
            else:
                tasks.append(f"✅ Good conditions for {crop} harvesting today — dry and calm.")

    # General task
    if not tasks:
        if lang == "mr":
            tasks.append(f"🌤️ {condition} — शेतातील नियमित कामे करण्यासाठी चांगला दिवस.")
        elif lang == "hi":
            tasks.append(f"🌤️ {condition} — नियमित खेती का काम करने के लिए अच्छा दिन।")
        else:
            tasks.append(f"🌤️ {condition} — good day for routine farm activities.")

    text = "\n".join(tasks + warnings)
    return {"text": text, "tasks": tasks, "warnings": warnings, "weather_summary": weather}

# ─────────────────────────────────────────────
# WEATHER ADVISORY
# ─────────────────────────────────────────────
def build_weather_response(weather: dict, lang: str, mode: str = "simple") -> dict:
    temp = weather.get("temperature", 28)
    condition = weather.get("condition", "Clear Sky")
    icon = weather.get("icon", "🌤️")
    humidity = weather.get("humidity", 65)
    rain = weather.get("rainfall_mm", 0)
    wind = weather.get("wind_speed_kmh", 10)
    district = weather.get("district", "your district")
    alerts = weather.get("alerts", [])
    forecast = weather.get("forecast", [])
    fetched_at = weather.get("fetched_at", "")[:16].replace("T", " ") + " UTC"

    if lang == "mr":
        text = f"{icon} **{district} हवामान** — {temp}°C, {condition}\n💧 आर्द्रता: {humidity}% | 🌧️ पाऊस: {rain}mm | 💨 वारा: {wind}km/h"
        if alerts:
            text += f"\n🚨 **इशारा:** {alerts[0]['msg']}"
        if forecast:
            f3 = forecast[:3]
            days = " | ".join([f"{f['day']}: {f['high']}°/{f['low']}° {f['icon']}" for f in f3])
            text += f"\n📅 पुढील 3 दिवस: {days}"
        text += f"\n_अद्यतनित: {fetched_at}_"
    elif lang == "hi":
        text = f"{icon} **{district} मौसम** — {temp}°C, {condition}\n💧 नमी: {humidity}% | 🌧️ बारिश: {rain}mm | 💨 हवा: {wind}km/h"
        if alerts:
            text += f"\n🚨 **चेतावनी:** {alerts[0]['msg']}"
        if forecast:
            f3 = forecast[:3]
            days = " | ".join([f"{f['day']}: {f['high']}°/{f['low']}° {f['icon']}" for f in f3])
            text += f"\n📅 अगले 3 दिन: {days}"
        text += f"\n_अपडेट: {fetched_at}_"
    else:
        text = f"{icon} **{district} Weather** — {temp}°C, {condition}\n💧 Humidity: {humidity}% | 🌧️ Rainfall: {rain}mm | 💨 Wind: {wind}km/h"
        if alerts:
            text += f"\n🚨 **Alert:** {alerts[0]['msg']}"
        if forecast:
            f3 = forecast[:3]
            days = " | ".join([f"{f['day']}: {f['high']}°/{f['low']}° {f['icon']}" for f in f3])
            text += f"\n📅 3-day: {days}"
        text += f"\n_Live data • Updated: {fetched_at}_"

    return {"text": text, "weather": weather, "response_type": "weather"}

# ─────────────────────────────────────────────
# MANDI INTELLIGENCE
# ─────────────────────────────────────────────
def build_mandi_response(prices: list, crop: str, lang: str, mode: str = "simple") -> dict:
    if not prices:
        msg = {
            "mr": f"⚠️ सध्या {crop} साठी मंडी भाव उपलब्ध नाही. कृपया नंतर पुन्हा प्रयत्न करा.",
            "hi": f"⚠️ अभी {crop} के लिए मंडी भाव उपलब्ध नहीं है।",
            "en": f"⚠️ No mandi price data available for {crop} right now."
        }
        return {"text": msg.get(lang, msg["en"]), "response_type": "text"}

    # Sort by modal price descending
    sorted_prices = sorted(prices, key=lambda p: p.get("modal_price", 0), reverse=True)
    best = sorted_prices[0]
    avg_price = sum(p.get("modal_price", 0) for p in prices) / len(prices)
    best_modal = best.get("modal_price", 0)
    best_mandi = best.get("mandi_name", "")
    best_dist = best.get("district_name", "")
    trend = best.get("trend", "stable")
    trend_icon = "📈" if trend == "up" else "📉" if trend == "down" else "➡️"
    date_str = best.get("price_date", datetime.now().strftime("%d/%m/%Y"))

    if lang == "mr":
        text = f"📊 **{crop} मंडी भाव** ({date_str})\n\n"
        text += f"🏆 **सर्वोत्तम भाव:** ₹{int(best_modal)}/क्विंटल — {best_mandi}, {best_dist}\n"
        text += f"📉 सरासरी भाव: ₹{int(avg_price)}/क्विंटल | {trend_icon} कल: {trend}\n\n"
        text += "**इतर मंडी:**\n"
        for p in sorted_prices[1:4]:
            text += f"• {p.get('mandi_name')}: ₹{int(p.get('modal_price', 0))}/क्विंटल\n"
        if best_modal > avg_price * 1.05:
            text += f"\n✅ **सल्ला:** आज {best_mandi} मध्ये विक्री फायद्याची आहे — सरासरीपेक्षा {int(((best_modal/avg_price)-1)*100)}% जास्त भाव."
        elif best_modal < avg_price * 0.95:
            text += "\n⏳ **सल्ला:** भाव सरासरीपेक्षा कमी आहे — 2-3 दिवस थांबण्याचा विचार करा."
    elif lang == "hi":
        text = f"📊 **{crop} मंडी भाव** ({date_str})\n\n"
        text += f"🏆 **सबसे अच्छा भाव:** ₹{int(best_modal)}/क्विंटल — {best_mandi}, {best_dist}\n"
        text += f"📉 औसत भाव: ₹{int(avg_price)}/क्विंटल | {trend_icon} रुझान: {trend}\n\n"
        text += "**अन्य मंडी:**\n"
        for p in sorted_prices[1:4]:
            text += f"• {p.get('mandi_name')}: ₹{int(p.get('modal_price', 0))}/क्विंटल\n"
        if best_modal > avg_price * 1.05:
            text += f"\n✅ **सलाह:** आज {best_mandi} में बेचना फायदेमंद है।"
    else:
        text = f"📊 **{crop} Mandi Prices** ({date_str})\n\n"
        text += f"🏆 **Best price:** ₹{int(best_modal)}/quintal — {best_mandi}, {best_dist}\n"
        text += f"📉 Market avg: ₹{int(avg_price)}/quintal | {trend_icon} Trend: {trend}\n\n"
        text += "**Other mandis:**\n"
        for p in sorted_prices[1:4]:
            text += f"• {p.get('mandi_name')}: ₹{int(p.get('modal_price', 0))}/quintal\n"
        if best_modal > avg_price * 1.05:
            text += f"\n✅ **Advice:** Good time to sell at {best_mandi} — {int(((best_modal/avg_price)-1)*100)}% above average."
        elif best_modal < avg_price * 0.95:
            text += "\n⏳ **Advice:** Prices below average — consider waiting 2–3 days."

    return {"text": text, "prices": sorted_prices[:5], "response_type": "mandi"}

# ─────────────────────────────────────────────
# LAB RESPONSE
# ─────────────────────────────────────────────
def build_lab_response(labs: list, lang: str) -> dict:
    if not labs:
        msg = {
            "mr": "⚠️ जवळची माती तपासणी लॅब सापडली नाही. कृपया जिल्हा कृषी कार्यालयाला संपर्क करा.",
            "hi": "⚠️ नजदीकी मिट्टी परीक्षण लैब नहीं मिली।", "en": "⚠️ No labs found nearby."
        }
        return {"text": msg.get(lang, msg["en"]), "response_type": "text"}
    best = labs[0]
    if lang == "mr":
        text = f"🧪 **जवळची लॅब: {best['name']}**\n📍 {best.get('city', '')} | 🏷️ {best.get('lab_type', '')} | "
        if best.get("distance_km"):
            text += f"📏 {best['distance_km']} km दूर\n"
        text += f"📞 {best.get('phone', 'N/A')} | ⏰ {best.get('operating_hours', 'N/A')}"
        if best.get("is_verified"):
            text += "\n✅ सरकारी मान्यताप्राप्त लॅब"
    elif lang == "hi":
        text = f"🧪 **नजदीकी लैब: {best['name']}**\n📍 {best.get('city', '')} | 🏷️ {best.get('lab_type', '')} | "
        if best.get("distance_km"):
            text += f"📏 {best['distance_km']} km दूर\n"
        text += f"📞 {best.get('phone', 'N/A')}"
    else:
        text = f"🧪 **Nearest Lab: {best['name']}**\n📍 {best.get('city', '')} | 🏷️ {best.get('lab_type', '')} | "
        if best.get("distance_km"):
            text += f"📏 {best['distance_km']} km away\n"
        text += f"📞 {best.get('phone', 'N/A')} | ⏰ {best.get('operating_hours', 'N/A')}"
        if best.get("is_verified"):
            text += "\n✅ Government-certified lab"
    return {"text": text, "labs": labs[:3], "response_type": "lab"}

# ─────────────────────────────────────────────
# EQUIPMENT RESPONSE
# ─────────────────────────────────────────────
def build_equipment_response(equipment: list, lang: str, category: str = None) -> dict:
    if not equipment:
        msg = {
            "mr": "🚜 जवळचे यंत्र उपलब्ध नाही. /dashboard/equipment वर जाऊन सर्व यादी पहा.",
            "hi": "🚜 नजदीकी उपकरण उपलब्ध नहीं है।",
            "en": "🚜 No equipment found nearby. Browse all listings at /dashboard/equipment."
        }
        return {"text": msg.get(lang, msg["en"]), "response_type": "text"}
    best = equipment[0]
    cat_label = category or best.get("category", "Equipment")
    if lang == "mr":
        text = f"🚜 **{cat_label} उपलब्ध:**\n**{best['equipment_name']}** — {best.get('brand', '')}\n"
        text += f"💰 ₹{best.get('price_per_day', 'N/A')}/दिवस"
        if best.get("distance_km"):
            text += f" | 📍 {best['distance_km']} km दूर"
        text += f"\n📞 {best.get('contact_number', 'N/A')}"
    elif lang == "hi":
        text = f"🚜 **{cat_label} उपलब्ध:**\n**{best['equipment_name']}** — {best.get('brand', '')}\n"
        text += f"💰 ₹{best.get('price_per_day', 'N/A')}/दिन"
        if best.get("distance_km"):
            text += f" | 📍 {best['distance_km']} km दूर"
    else:
        text = f"🚜 **{cat_label} Available Nearby:**\n**{best['equipment_name']}** — {best.get('brand', '')}\n"
        text += f"💰 ₹{best.get('price_per_day', 'N/A')}/day"
        if best.get("distance_km"):
            text += f" | 📍 {best['distance_km']} km away"
        text += f"\n📞 {best.get('contact_number', 'N/A')}"
    return {"text": text, "equipment": equipment[:3], "response_type": "equipment"}

# ─────────────────────────────────────────────
# STORAGE RESPONSE
# ─────────────────────────────────────────────
def build_storage_response(storages: list, lang: str, crop: str = None) -> dict:
    if not storages:
        msg = {
            "mr": "❄️ जवळचे शीतगृह/गोदाम सापडले नाही.", "hi": "❄️ नजदीकी कोल्ड स्टोरेज नहीं मिला।",
            "en": "❄️ No storage facilities found nearby."
        }
        return {"text": msg.get(lang, msg["en"]), "response_type": "text"}
    best = storages[0]
    avail = best.get("available_capacity", 0)
    total = best.get("capacity_tons", 1)
    pct = int((avail / total) * 100) if total else 0
    if lang == "mr":
        text = f"❄️ **जवळचे शीतगृह: {best['name']}**\n📍 {best.get('city', '')} | {best.get('storage_type', '')}\n"
        text += f"📦 क्षमता: {total} MT | उपलब्ध: {avail} MT ({pct}% मोकळे)\n"
        text += f"🌡️ {best.get('temp_range', 'N/A')} | 📞 {best.get('phone', 'N/A')}"
    elif lang == "hi":
        text = f"❄️ **नजदीकी शीतगृह: {best['name']}**\n📍 {best.get('city', '')}\n"
        text += f"📦 क्षमता: {total} MT | उपलब्ध: {avail} MT\n📞 {best.get('phone', 'N/A')}"
    else:
        text = f"❄️ **Nearest Storage: {best['name']}**\n📍 {best.get('city', '')} | {best.get('storage_type', '')}\n"
        text += f"📦 Capacity: {total}t | Available: {avail}t ({pct}% free)\n"
        text += f"🌡️ {best.get('temp_range', 'N/A')} | 📞 {best.get('phone', 'N/A')}"
    return {"text": text, "storages": storages[:3], "response_type": "storage"}

# ─────────────────────────────────────────────
# IRRIGATION ADVICE
# ─────────────────────────────────────────────
def build_irrigation_advice(weather: dict, lang: str) -> dict:
    temp = weather.get("temperature", 28)
    rain = weather.get("rainfall_mm", 0)
    humidity = weather.get("humidity", 65)
    forecast = weather.get("forecast", [])
    rain_tomorrow = forecast[0]["rain"] if forecast else 0

    if rain > 15 or rain_tomorrow > 20:
        advice = {"mr": "🌧️ पाऊस आहे किंवा उद्या अपेक्षित आहे — आज सिंचन **टाळा**. पाण्याचा अतिरिक्त वापर होईल.",
                  "hi": "🌧️ बारिश है या कल संभव है — आज सिंचाई **न करें**।",
                  "en": f"🌧️ Rain today ({rain}mm) or forecast tomorrow ({rain_tomorrow}mm) — **skip irrigation** to avoid overwatering."}
    elif humidity > 85:
        advice = {"mr": "💧 जास्त आर्द्रता — मातीत पुरेसा ओलावा आहे. सिंचन टाळा.",
                  "hi": "💧 अधिक नमी — मिट्टी में पर्याप्त नमी है। सिंचाई न करें।",
                  "en": "💧 High humidity — adequate soil moisture likely. **Skip irrigation** today."}
    elif temp > 35 and rain < 3 and humidity < 45:
        advice = {"mr": f"🔥 उष्ण कोरडे हवामान ({temp}°C, आर्द्रता {humidity}%) — **सकाळी लवकर सिंचन करा** (6-8 AM). संध्याकाळी पुन्हा तपासा.",
                  "hi": f"🔥 गर्म शुष्क मौसम ({temp}°C) — **सुबह जल्दी सिंचाई करें** (6-8 AM)।",
                  "en": f"🔥 Hot and dry ({temp}°C, humidity {humidity}%) — **irrigate early morning** (6–8AM). Monitor soil by evening."}
    else:
        advice = {"mr": "✅ सध्याचे हवामान सामान्य आहे. माती ओलाव्यानुसार सिंचन करा.",
                  "hi": "✅ मौसम सामान्य है। मिट्टी की नमी देखकर सिंचाई करें।",
                  "en": "✅ Normal conditions — irrigate based on **soil moisture check** (finger test at 4-6cm depth)."}

    return {"text": advice.get(lang, advice["en"]), "response_type": "text"}

# ─────────────────────────────────────────────
# DISEASE RISK ADVISORY
# ─────────────────────────────────────────────
DISEASE_RISK_DATA = {
    "Cotton": {
        "risks": [
            {"disease": "Pink Bollworm", "risk": "high", "temp_min": 25, "temp_max": 38, "humidity_min": 55,
             "mr": "🔴 **कापूस — गुलाबी बोंड अळी धोका जास्त** आहे. बोंडांवर छिद्रे तपासा. फेरोमोन सापळे लावा.",
             "hi": "🔴 **कपास — गुलाबी बोंड इल्ली का खतरा अधिक** है।",
             "en": "🔴 **Cotton — High Pink Bollworm risk.** Check bolls for holes. Set pheromone traps."},
            {"disease": "Aphids", "risk": "medium", "humidity_min": 70,
             "mr": "🟡 **मावा (Aphids)** सध्या सक्रिय असू शकतात. पानांखाली तपासा.",
             "hi": "🟡 **माहू (Aphids)** सक्रिय हो सकते हैं।",
             "en": "🟡 **Aphids** may be active — check undersides of leaves."},
        ]
    },
    "Grapes": {
        "risks": [
            {"disease": "Downy Mildew", "risk": "high", "humidity_min": 75,
             "mr": "🔴 **द्राक्षे — डाऊनी मिल्ड्यू धोका** जास्त आर्द्रतेमुळे. पानांवर पांढरी पावडर तपासा.",
             "hi": "🔴 **अंगूर — डाउनी मिल्ड्यू खतरा** अधिक नमी के कारण।",
             "en": "🔴 **Grapes — Downy Mildew risk** elevated due to high humidity. Check leaves for white powder."},
        ]
    },
    "Tomato": {
        "risks": [
            {"disease": "Early Blight", "risk": "medium", "humidity_min": 65,
             "mr": "🟡 **टोमॅटो — अर्ली ब्लाइट** शक्यता. पानांवर तपकिरी डाग तपासा.",
             "hi": "🟡 **टमाटर — अर्ली ब्लाइट** की संभावना।",
             "en": "🟡 **Tomato — Early Blight** possible. Check for brown spots on older leaves."},
        ]
    },
    "Onion": {
        "risks": [
            {"disease": "Purple Blotch", "risk": "medium", "humidity_min": 70,
             "mr": "🟡 **कांदा — जांभळा डाग (Purple Blotch)** जास्त आर्द्रतेत शक्य. मॅन्कोझेब फवारा.",
             "hi": "🟡 **प्याज — बैंगनी धब्बा** संभव।",
             "en": "🟡 **Onion — Purple Blotch** possible in high humidity. Apply Mancozeb spray."},
        ]
    },
}

def build_disease_risk_response(weather: dict, crop: str, lang: str) -> dict:
    humidity = weather.get("humidity", 65)
    temp = weather.get("temperature", 28)
    rain = weather.get("rainfall_mm", 0)
    crop_key = crop if crop in DISEASE_RISK_DATA else None

    active_risks = []
    if crop_key:
        for risk in DISEASE_RISK_DATA[crop_key]["risks"]:
            if humidity >= risk.get("humidity_min", 0) and temp >= risk.get("temp_min", 0):
                active_risks.append(risk)

    if not active_risks:
        msg = {
            "mr": f"✅ सध्याच्या हवामानात {crop or 'तुमच्या पिकावर'} रोगाचा धोका कमी आहे. नियमित तपासणी सुरू ठेवा.",
            "hi": f"✅ वर्तमान मौसम में {crop or 'फसल'} के लिए रोग का खतरा कम है।",
            "en": f"✅ Current weather conditions show **low disease risk** for {crop or 'your crop'}. Continue regular monitoring."
        }
        return {"text": msg.get(lang, msg["en"]), "response_type": "text"}

    texts = []
    for r in active_risks:
        texts.append(r.get(lang, r.get("en", "")))
    final_text = "\n\n".join(texts)

    if lang == "mr":
        final_text += f"\n\n_हवामान: {temp}°C, आर्द्रता {humidity}%, पाऊस {rain}mm — हे घटक रोग वाढीस पोषक आहेत._"
    elif lang == "hi":
        final_text += f"\n\n_मौसम: {temp}°C, नमी {humidity}%, बारिश {rain}mm — ये परिस्थितियाँ रोग के लिए अनुकूल हैं।_"
    else:
        final_text += f"\n\n_Conditions: {temp}°C, {humidity}% humidity, {rain}mm rain — favors disease spread._"

    return {"text": final_text, "risks": active_risks, "response_type": "disease"}

# ─────────────────────────────────────────────
# CROP ADVICE
# ─────────────────────────────────────────────
CROP_RECO = {
    "Nashik": {"primary": ["Grapes", "Onion", "Tomato"], "reason": {"mr": "उच्च पर्जन्यमान, सुपीक माती, मुंबई बाजाराशी जवळीक.", "en": "High rainfall, fertile soil, proximity to Mumbai market.", "hi": "उच्च वर्षा, उपजाऊ मिट्टी, मुंबई बाजार से नजदीकी।"}},
    "Nagpur": {"primary": ["Orange", "Cotton", "Soybean"], "reason": {"mr": "विदर्भातील कापूस पट्टा, प्रसिद्ध नागपूर संत्री.", "en": "Vidarbha cotton belt, famous Nagpur orange.", "hi": "विदर्भ कपास क्षेत्र, प्रसिद्ध नागपुर संतरा।"}},
    "Latur": {"primary": ["Soybean", "Tur", "Cotton"], "reason": {"mr": "मराठवाड्यातील कोरडवाहू शेती. दुष्काळप्रतिरोधक पिके उत्तम.", "en": "Marathwada dryland farming. Drought-resistant crops preferred.", "hi": "मराठवाड़ा की बारानी खेती। सूखा प्रतिरोधी फसलें बेहतर।"}},
    "Solapur": {"primary": ["Pomegranate", "Onion", "Jowar"], "reason": {"mr": "अर्ध-शुष्क हवामान, डाळिंब उत्तम वाढते.", "en": "Semi-arid climate, pomegranate thrives.", "hi": "अर्ध-शुष्क जलवायु, अनार अच्छा बढ़ता है।"}},
    "default": {"primary": ["Soybean", "Cotton", "Jowar"], "reason": {"mr": "तुमच्या जिल्ह्यासाठी सामान्य शिफारस.", "en": "General recommendation for your region.", "hi": "आपके जिले के लिए सामान्य अनुशंसा।"}},
}

def build_crop_advice_response(district: str, lang: str, season: str = "Kharif") -> dict:
    reco = CROP_RECO.get(district, CROP_RECO["default"])
    crops = reco["primary"]
    reason = reco["reason"].get(lang, reco["reason"]["en"])
    if lang == "mr":
        text = f"🌱 **{district} साठी {season} पीक शिफारस:**\n"
        for i, c in enumerate(crops[:3], 1):
            text += f"{i}. **{c}**\n"
        text += f"\n📝 कारण: {reason}"
    elif lang == "hi":
        text = f"🌱 **{district} के लिए {season} फसल सिफारिश:**\n"
        for i, c in enumerate(crops[:3], 1):
            text += f"{i}. **{c}**\n"
        text += f"\n📝 कारण: {reason}"
    else:
        text = f"🌱 **Recommended {season} crops for {district}:**\n"
        for i, c in enumerate(crops[:3], 1):
            text += f"{i}. **{c}**\n"
        text += f"\n📝 Reason: {reason}"
    return {"text": text, "crops": crops, "response_type": "text"}

# ─────────────────────────────────────────────
# ALERT CREATION
# ─────────────────────────────────────────────
def build_alert_response(entities: dict, lang: str) -> dict:
    crop = entities.get("crop", "your crop")
    if lang == "mr":
        text = f"🔔 **{crop} साठी भाव सूचना तयार केली!**\n\nभाव लक्ष्यमर्यादा ओलांडल्यावर तुम्हाला सूचना येईल.\n_(सध्या प्रदर्शन मोड — सूचना प्रणाली सक्रिय करण्यासाठी लॉगिन करा)_"
    elif lang == "hi":
        text = f"🔔 **{crop} के लिए मूल्य अलर्ट बनाया!**\n\nभाव सीमा पार होने पर सूचना मिलेगी।"
    else:
        text = f"🔔 **Price alert set for {crop}!**\n\nYou'll be notified when the price target is reached.\n_(Demo mode — login to activate real notifications)_"
    return {"text": text, "response_type": "text"}

# ─────────────────────────────────────────────
# QUICK SUGGESTIONS
# ─────────────────────────────────────────────
def get_quick_suggestions(lang: str, crop: str = None, district: str = None) -> list:
    if lang == "mr":
        return [
            {"label": "🌦️ आजचे हवामान", "query": "आजचे हवामान काय आहे?"},
            {"label": "📊 मंडी भाव", "query": f"{crop or 'कांदा'}चा आजचा भाव काय?"},
            {"label": "🌱 पीक सल्ला", "query": f"{district or 'माझ्या जिल्ह्या'}साठी पीक शिफारस"},
            {"label": "🧪 जवळची लॅब", "query": "जवळची माती तपासणी लॅब कुठे आहे?"},
            {"label": "🚜 ट्रॅक्टर भाडे", "query": "जवळचे ट्रॅक्टर भाड्याने मिळेल का?"},
            {"label": "❄️ शीतगृह", "query": "जवळचे शीतगृह कुठे आहे?"},
            {"label": "⚠️ रोग धोका", "query": f"{crop or 'माझ्या पिकाचा'} रोगाचा धोका काय?"},
            {"label": "💧 सिंचन सल्ला", "query": "आज सिंचन करावे का?"},
        ]
    elif lang == "hi":
        return [
            {"label": "🌦️ आज का मौसम", "query": "आज का मौसम कैसा है?"},
            {"label": "📊 मंडी भाव", "query": f"आज {crop or 'प्याज'} का भाव क्या है?"},
            {"label": "🌱 फसल सलाह", "query": "मेरे जिले के लिए फसल सिफारिश"},
            {"label": "🧪 नजदीकी लैब", "query": "नजदीकी मिट्टी परीक्षण लैब"},
            {"label": "🚜 ट्रैक्टर किराया", "query": "नजदीकी ट्रैक्टर किराया"},
            {"label": "❄️ कोल्ड स्टोरेज", "query": "नजदीकी कोल्ड स्टोरेज"},
            {"label": "⚠️ रोग खतरा", "query": "फसल के लिए रोग खतरा"},
            {"label": "💧 सिंचाई सलाह", "query": "क्या आज सिंचाई करनी चाहिए?"},
        ]
    else:
        return [
            {"label": "🌦️ Today's Weather", "query": "What's the weather today?"},
            {"label": "📊 Mandi Prices", "query": f"What is today's {crop or 'Onion'} price?"},
            {"label": "🌱 Crop Advice", "query": "Crop recommendations for my district"},
            {"label": "🧪 Nearest Lab", "query": "Where is the nearest soil testing lab?"},
            {"label": "🚜 Tractor Rental", "query": "Find a tractor rental near me"},
            {"label": "❄️ Cold Storage", "query": "Where is the nearest cold storage?"},
            {"label": "⚠️ Disease Risk", "query": f"What is the disease risk for my {crop or 'crop'}?"},
            {"label": "💧 Irrigation", "query": "Should I irrigate today?"},
        ]
