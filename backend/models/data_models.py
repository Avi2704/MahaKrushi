from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean, JSON
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime

class WeatherSnapshot(Base):
    __tablename__ = "weather_snapshots"
    id = Column(Integer, primary_key=True)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=True)
    district_name = Column(String(100), index=True)
    lat = Column(Float)
    lon = Column(Float)
    temperature = Column(Float)
    feels_like = Column(Float)
    humidity = Column(Integer)
    rainfall_mm = Column(Float, default=0)
    wind_speed_kmh = Column(Float)
    wind_direction = Column(Integer)
    cloud_cover = Column(Integer)
    weather_code = Column(Integer)
    condition = Column(String(100))
    pressure = Column(Float)
    uv_index = Column(Float)
    forecast_json = Column(Text, default="[]")      # 7-day JSON
    hourly_json = Column(Text, default="[]")        # 24h JSON
    alerts_json = Column(Text, default="[]")        # active alerts
    fetched_at = Column(DateTime, default=datetime.utcnow, index=True)

    district = relationship("District")

class MandiPrice(Base):
    __tablename__ = "mandi_prices"
    id = Column(Integer, primary_key=True)
    mandi_name = Column(String(255), nullable=False, index=True)
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=True)
    district_name = Column(String(100), index=True)
    crop = Column(String(150), nullable=False, index=True)
    crop_variety = Column(String(150))
    min_price = Column(Float)
    modal_price = Column(Float)
    max_price = Column(Float)
    unit = Column(String(20), default="Quintal")
    arrival_qty = Column(Float, default=0)
    price_date = Column(String(20))           # "2024-03-24"
    trend = Column(String(10), default="stable")   # up/down/stable
    fetched_at = Column(DateTime, default=datetime.utcnow, index=True)

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    notification_type = Column(String(50))     # weather_alert / price_change / equipment / advisory
    title = Column(String(255))
    message = Column(Text)
    entity_type = Column(String(50))           # district / crop / equipment
    entity_id = Column(String(50))
    is_read = Column(Boolean, default=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User", back_populates="notifications")
