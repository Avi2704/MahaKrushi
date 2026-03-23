from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean, JSON
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime

class Lab(Base):
    __tablename__ = "labs"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    lab_type = Column(String(50), nullable=False)       # Soil / Seed / Both
    certification = Column(String(200))
    ownership = Column(String(30))                      # Government / Private / University
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=True)
    taluka_id = Column(Integer, ForeignKey("talukas.id"), nullable=True)
    city = Column(String(150))
    address = Column(Text)
    latitude = Column(Float)
    longitude = Column(Float)
    phone = Column(String(20))
    alt_phone = Column(String(20))
    email = Column(String(255))
    website = Column(String(500))
    services = Column(Text, default="[]")   # JSON list
    operating_hours = Column(String(200))
    is_verified = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    district = relationship("District")
    taluka = relationship("Taluka")

class ColdStorage(Base):
    __tablename__ = "cold_storage"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    storage_type = Column(String(100), index=True)     # Cold Storage / Onion Storage / Grain Warehouse / etc.
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=True)
    taluka_id = Column(Integer, ForeignKey("talukas.id"), nullable=True)
    city = Column(String(150))
    address = Column(Text)
    latitude = Column(Float)
    longitude = Column(Float)
    phone = Column(String(20))
    alt_phone = Column(String(20))
    supported_crops = Column(Text, default="[]")    # JSON list
    capacity_tons = Column(Integer, default=0)
    available_capacity = Column(Integer, default=0)
    temp_range = Column(String(50))
    owner_name = Column(String(255))
    is_verified = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    district = relationship("District")
