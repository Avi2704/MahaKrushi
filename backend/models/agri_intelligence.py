"""
MahaKrushi AI — Agri Intelligence Models
New models for: CropCycle, HarvestForecast, ProfitScenario, BuyerProfile,
TransportBooking, AgentAction, FarmRiskAlert, StorageReservation
"""
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, ForeignKey,
    Text, Boolean, Date
)
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime


class CropCycle(Base):
    """Tracks a single crop sowing-to-harvest lifecycle for a farmer."""
    __tablename__ = "crop_cycles"

    id = Column(Integer, primary_key=True, index=True)
    farmer_profile_id = Column(Integer, ForeignKey("farmer_profiles.id"), nullable=False, index=True)
    crop = Column(String(100), nullable=False, index=True)
    variety = Column(String(100))
    plot_acres = Column(Float, default=1.0)
    soil_type = Column(String(100))
    irrigation_type = Column(String(100))
    sowing_date = Column(String(20), nullable=False)          # "YYYY-MM-DD"
    expected_harvest_date = Column(String(20))
    actual_harvest_date = Column(String(20))
    stage = Column(String(50), default="sowing")              # sowing/germination/growth/flowering/maturity/harvested
    expected_qty_qtl = Column(Float)                          # Expected quintals
    actual_qty_qtl = Column(Float)
    quality_grade = Column(String(10))                        # A / B / C
    notes = Column(Text)
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    farmer_profile = relationship("FarmerProfile")
    harvest_forecasts = relationship("HarvestForecast", back_populates="crop_cycle", cascade="all,delete-orphan")
    profit_scenarios = relationship("ProfitScenario", back_populates="crop_cycle", cascade="all,delete-orphan")
    storage_reservations = relationship("StorageReservation", back_populates="crop_cycle")


class HarvestForecast(Base):
    """AI-generated harvest prediction for a crop cycle."""
    __tablename__ = "harvest_forecasts"

    id = Column(Integer, primary_key=True, index=True)
    crop_cycle_id = Column(Integer, ForeignKey("crop_cycles.id"), nullable=False, index=True)
    predicted_date = Column(String(20))
    predicted_qty_qtl = Column(Float)
    predicted_grade = Column(String(10), default="B")          # A / B / C
    confidence_pct = Column(Integer, default=70)               # 0–100
    weather_risk = Column(String(20), default="low")           # low / medium / high
    readiness_score = Column(Integer, default=0)               # 0–100
    days_to_harvest = Column(Integer)
    agent_reasoning = Column(Text, default="{}")               # JSON string
    generated_at = Column(DateTime, default=datetime.utcnow, index=True)

    crop_cycle = relationship("CropCycle", back_populates="harvest_forecasts")


class ProfitScenario(Base):
    """AI-computed profit scenario for a crop cycle (5 scenarios per cycle)."""
    __tablename__ = "profit_scenarios"

    id = Column(Integer, primary_key=True, index=True)
    crop_cycle_id = Column(Integer, ForeignKey("crop_cycles.id"), nullable=False, index=True)
    scenario_type = Column(String(50), nullable=False)         # sell_now / store_15d / store_30d / other_mandi / direct_buyer
    scenario_label = Column(String(150))
    estimated_price_per_qtl = Column(Float, default=0)
    estimated_qty_qtl = Column(Float, default=0)
    estimated_revenue = Column(Float, default=0)
    estimated_cost = Column(Float, default=0)                  # transport + storage + commission
    net_profit = Column(Float, default=0)
    risk_pct = Column(Integer, default=0)                      # 0–100 risk percentage
    is_recommended = Column(Boolean, default=False)
    explanation_en = Column(Text)
    explanation_mr = Column(Text)
    explanation_hi = Column(Text)
    signals_used = Column(Text, default="[]")                  # JSON list of signals
    generated_at = Column(DateTime, default=datetime.utcnow, index=True)

    crop_cycle = relationship("CropCycle", back_populates="profit_scenarios")


class BuyerProfile(Base):
    """Registered buyers/traders who want to purchase produce."""
    __tablename__ = "buyer_profiles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    business_name = Column(String(255))
    phone = Column(String(20))
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=True, index=True)
    district_name = Column(String(100))
    crop_preferences = Column(Text, default="[]")              # JSON list of crops
    min_qty_qtl = Column(Float, default=1.0)
    max_qty_qtl = Column(Float, default=1000.0)
    avg_price_offered = Column(Float, default=0)
    quality_preference = Column(String(10), default="Any")     # A / B / C / Any
    is_verified = Column(Boolean, default=False)
    rating = Column(Float, default=4.0)
    total_purchases = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    district = relationship("District")


class TransportBooking(Base):
    """Logistics / transport booking for farm-to-storage or farm-to-market."""
    __tablename__ = "transport_bookings"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    crop_cycle_id = Column(Integer, ForeignKey("crop_cycles.id"), nullable=True)
    pickup_location = Column(String(500))
    destination = Column(String(500))
    vehicle_type = Column(String(50), default="Mini Truck")    # Mini Truck / Truck / Tractor-Trailer
    qty_qtl = Column(Float)
    distance_km = Column(Float)
    estimated_cost = Column(Float)
    scheduled_date = Column(String(20))
    status = Column(String(30), default="pending")             # pending / confirmed / completed / cancelled
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    farmer = relationship("User")


class AgentAction(Base):
    """Audit log of every autonomous action taken by an AI agent."""
    __tablename__ = "agent_actions"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String(100), nullable=False, index=True)
    farmer_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    action_type = Column(String(100))
    input_summary = Column(Text)
    output_summary = Column(Text)
    confidence_pct = Column(Integer, default=75)
    is_approved_by_farmer = Column(Boolean, nullable=True)     # None = pending, True = approved, False = rejected
    executed_at = Column(DateTime, default=datetime.utcnow, index=True)

    farmer = relationship("User")


class FarmRiskAlert(Base):
    """Hyperlocal risk alert generated by the Risk Agent."""
    __tablename__ = "farm_risk_alerts"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=True, index=True)
    district_name = Column(String(100))
    risk_type = Column(String(50), nullable=False, index=True)  # pest / disease / weather / market / flood
    severity = Column(String(20), nullable=False, index=True)   # low / medium / high / critical
    title = Column(String(255))
    description_en = Column(Text)
    description_mr = Column(Text)
    description_hi = Column(Text)
    affected_crops = Column(Text, default="[]")                 # JSON list
    recommended_actions = Column(Text, default="[]")            # JSON list
    is_active = Column(Boolean, default=True, index=True)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    district = relationship("District")


class StorageReservation(Base):
    """Reservation of cold storage / warehouse space for a farmer's produce."""
    __tablename__ = "storage_reservations"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    cold_storage_id = Column(Integer, ForeignKey("cold_storage.id"), nullable=False)
    crop_cycle_id = Column(Integer, ForeignKey("crop_cycles.id"), nullable=True)
    qty_tons = Column(Float, default=0)
    reserved_from = Column(String(20))
    reserved_to = Column(String(20))
    estimated_cost = Column(Float, default=0)
    status = Column(String(30), default="pending")             # pending / confirmed / cancelled
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    farmer = relationship("User")
    cold_storage = relationship("ColdStorage")
    crop_cycle = relationship("CropCycle", back_populates="storage_reservations")
