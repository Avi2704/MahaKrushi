import asyncio
import json
from database import AsyncSessionLocal
from models.agri_intelligence import BuyerProfile

async def seed_buyers():
    buyers = [
        {
            "name": "Reliance Fresh Procurement",
            "business_name": "Reliance Retail Ltd",
            "phone": "9876543210",
            "district_name": "Nashik",
            "crop_preferences": '["Onion", "Tomato", "Grapes", "Pomegranate"]',
            "avg_price_offered": 1850.0,
            "min_qty_qtl": 20.0,
            "max_qty_qtl": 500.0,
            "quality_preference": "A Grade Only",
            "rating": 4.8,
            "is_verified": True
        },
        {
            "name": "Sahyadri Farms Supermarket",
            "business_name": "Sahyadri FPC",
            "phone": "9988776655",
            "district_name": "Nashik",
            "crop_preferences": '["Grapes", "Tomato", "Onion"]',
            "avg_price_offered": 1900.0,
            "min_qty_qtl": 50.0,
            "max_qty_qtl": 1000.0,
            "quality_preference": "Export Quality",
            "rating": 4.9,
            "is_verified": True
        },
        {
            "name": "Local APMC Trader Rahul",
            "business_name": "Om Sai Traders",
            "phone": "9123456789",
            "district_name": "Nashik",
            "crop_preferences": '["Onion", "Soybean", "Wheat", "Maize"]',
            "avg_price_offered": 1700.0,
            "min_qty_qtl": 5.0,
            "max_qty_qtl": 150.0,
            "quality_preference": "B Grade / Any",
            "rating": 3.8,
            "is_verified": False
        },
        {
            "name": "BigBasket Sourcing",
            "business_name": "Innovative Retail Concepts",
            "phone": "9998887776",
            "district_name": "Pune",
            "crop_preferences": '["Tomato", "Onion", "Banana"]',
            "avg_price_offered": 1800.0,
            "min_qty_qtl": 10.0,
            "max_qty_qtl": 200.0,
            "quality_preference": "A Grade",
            "rating": 4.5,
            "is_verified": True
        },
        {
            "name": "Cotton King Mills",
            "business_name": "CK Textiles",
            "phone": "8887776665",
            "district_name": "Jalgaon",
            "crop_preferences": '["Cotton"]',
            "avg_price_offered": 7500.0,
            "min_qty_qtl": 10.0,
            "max_qty_qtl": 500.0,
            "quality_preference": "Long Staple",
            "rating": 4.6,
            "is_verified": True
        }
    ]

    async with AsyncSessionLocal() as session:
        # Check if already seeded
        from sqlalchemy import select
        res = await session.execute(select(BuyerProfile).limit(1))
        if res.scalar_one_or_none():
            print("Buyers already seeded.")
            return

        for b in buyers:
            buyer = BuyerProfile(**b)
            session.add(buyer)
        await session.commit()
        print(f"Seeded {len(buyers)} buyers.")

if __name__ == "__main__":
    asyncio.run(seed_buyers())
