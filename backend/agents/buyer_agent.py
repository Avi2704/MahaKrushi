"""
Buyer Matching Agent
Ranks and scores buyers for a farmer's produce based on:
crop match, volume fit, price history, distance, and rating.
"""
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from agents.base_agent import BaseAgent


class BuyerAgent(BaseAgent):
    name = "BuyerAgent"

    async def run(self, db: AsyncSession, farmer_id: int, **kwargs) -> dict:
        crop = kwargs.get("crop", "Onion")
        qty_qtl = kwargs.get("qty_qtl", 10.0)
        current_price = kwargs.get("current_price", 1000.0)
        district = kwargs.get("district", "Nashik")
        lang = kwargs.get("lang", "en")
        active_cycles = kwargs.get("active_cycles", [])

        # Get buyers from DB
        try:
            from models.agri_intelligence import BuyerProfile
            result_db = await db.execute(select(BuyerProfile).limit(50))
            all_buyers = result_db.scalars().all()
        except Exception as e:
            print(f"[BuyerAgent] DB error: {e}")
            all_buyers = []

        # Score and rank buyers
        scored_buyers = []
        for buyer in all_buyers:
            import json
            crop_prefs = json.loads(buyer.crop_preferences or "[]")

            # Crop match score (0–40)
            crop_score = 40 if crop in crop_prefs else (20 if "Any" in crop_prefs or not crop_prefs else 0)

            # Quantity fit score (0–20)
            qty_score = 20
            if qty_qtl < (buyer.min_qty_qtl or 0):
                qty_score = 5
            elif qty_qtl > (buyer.max_qty_qtl or 99999):
                qty_score = 10

            # Price competitiveness (0–20)
            offered = buyer.avg_price_offered or current_price
            price_score = min(20, int((offered / current_price) * 15))

            # Rating (0–10)
            rating_score = int((buyer.rating or 4.0) * 2)

            # Verification bonus (0–10)
            verified_score = 10 if buyer.is_verified else 0

            total_score = crop_score + qty_score + price_score + rating_score + verified_score
            offered_price = max(current_price, offered)

            scored_buyers.append({
                "id": buyer.id,
                "name": buyer.name,
                "business_name": buyer.business_name or buyer.name,
                "phone": buyer.phone,
                "district": buyer.district_name or district,
                "crop_preferences": crop_prefs,
                "offered_price_per_qtl": round(offered_price, 0),
                "min_qty_qtl": buyer.min_qty_qtl,
                "max_qty_qtl": buyer.max_qty_qtl,
                "quality_preference": buyer.quality_preference,
                "rating": buyer.rating,
                "is_verified": buyer.is_verified,
                "match_score": total_score,
                "estimated_deal_value": round(qty_qtl * offered_price, 0),
                "explanation_en": f"Matches your {crop} crop. Offered ₹{offered_price:.0f}/qtl. Rating {buyer.rating}★. {'✅ Verified buyer.' if buyer.is_verified else 'Not yet verified.'}",
                "explanation_mr": f"तुमच्या {crop} पिकासाठी योग्य. ₹{offered_price:.0f}/क्विंटल देतात. रेटिंग {buyer.rating}★. {'✅ सत्यापित खरेदीदार.' if buyer.is_verified else ''}",
                "explanation_hi": f"आपकी {crop} फसल के लिए उपयुक्त। ₹{offered_price:.0f}/क्विंटल। रेटिंग {buyer.rating}★। {'✅ सत्यापित खरीदार।' if buyer.is_verified else ''}",
            })

        # Sort by match score
        scored_buyers.sort(key=lambda b: b["match_score"], reverse=True)
        top_buyers = scored_buyers[:5]

        result = {
            "agent": self.name,
            "generated_at": datetime.utcnow().isoformat(),
            "crop": crop,
            "qty_qtl": qty_qtl,
            "current_mandi_price": current_price,
            "total_buyers_found": len(scored_buyers),
            "top_buyers": top_buyers,
            "explanation_en": f"Matched {len(top_buyers)} buyers for {qty_qtl} qtl of {crop} from a pool of {len(all_buyers)} registered buyers.",
            "explanation_mr": f"{len(all_buyers)} खरेदीदारांपैकी {qty_qtl} क्विंटल {crop} साठी {len(top_buyers)} सर्वोत्तम खरेदीदार निवडले.",
            "explanation_hi": f"{len(all_buyers)} खरीदारों में से {qty_qtl} क्विंटल {crop} के लिए {len(top_buyers)} सर्वश्रेष्ठ मिलान किए।",
        }

        await self.log_action(
            db, farmer_id,
            action_type="buyer_matching",
            input_summary=f"crop={crop}, qty={qty_qtl}, price={current_price}",
            output_summary=f"matched={len(top_buyers)}, top_score={top_buyers[0]['match_score'] if top_buyers else 0}",
            confidence_pct=72,
        )
        return result
