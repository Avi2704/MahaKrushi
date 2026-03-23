from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime

class District(Base):
    __tablename__ = "districts"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    region = Column(String(100))
    lat = Column(Float)
    lon = Column(Float)
    talukas = relationship("Taluka", back_populates="district")

class Taluka(Base):
    __tablename__ = "talukas"
    id = Column(Integer, primary_key=True)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    lat = Column(Float)
    lon = Column(Float)
    district = relationship("District", back_populates="talukas")
    villages = relationship("Village", back_populates="taluka")

class Village(Base):
    __tablename__ = "villages"
    id = Column(Integer, primary_key=True)
    taluka_id = Column(Integer, ForeignKey("talukas.id"), nullable=False, index=True)
    name = Column(String(150), nullable=False)
    lat = Column(Float)
    lon = Column(Float)
    taluka = relationship("Taluka", back_populates="villages")

class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    gender = Column(String(10))
    date_of_birth = Column(String(20))
    district_id = Column(Integer, ForeignKey("districts.id"))
    taluka_id = Column(Integer, ForeignKey("talukas.id"))
    village_id = Column(Integer, ForeignKey("villages.id"), nullable=True)
    full_address = Column(Text)
    latitude = Column(Float)
    longitude = Column(Float)
    farm_size_acres = Column(Float)
    soil_type = Column(String(100))
    irrigation_type = Column(String(100))
    primary_crop = Column(String(100))
    secondary_crop = Column(String(100))
    profile_photo_url = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="farmer_profile")
    district = relationship("District")
    taluka = relationship("Taluka")
    village = relationship("Village")
