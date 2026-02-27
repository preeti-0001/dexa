from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime
from bson import ObjectId
from typing import Optional
from app.schemas.schemas import GoalCreate
from app.core.security import get_current_user
from app.db.database import get_database
from app.services.activity_service import log_event

router = APIRouter(prefix="/goals", tags=["goals"])


def fmt(doc):
    doc["id"] = str(doc.pop("_id"))
    doc["task_ids"] = [str(t) for t in doc.get("task_ids", [])]
    return doc


@router.get("")
async def list_goals(
    status: Optional[str] = None,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    query = {"user_id": user_id}
    if status:
        query["status"] = status
    goals = await db.goals.find(query).sort("priority", 1).to_list(50)
    return [fmt(g) for g in goals]


@router.post("")
async def create_goal(
    body: GoalCreate,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    now = datetime.utcnow()
    goal_doc = {
        "user_id": user_id,
        "title": body.title,
        "description": body.description,
        "status": "active",
        "clarity_score": 70,
        "priority": body.priority,
        "deadline": body.deadline,
        "task_ids": [],
        "tags": body.tags,
        "created_at": now,
        "updated_at": now
    }
    result = await db.goals.insert_one(goal_doc)
    goal_doc["_id"] = result.inserted_id
    await log_event(db, user_id, "goal_created", "goal", str(result.inserted_id),
                    {"goal_title": body.title})
    return fmt(goal_doc)


@router.patch("/{goal_id}")
async def update_goal(
    goal_id: str,
    body: dict,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    goal = await db.goals.find_one({"_id": ObjectId(goal_id), "user_id": user_id})
    if not goal:
        raise HTTPException(404, "Goal not found")
    
    allowed = {"title", "description", "status", "priority", "deadline", "tags"}
    updates = {k: v for k, v in body.items() if k in allowed}
    updates["updated_at"] = datetime.utcnow()
    
    await db.goals.update_one({"_id": ObjectId(goal_id)}, {"$set": updates})
    if updates.get("status") == "completed":
        await log_event(db, user_id, "goal_completed", "goal", goal_id, {"goal_title": goal["title"]})
    
    updated = await db.goals.find_one({"_id": ObjectId(goal_id)})
    return fmt(updated)


@router.delete("/{goal_id}")
async def delete_goal(
    goal_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    result = await db.goals.delete_one({"_id": ObjectId(goal_id), "user_id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(404, "Goal not found")
    return {"deleted": True}
