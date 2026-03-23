from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db
from models.geography import District, Taluka, Village

router = APIRouter(prefix="/geo", tags=["Geography"])

@router.get("/districts")
async def list_districts(region: str = Query(None), db: AsyncSession = Depends(get_db)):
    query = select(District)
    if region:
        query = query.where(District.region.ilike(f"%{region}%"))
    result = await db.execute(query.order_by(District.name))
    districts = result.scalars().all()
    return {"total": len(districts), "data": [
        {"id": d.id, "name": d.name, "region": d.region, "lat": d.lat, "lon": d.lon}
        for d in districts
    ]}

@router.get("/talukas")
async def list_talukas(district_id: int = Query(None), district_name: str = Query(None), db: AsyncSession = Depends(get_db)):
    query = select(Taluka)
    if district_id:
        query = query.where(Taluka.district_id == district_id)
    elif district_name:
        subq = select(District.id).where(District.name.ilike(f"%{district_name}%"))
        query = query.where(Taluka.district_id.in_(subq))
    result = await db.execute(query.order_by(Taluka.name))
    talukas = result.scalars().all()
    return {"total": len(talukas), "data": [
        {"id": t.id, "name": t.name, "district_id": t.district_id, "lat": t.lat, "lon": t.lon}
        for t in talukas
    ]}

@router.get("/villages")
async def list_villages(taluka_id: int = Query(None), search: str = Query(None), db: AsyncSession = Depends(get_db)):
    query = select(Village)
    if taluka_id:
        query = query.where(Village.taluka_id == taluka_id)
    if search:
        query = query.where(Village.name.ilike(f"%{search}%"))
    result = await db.execute(query.order_by(Village.name).limit(100))
    villages = result.scalars().all()
    return {"total": len(villages), "data": [
        {"id": v.id, "name": v.name, "taluka_id": v.taluka_id, "lat": v.lat, "lon": v.lon}
        for v in villages
    ]}
