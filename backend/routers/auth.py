from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr, validator
from typing import Optional
from datetime import datetime, timedelta
from database import get_db
from models.user import User
from core.security import (
    hash_password, verify_password, create_access_token,
    create_refresh_token, decode_token, generate_otp
)
from core.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["Auth"])

# ── Schemas ──────────────────────────────────────────────
class RegisterRequest(BaseModel):
    full_name: str
    mobile: str
    email: Optional[str] = None
    password: str
    role: str = "farmer"  # farmer / equipment_owner / storage_owner
    preferred_language: str = "mr"

class LoginRequest(BaseModel):
    mobile: str
    password: str

class OTPRequest(BaseModel):
    mobile: str

class OTPVerifyRequest(BaseModel):
    mobile: str
    otp: str

class RefreshRequest(BaseModel):
    refresh_token: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: int
    role: str
    full_name: str

# ── Endpoints ────────────────────────────────────────────
@router.post("/register", response_model=TokenResponse)
async def register(data: RegisterRequest, db: AsyncSession = Depends(get_db)):
    # Check mobile exists
    existing = await db.execute(select(User).where(User.mobile == data.mobile))
    if existing.scalar_one_or_none():
        raise HTTPException(400, "Mobile number already registered")
    
    user = User(
        mobile=data.mobile,
        email=data.email,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
        role=data.role,
        preferred_language=data.preferred_language,
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    await db.flush()   # get user.id

    access = create_access_token({"sub": str(user.id), "role": user.role})
    refresh = create_refresh_token({"sub": str(user.id)})
    return TokenResponse(
        access_token=access, refresh_token=refresh,
        user_id=user.id, role=user.role, full_name=user.full_name
    )

@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.mobile == data.mobile))
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Invalid mobile or password")
    if not user.is_active:
        raise HTTPException(403, "Account deactivated")

    access = create_access_token({"sub": str(user.id), "role": user.role})
    refresh = create_refresh_token({"sub": str(user.id)})
    return TokenResponse(
        access_token=access, refresh_token=refresh,
        user_id=user.id, role=user.role, full_name=user.full_name
    )

@router.post("/request-otp")
async def request_otp(data: OTPRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.mobile == data.mobile))
    user = result.scalar_one_or_none()
    
    otp = generate_otp()
    # In production: send via SMS (Twilio/MSG91). For now: return in response (dev mode)
    expires = datetime.utcnow() + timedelta(minutes=10)
    
    if user:
        user.otp = otp
        user.otp_expires = expires
    
    # DEV MODE: return OTP in response
    return {"message": "OTP generated (dev mode)", "otp": otp, "expires_in": "10 minutes"}

@router.post("/verify-otp", response_model=TokenResponse)
async def verify_otp(data: OTPVerifyRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.mobile == data.mobile))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(404, "User not found. Please register first.")
    if not user.otp or user.otp != data.otp:
        raise HTTPException(400, "Invalid OTP")
    if user.otp_expires and datetime.utcnow() > user.otp_expires:
        raise HTTPException(400, "OTP expired")

    user.otp = None
    user.otp_expires = None
    user.is_verified = True

    access = create_access_token({"sub": str(user.id), "role": user.role})
    refresh = create_refresh_token({"sub": str(user.id)})
    return TokenResponse(
        access_token=access, refresh_token=refresh,
        user_id=user.id, role=user.role, full_name=user.full_name
    )

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token_endpoint(data: RefreshRequest, db: AsyncSession = Depends(get_db)):
    payload = decode_token(data.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(401, "Invalid refresh token")
    
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(401, "User not found")

    access = create_access_token({"sub": str(user.id), "role": user.role})
    refresh = create_refresh_token({"sub": str(user.id)})
    return TokenResponse(
        access_token=access, refresh_token=refresh,
        user_id=user.id, role=user.role, full_name=user.full_name
    )

@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "full_name": current_user.full_name,
        "mobile": current_user.mobile,
        "email": current_user.email,
        "role": current_user.role,
        "preferred_language": current_user.preferred_language,
        "is_verified": current_user.is_verified,
        "created_at": current_user.created_at,
    }
