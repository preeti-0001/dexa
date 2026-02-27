from fastapi import APIRouter, HTTPException, Depends, status
from datetime import datetime
from bson import ObjectId
from app.schemas.schemas import UserCreate, UserLogin, Token, UserOut
from app.core.security import get_password_hash, verify_password, create_access_token
from app.db.database import get_database

router = APIRouter(prefix="/auth", tags=["auth"])


def format_user(user: dict) -> UserOut:
    return UserOut(
        id=str(user["_id"]),
        email=user["email"],
        name=user["name"],
        timezone=user.get("timezone", "UTC"),
        work_hours=user.get("work_hours", {"start": "09:00", "end": "18:00"}),
        created_at=user["created_at"]
    )


@router.post("/register", response_model=Token)
async def register(user_data: UserCreate, db=Depends(get_database)):
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    now = datetime.utcnow()
    user_doc = {
        "email": user_data.email,
        "name": user_data.name,
        "password_hash": get_password_hash(user_data.password),
        "timezone": user_data.timezone,
        "work_hours": {"start": "09:00", "end": "18:00"},
        "preferences": {"notifications": True, "theme": "dark"},
        "created_at": now,
        "updated_at": now
    }
    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    
    # Create initial persona state
    await db.personas.insert_one({
        "user_id": user_id,
        "energy_level": 7,
        "mood": "focused",
        "peak_hours": ["09:00-11:00", "14:00-16:00"],
        "current_mode": "maintenance",
        "work_hours": {"start": "09:00", "end": "18:00"},
        "updated_at": now
    })
    
    token = create_access_token({"sub": user_id})
    user_doc["_id"] = result.inserted_id
    return Token(access_token=token, token_type="bearer", user=format_user(user_doc))


@router.post("/login", response_model=Token)
async def login(credentials: UserLogin, db=Depends(get_database)):
    user = await db.users.find_one({"email": credentials.email})
    if not user or not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    token = create_access_token({"sub": str(user["_id"])})
    return Token(access_token=token, token_type="bearer", user=format_user(user))
