from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime
from bson import ObjectId
from typing import List, Optional
from app.schemas.schemas import TaskCreate, TaskUpdate, TaskOut, PlanPreview
from app.core.security import get_current_user
from app.db.database import get_database
from app.services.llm_service import score_task
from app.services.activity_service import log_event
from app.services.plan_service import create_plan_preview

router = APIRouter(prefix="/tasks", tags=["tasks"])


def fmt(doc) -> dict:
    doc["id"] = str(doc.pop("_id"))
    if doc.get("goal_id"):
        doc["goal_id"] = str(doc["goal_id"]) if isinstance(doc["goal_id"], ObjectId) else doc["goal_id"]
    return doc


@router.get("")
async def list_tasks(
    status: Optional[str] = None,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    query = {"user_id": user_id}
    if status:
        query["status"] = status
    tasks = await db.tasks.find(query).sort("created_at", -1).limit(100).to_list(100)
    return [fmt(t) for t in tasks]


@router.post("/preview", response_model=PlanPreview)
async def preview_task_as_plan(
    body: TaskCreate,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    """
    NEW PRIMARY ENDPOINT for task creation.

    Instead of immediately creating a pending task, this runs:
      GoalParser(title+description) → TaskGenerator → PlanPreview

    The frontend then shows the plan to the user for confirmation.
    Confirmation is handled by POST /api/plans/confirm/{plan_id}

    Use ?existing_goal_id=<id> to attach tasks to an existing goal
    without re-running GoalParser.
    """
    user_id = str(current_user["_id"])
    goal_input = body.title
    if body.description:
        goal_input = f"{body.title}: {body.description}"

    try:
        preview = await create_plan_preview(
            db=db,
            user_id=user_id,
            raw_input=goal_input,
            existing_goal_id=body.goal_id,
        )
        return preview
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Plan preview failed: {str(e)}")


@router.post("")
async def create_task_direct(
    body: TaskCreate,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    """
    DIRECT task creation — bypasses the plan preview flow.
    Use this only for programmatic/internal task creation
    (e.g. after plan confirmation, quick-add with known fields).

    For user-facing task creation from chat or the UI,
    use POST /tasks/preview → POST /plans/confirm/{id} instead.
    """
    user_id = str(current_user["_id"])
    scored = await score_task(body.title, body.description or "")
    
    now = datetime.utcnow()
    task_doc = {
        "user_id": user_id,
        "goal_id": body.goal_id,
        "title": body.title,
        "description": body.description,
        "status": "pending",
        "task_type": scored.get("task_type", "deep_work"),
        "difficulty": scored.get("difficulty", 5),
        "estimated_minutes": body.estimated_minutes or scored.get("estimated_minutes"),
        "deadline": body.deadline,
        "subtasks": [],
        "scheduled_date": None,
        "completed_at": None,
        "tags": body.tags,
        "created_at": now,
        "updated_at": now
    }
    result = await db.tasks.insert_one(task_doc)
    task_doc["_id"] = result.inserted_id
    
    if body.goal_id:
        await db.goals.update_one(
            {"_id": ObjectId(body.goal_id)},
            {"$addToSet": {"task_ids": str(result.inserted_id)}}
        )
    
    await log_event(db, user_id, "task_created", "task", str(result.inserted_id),
                    {"task_title": body.title, "difficulty": task_doc["difficulty"]})
    return fmt(task_doc)


@router.patch("/{task_id}")
async def update_task(
    task_id: str,
    body: TaskUpdate,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    task = await db.tasks.find_one({"_id": ObjectId(task_id), "user_id": user_id})
    if not task:
        raise HTTPException(404, "Task not found")
    
    updates = body.model_dump(exclude_none=True)
    updates["updated_at"] = datetime.utcnow()
    
    if updates.get("status") == "completed":
        updates["completed_at"] = datetime.utcnow()
        await log_event(db, user_id, "task_completed", "task", task_id,
                        {"task_title": task["title"]})
    elif updates.get("status") == "deferred":
        await log_event(db, user_id, "task_deferred", "task", task_id,
                        {"task_title": task["title"]})
    else:
        await log_event(db, user_id, "task_updated", "task", task_id, updates)
    
    if "subtasks" in updates:
        updates["subtasks"] = [s.model_dump() if hasattr(s, 'model_dump') else s for s in body.subtasks]
    
    await db.tasks.update_one({"_id": ObjectId(task_id)}, {"$set": updates})
    updated = await db.tasks.find_one({"_id": ObjectId(task_id)})
    return fmt(updated)


@router.delete("/{task_id}")
async def delete_task(
    task_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    result = await db.tasks.delete_one({"_id": ObjectId(task_id), "user_id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(404, "Task not found")
    return {"deleted": True}
