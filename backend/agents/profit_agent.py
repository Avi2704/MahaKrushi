"""
Profit Optimization Agent
Computes 5 sell scenarios for a farmer's produce and recommends the best one.
Scenarios: sell_now / store_15d / store_30d / other_mandi / direct_buyer
"""
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from agents.base_agent import BaseAgent
import json

# Transport cost per km per quintal (INR)
TRANSPORT_COST_PER_KM_PER_QTL = 2.5

# Cold storage cost per quintal per day (INR)
COLD_STORAGE_COST_PER_QTL_PER_DAY = 4.5

# Commission rate at mandi (%)
MANDI_COMMISSION_PCT = 4.0

# Spoilage risk per day in storage (by crop)
SPOILAGE_RISK_PER_DAY = {
    "Tomato": 3.0,    # very perishable
    "Onion": 0.5,     # moderate
    "Grapes": 2.0,
    "Banana": 2.5,
    "Potato": 0.4,
    "Cotton": 0.1,    # less perishable
    "Soybean": 0.2,
    "Wheat": 0.15,
    "Jowar": 0.15,
    "Pomegranate": 1.5,
    "default": 0.8,
}

# Expected price uplift from waiting (% per 15 days) — based on seasonal trend
PRICE_UPLIFT_15D = {
    "Onion": 8.0,
    "Tomato": -5.0,    # tomatoes lose value fast
    "Grapes": 3.0,
    "Cotton": 5.0,
    "Soybean": 4.0,
    "Pomegranate": 2.0,
    "default": 3.0,
}

# Direct buyer premium over mandi (%)
DIRECT_BUYER_PREMIUM = 7.0

# Other mandi premium (price at best alternative mandi, %)
OTHER_MANDI_PREMIUM = 5.0


