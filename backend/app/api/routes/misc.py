from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime, timedelta
from bson import ObjectId
from app.schemas.schemas import EnergyUpdate
from app.core.security import get_current_user
from app.db.database import get_database
from app.services.scheduler_service import generate_daily_schedule, determine_strategy
from app.services.activity_service import log_event

# ── Schedule ────────────────────────────────────────────────────────────────
schedule_router = APIRouter(prefix="/schedule", tags=["schedule"])


def fmt(doc):
    if "_id" in doc:
        doc["id"] = str(doc.pop("_id"))
    return doc


@schedule_router.get("/today")
async def get_today_schedule(
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    
    schedule = await db.schedules.find_one({"user_id": user_id, "date": today})
    if not schedule:
        persona = await db.personas.find_one({"user_id": user_id}) or {}
        schedule = await generate_daily_schedule(db, user_id, persona)
        result = await db.schedules.insert_one(schedule)
        schedule["_id"] = result.inserted_id
        await log_event(db, user_id, "schedule_generated", "schedule", str(schedule["_id"]),
                        {"strategy": str(schedule["strategy"])}, source="system")
    
    return fmt(schedule)


@schedule_router.post("/regenerate")
async def regenerate_schedule(
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    persona = await db.personas.find_one({"user_id": user_id}) or {}
    
    schedule = await generate_daily_schedule(db, user_id, persona)
    await db.schedules.replace_one(
        {"user_id": user_id, "date": today},
        schedule,
        upsert=True
    )
    saved = await db.schedules.find_one({"user_id": user_id, "date": today})
    await log_event(db, user_id, "schedule_generated", "schedule", str(saved["_id"]),
                    {"strategy": str(schedule["strategy"])}, source="system")
    return fmt(saved)


@schedule_router.patch("/block/{task_id}/complete")
async def complete_block(
    task_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    
    await db.schedules.update_one(
        {"user_id": user_id, "date": today, "time_blocks.task_id": task_id},
        {"$set": {"time_blocks.$.status": "completed", "updated_at": datetime.utcnow()}}
    )
    now = datetime.utcnow()
    await db.tasks.update_one(
        {"_id": ObjectId(task_id)},
        {"$set": {"status": "completed", "completed_at": now, "updated_at": now}}
    )
    await log_event(db, user_id, "task_completed", "task", task_id)
    return {"completed": True}


# ── Persona ─────────────────────────────────────────────────────────────────
persona_router = APIRouter(prefix="/persona", tags=["persona"])


@persona_router.get("")
async def get_persona(
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    persona = await db.personas.find_one({"user_id": user_id})
    if not persona:
        raise HTTPException(404, "Persona not found")
    persona["id"] = str(persona.pop("_id"))
    return persona


@persona_router.patch("/energy")
async def update_energy(
    body: EnergyUpdate,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    
    has_deadline = bool(await db.tasks.find_one({
        "user_id": user_id,
        "status": {"$in": ["pending", "in_progress"]},
        "deadline": {"$exists": True, "$ne": None}
    }))
    
    mood = body.mood or ("tired" if body.energy_level <= 4 else "focused" if body.energy_level >= 7 else "neutral")
    new_mode = determine_strategy(body.energy_level, has_deadline, mood)
    
    await db.personas.update_one(
        {"user_id": user_id},
        {"$set": {
            "energy_level": body.energy_level,
            "mood": mood,
            "current_mode": new_mode,
            "updated_at": datetime.utcnow()
        }},
        upsert=True
    )
    await log_event(db, user_id, "energy_update", "persona", None,
                    {"energy_level": body.energy_level, "mood": mood, "mode": str(new_mode)})
    
    return {"energy_level": body.energy_level, "mood": mood, "current_mode": new_mode}


# ── Activity Log ─────────────────────────────────────────────────────────────
activity_router = APIRouter(prefix="/activity", tags=["activity"])


@activity_router.get("")
async def get_activity(
    limit: int = 50,
    event_type: str = None,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    query = {"user_id": user_id}
    if event_type:
        query["event_type"] = event_type
    
    logs = await db.activity_logs.find(query).sort("timestamp", -1).limit(limit).to_list(limit)
    result = []
    for log in logs:
        log["id"] = str(log.pop("_id"))
        result.append(log)
    return result


@activity_router.get("/stats")
async def get_stats(
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    
    # Task completion stats
    pipeline = [
        {"$match": {"user_id": user_id, "timestamp": {"$gte": seven_days_ago}}},
        {"$group": {"_id": "$event_type", "count": {"$sum": 1}}}
    ]
    stats_raw = await db.activity_logs.aggregate(pipeline).to_list(20)
    stats = {s["_id"]: s["count"] for s in stats_raw}
    
    total_tasks = await db.tasks.count_documents({"user_id": user_id})
    completed_tasks = await db.tasks.count_documents({"user_id": user_id, "status": "completed"})
    pending_tasks = await db.tasks.count_documents({"user_id": user_id, "status": "pending"})
    active_goals = await db.goals.count_documents({"user_id": user_id, "status": "active"})
    
    persona = await db.personas.find_one({"user_id": user_id}) or {}
    
    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": pending_tasks,
        "active_goals": active_goals,
        "completion_rate": round(completed_tasks / total_tasks * 100, 1) if total_tasks > 0 else 0,
        "weekly_events": stats,
        "current_energy": persona.get("energy_level", 7),
        "current_mood": persona.get("mood", "focused"),
        "current_mode": persona.get("current_mode", "maintenance")
    }
