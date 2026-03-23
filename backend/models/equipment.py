from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean, JSON
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime

class Equipment(Base):
    __tablename__ = "equipment"
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    equipment_name = Column(String(255), nullable=False, index=True)
    category = Column(String(100), nullable=False, index=True)
    brand = Column(String(100))
    model = Column(String(100))
    description = Column(Text)
    price_per_hour = Column(Float)
    price_per_day = Column(Float, nullable=False)
    district_id = Column(Integer, ForeignKey("districts.id"))
    taluka_id = Column(Integer, ForeignKey("talukas.id"), nullable=True)
    village_id = Column(Integer, ForeignKey("villages.id"), nullable=True)
    latitude = Column(Float)
    longitude = Column(Float)
    contact_number = Column(String(20))
    image_urls = Column(Text, default="[]")   # JSON string
    availability_status = Column(String(20), default="available")  # available/rented/unavailable
    available_from = Column(String(20))
    available_to = Column(String(20))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    owner = relationship("User", back_populates="equipment_listings")
    district = relationship("District")
    inquiries = relationship("RentalInquiry", back_populates="equipment")

class RentalInquiry(Base):
    __tablename__ = "rental_inquiries"
    id = Column(Integer, primary_key=True)
    equipment_id = Column(Integer, ForeignKey("equipment.id"), nullable=False)
    farmer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    start_date = Column(String(20))
    end_date = Column(String(20))
    message = Column(Text)
    status = Column(String(20), default="pending")  # pending/accepted/rejected
    created_at = Column(DateTime, default=datetime.utcnow)

    equipment = relationship("Equipment", back_populates="inquiries")
    farmer = relationship("User", back_populates="rental_inquiries")