class ProfitAgent(BaseAgent):
    name = "ProfitAgent"

    async def run(self, db: AsyncSession, farmer_id: int, **kwargs) -> dict:
        active_cycles = kwargs.get("active_cycles", [])
        mandi_prices = kwargs.get("mandi_prices", [])
        district = kwargs.get("district", "Nashik")
        lang = kwargs.get("lang", "en")

        all_scenarios = []

        for cycle in active_cycles:
            crop = cycle.get("crop", "Unknown")
            qty_qtl = cycle.get("expected_qty_qtl") or 10.0
            plot_acres = cycle.get("plot_acres", 1.0)
            cycle_id = cycle.get("id", 0)

            # Get current mandi price for this crop
            current_price = self._get_crop_price(mandi_prices, crop)

            scenarios = self._build_scenarios(crop, qty_qtl, current_price, cycle_id)
            all_scenarios.extend(scenarios)

            # Save to DB
            try:
                from models.agri_intelligence import ProfitScenario
                # Remove old scenarios for this cycle
                from sqlalchemy import delete
                await db.execute(
                    delete(ProfitScenario).where(ProfitScenario.crop_cycle_id == cycle_id)
                )
                for s in scenarios:
                    ps = ProfitScenario(
                        crop_cycle_id=cycle_id,
                        scenario_type=s["scenario_type"],
                        scenario_label=s["scenario_label"],
                        estimated_price_per_qtl=s["estimated_price_per_qtl"],
                        estimated_qty_qtl=s["estimated_qty_qtl"],
                        estimated_revenue=s["estimated_revenue"],
                        estimated_cost=s["estimated_cost"],
                        net_profit=s["net_profit"],
                        risk_pct=s["risk_pct"],
                        is_recommended=s["is_recommended"],
                        explanation_en=s["explanation_en"],
                        explanation_mr=s["explanation_mr"],
                        explanation_hi=s["explanation_hi"],
                        signals_used=json.dumps(s["signals"]),
                    )
                    db.add(ps)
                await db.commit()
            except Exception as e:
                print(f"[ProfitAgent] DB save error: {e}")

        # Group by crop_cycle_id
        grouped = {}
        for s in all_scenarios:
            cid = s["crop_cycle_id"]
            grouped.setdefault(cid, []).append(s)

        result = {
            "agent": self.name,
            "generated_at": datetime.utcnow().isoformat(),
            "district": district,
            "total_cycles": len(active_cycles),
            "scenarios_by_cycle": grouped,
            "all_scenarios": all_scenarios,
            "explanation_en": f"Generated {len(all_scenarios)} profit scenarios across {len(active_cycles)} active crop cycle(s).",
            "explanation_mr": f"{len(active_cycles)} पीक चक्रांसाठी {len(all_scenarios)} नफा पर्यायांची गणना केली.",
            "explanation_hi": f"{len(active_cycles)} फसल चक्र के लिए {len(all_scenarios)} लाभ परिदृश्य तैयार किए।",
        }

        await self.log_action(
            db, farmer_id,
            action_type="profit_scenario_generation",
            input_summary=f"cycles={len(active_cycles)}, mandi_prices={len(mandi_prices)}",
            output_summary=f"scenarios={len(all_scenarios)}",
            confidence_pct=78,
        )
        return result

    def _get_crop_price(self, mandi_prices: list, crop: str) -> float:
        """Find modal price for a crop from mandi prices list."""
        crop_lower = crop.lower()
        for mp in mandi_prices:
            if mp.get("crop", "").lower() == crop_lower:
                return float(mp.get("modal_price", 1000))
        return 1000.0  # fallback

    def _build_scenarios(self, crop: str, qty_qtl: float, base_price: float, cycle_id: int) -> list:
        """Build 5 profit scenarios and mark best one."""
        spoilage_rate = SPOILAGE_RISK_PER_DAY.get(crop, SPOILAGE_RISK_PER_DAY["default"])
        uplift_15 = PRICE_UPLIFT_15D.get(crop, PRICE_UPLIFT_15D["default"])

        dist_km = 35  # avg distance to mandi (representative)

        # Transport cost
        transport_cost_base = qty_qtl * dist_km * TRANSPORT_COST_PER_KM_PER_QTL * 0.1

        # Commission cost
        commission_sell_now = qty_qtl * base_price * (MANDI_COMMISSION_PCT / 100)

        scenarios = []

        # 1. Sell Now at local mandi
        rev1 = qty_qtl * base_price
        cost1 = transport_cost_base + commission_sell_now
        net1 = rev1 - cost1
        scenarios.append({
            "crop_cycle_id": cycle_id,
            "scenario_type": "sell_now",
            "scenario_label": "Sell Now — Local Mandi",
            "estimated_price_per_qtl": base_price,
            "estimated_qty_qtl": qty_qtl,
            "estimated_revenue": round(rev1, 0),
            "estimated_cost": round(cost1, 0),
            "net_profit": round(net1, 0),
            "risk_pct": 10,
            "is_recommended": False,
            "explanation_en": f"Sell {qty_qtl} qtl at current price ₹{base_price}/qtl. Transport ₹{cost1:.0f}. Immediate cash, no storage risk.",
            "explanation_mr": f"{qty_qtl} क्विंटल सध्याच्या ₹{base_price}/क्विंटल भावाने विका. वाहतूक खर्च ₹{cost1:.0f}. तात्काळ पैसे.",
            "explanation_hi": f"{qty_qtl} क्विंटल मौजूदा ₹{base_price}/क्विंटल पर बेचें। परिवहन ₹{cost1:.0f}। तुरंत नकद।",
            "signals": {"base_price": base_price, "transport_km": dist_km, "commission_pct": MANDI_COMMISSION_PCT},
        })

        # 2. Store 15 days
        price2 = base_price * (1 + uplift_15 / 100)
        spoilage2 = min(qty_qtl * (spoilage_rate * 15 / 100), qty_qtl * 0.30)
        qty2 = qty_qtl - spoilage2
        storage_cost2 = qty_qtl * COLD_STORAGE_COST_PER_QTL_PER_DAY * 15
        rev2 = qty2 * price2
        cost2 = transport_cost_base + storage_cost2 + qty2 * price2 * (MANDI_COMMISSION_PCT / 100)
        net2 = rev2 - cost2
        risk2 = min(50, int(spoilage_rate * 15))
        scenarios.append({
            "crop_cycle_id": cycle_id,
            "scenario_type": "store_15d",
            "scenario_label": "Store 15 Days → Sell",
            "estimated_price_per_qtl": round(price2, 0),
            "estimated_qty_qtl": round(qty2, 1),
            "estimated_revenue": round(rev2, 0),
            "estimated_cost": round(cost2, 0),
            "net_profit": round(net2, 0),
            "risk_pct": risk2,
            "is_recommended": False,
            "explanation_en": f"Store for 15 days → price expected ₹{price2:.0f}/qtl (+{uplift_15}%). Storage cost ₹{storage_cost2:.0f}. Spoilage loss: {spoilage2:.1f} qtl ({risk2}% risk).",
            "explanation_mr": f"१५ दिवस साठवणीनंतर — भाव ₹{price2:.0f}/क्विंटल (+{uplift_15}%). साठवण खर्च ₹{storage_cost2:.0f}. नुकसान: {spoilage2:.1f} क्विंटल.",
            "explanation_hi": f"15 दिन भंडारण → कीमत ₹{price2:.0f}/क्विंटल (+{uplift_15}%)। भंडारण लागत ₹{storage_cost2:.0f}। नुकसान: {spoilage2:.1f} क्विंटल।",
            "signals": {"expected_price": price2, "uplift_pct": uplift_15, "spoilage_qtl": spoilage2, "storage_days": 15},
        })

        # 3. Store 30 days
        price3 = base_price * (1 + (uplift_15 * 2 * 0.7) / 100)  # diminishing returns
        spoilage3 = min(qty_qtl * (spoilage_rate * 30 / 100), qty_qtl * 0.50)
        qty3 = qty_qtl - spoilage3
        storage_cost3 = qty_qtl * COLD_STORAGE_COST_PER_QTL_PER_DAY * 30
        rev3 = qty3 * price3
        cost3 = transport_cost_base + storage_cost3 + qty3 * price3 * (MANDI_COMMISSION_PCT / 100)
        net3 = rev3 - cost3
        risk3 = min(70, int(spoilage_rate * 30))
        scenarios.append({
            "crop_cycle_id": cycle_id,
            "scenario_type": "store_30d",
            "scenario_label": "Store 30 Days → Sell",
            "estimated_price_per_qtl": round(price3, 0),
            "estimated_qty_qtl": round(qty3, 1),
            "estimated_revenue": round(rev3, 0),
            "estimated_cost": round(cost3, 0),
            "net_profit": round(net3, 0),
            "risk_pct": risk3,
            "is_recommended": False,
            "explanation_en": f"Store 30 days → price ₹{price3:.0f}/qtl. Higher storage cost ₹{storage_cost3:.0f} + higher spoilage ({spoilage3:.1f} qtl).",
            "explanation_mr": f"३० दिवस साठवणीनंतर — भाव ₹{price3:.0f}/क्विंटल. जास्त नुकसान ({spoilage3:.1f} क्विंटल).",
            "explanation_hi": f"30 दिन भंडारण → ₹{price3:.0f}/क्विंटल। अधिक नुकसान ({spoilage3:.1f} क्विंटल)।",
            "signals": {"expected_price": price3, "spoilage_qtl": spoilage3, "storage_days": 30},
        })

        # 4. Other Mandi (farther but better price)
        price4 = base_price * (1 + OTHER_MANDI_PREMIUM / 100)
        dist4_km = dist_km + 50
        transport_cost4 = qty_qtl * dist4_km * TRANSPORT_COST_PER_KM_PER_QTL * 0.1
        commission4 = qty_qtl * price4 * (MANDI_COMMISSION_PCT / 100)
        rev4 = qty_qtl * price4
        cost4 = transport_cost4 + commission4
        net4 = rev4 - cost4
        scenarios.append({
            "crop_cycle_id": cycle_id,
            "scenario_type": "other_mandi",
            "scenario_label": "Sell at Best Alternate Mandi",
            "estimated_price_per_qtl": round(price4, 0),
            "estimated_qty_qtl": qty_qtl,
            "estimated_revenue": round(rev4, 0),
            "estimated_cost": round(cost4, 0),
            "net_profit": round(net4, 0),
            "risk_pct": 18,
            "is_recommended": False,
            "explanation_en": f"Alternate mandi offers ₹{price4:.0f}/qtl (+{OTHER_MANDI_PREMIUM}%), but transport ₹{transport_cost4:.0f} (extra {50}km). Worth it if timing is right.",
            "explanation_mr": f"दुसऱ्या मंडीत ₹{price4:.0f}/क्विंटल (+{OTHER_MANDI_PREMIUM}%), पण जास्त वाहतूक खर्च ₹{transport_cost4:.0f}.",
            "explanation_hi": f"वैकल्पिक मंडी पर ₹{price4:.0f}/क्विंटल (+{OTHER_MANDI_PREMIUM}%), लेकिन परिवहन ₹{transport_cost4:.0f} (अतिरिक्त 50km)।",
            "signals": {"price_premium_pct": OTHER_MANDI_PREMIUM, "extra_km": 50},
        })

        # 5. Direct Buyer (best price, no commission)
        price5 = base_price * (1 + DIRECT_BUYER_PREMIUM / 100)
        transport_cost5 = transport_cost_base * 0.8  # direct pickup often cheaper
        rev5 = qty_qtl * price5
        cost5 = transport_cost5  # no commission
        net5 = rev5 - cost5
        scenarios.append({
            "crop_cycle_id": cycle_id,
            "scenario_type": "direct_buyer",
            "scenario_label": "Sell Direct to AI-Matched Buyer",
            "estimated_price_per_qtl": round(price5, 0),
            "estimated_qty_qtl": qty_qtl,
            "estimated_revenue": round(rev5, 0),
            "estimated_cost": round(cost5, 0),
            "net_profit": round(net5, 0),
            "risk_pct": 22,
            "is_recommended": False,
            "explanation_en": f"Skip mandi commission → ₹{price5:.0f}/qtl (+{DIRECT_BUYER_PREMIUM}%). No commission fees. Buyer negotiation needed.",
            "explanation_mr": f"मंडी कमिशन नाही → ₹{price5:.0f}/क्विंटल (+{DIRECT_BUYER_PREMIUM}%). थेट खरेदीदाराशी व्यवहार.",
            "explanation_hi": f"मंडी कमीशन नहीं → ₹{price5:.0f}/क्विंटल (+{DIRECT_BUYER_PREMIUM}%)। सीधा खरीदार से सौदा।",
            "signals": {"buyer_premium_pct": DIRECT_BUYER_PREMIUM, "commission_saved": commission_sell_now},
        })

        # Mark best scenario
        best = max(scenarios, key=lambda s: s["net_profit"])
        best["is_recommended"] = True

        return scenarios
