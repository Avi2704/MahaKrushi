from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum, Float, Text, ForeignKey
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime
import enum

class UserRole(str, enum.Enum):
    farmer = "farmer"
    equipment_owner = "equipment_owner"
    storage_owner = "storage_owner"
    admin = "admin"

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=True, index=True)
    mobile = Column(String(20), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), default="farmer")
    full_name = Column(String(255), nullable=False)
    preferred_language = Column(String(10), default="mr")  # mr=Marathi, hi=Hindi, en=English
    otp = Column(String(10), nullable=True)
    otp_expires = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    farmer_profile = relationship("FarmerProfile", back_populates="user", uselist=False)
    equipment_listings = relationship("Equipment", back_populates="owner")
    notifications = relationship("Notification", back_populates="user")
    rental_inquiries = relationship("RentalInquiry", back_populates="farmer")
