"""
MahaKrushi AI – FastAPI Main Application
Maharashtra Smart Farming Intelligence Platform
"""
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

# Import all models to register with metadata (must be before create_tables)
import models.user
import models.geography
import models.equipment
import models.infrastructure
import models.data_models
import models.assistant
import models.agri_intelligence  # NEW: CropCycle, HarvestForecast, ProfitScenario, etc.
# import models.otp (removed)


from database import create_tables

# ── Routers ────────────────────────────────────────────────────
from routers.auth import router as auth_router
from routers.weather import router as weather_router
from routers.mandi import router as mandi_router
from routers.farmers import router as farmer_router
from routers.equipment import router as equip_router
from routers.labs import router as labs_router
from routers.storage import router as storage_router
from routers.notifications import router as notif_router
from routers.geography import router as geo_router
from routers.assistant import router as assistant_router
from routers.agents import router as agents_router          # NEW: AI Agents
from routers.crop_cycles import router as crop_cycles_router  # NEW: Crop Lifecycle

# Keep old routers for backwards compatibility
try:
    from routers.districts import router as districts_router
    _has_districts = True
except ImportError:
    _has_districts = False

try:
    from routers.advisory import router as advisory_router
    _has_advisory = True
except ImportError:
    _has_advisory = False

try:
    from routers.pest import router as pest_router
    _has_pest = True
except ImportError:
    _has_pest = False

try:
    from routers.satellite import router as satellite_router
    _has_satellite = True
except ImportError:
    _has_satellite = False

# ── Startup / Shutdown ─────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create DB tables
    try:
        await create_tables()
        print("Database tables verified/created")
    except Exception as e:
        print(f"Database table creation skipped (likely already exists): {e}")
    
    # Run seed (idempotent – only seeds if empty)
    try:
        from seed import seed_database
        await seed_database()
    except Exception as e:
        print(f"Seed skipped: {e}")
    
    # Start APScheduler
    try:
        from jobs.scheduler import start_scheduler
        start_scheduler()
        print("APScheduler started")
    except Exception as e:
        print(f"Scheduler skipped: {e}")

    yield
    
    # Shutdown
    try:
        from jobs.scheduler import stop_scheduler
        stop_scheduler()
    except Exception:
        pass

# ── App ──────────────────────────────────────────────────────────
app = FastAPI(
    title="MahaKrushi AI API",
    description="Maharashtra Smart Farming Intelligence Platform – All APIs",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register Routers ──────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(weather_router)
app.include_router(mandi_router)
app.include_router(farmer_router)
app.include_router(equip_router)
app.include_router(labs_router)
app.include_router(storage_router)
app.include_router(notif_router)
app.include_router(geo_router)
app.include_router(assistant_router)
app.include_router(agents_router)       # AI Agents: farm-decision, profit, harvest, risk, buyer
app.include_router(crop_cycles_router)  # Crop lifecycle tracking

# Disease detection
try:
    from routers.disease import router as disease_router
    app.include_router(disease_router)
except Exception as e:
    print(f"[warn] disease router: {e}")


# Backwards compat
if _has_districts:
    app.include_router(districts_router)
if _has_advisory:
    app.include_router(advisory_router)
if _has_pest:
    app.include_router(pest_router)
if _has_satellite:
    app.include_router(satellite_router)

# ── Health ────────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    return {"status": "ok", "app": "MahaKrushi AI", "version": "2.0.0", "docs": "/docs"}

@app.get("/health", tags=["Health"])
async def health():
    return {
        "status": "healthy",
        "database": "SQLite (async)",
        "weather_api": "Open-Meteo (free, no key)",
        "mandi_api": "data.gov.in (free)",
        "real_time": ["weather (15min refresh)", "mandi (30min refresh)", "WebSocket notifications"],
        "agents": ["FarmDecisionAgent", "HarvestAgent", "ProfitAgent", "RiskAgent", "BuyerAgent"],
        "new_apis": ["/api/agents/*", "/api/crop-cycles"],
    }
