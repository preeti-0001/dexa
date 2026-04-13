"""
plans.py — Plan Proposal API
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
POST   /api/plans/preview          → GoalParser + TaskGenerator → returns PlanPreview
POST   /api/plans/confirm/{id}     → User approves / edits / rejects the plan
GET    /api/plans                  → List all plan proposals for current user
GET    /api/plans/{id}             → Get a single plan proposal
DELETE /api/plans/{id}             → Hard delete a proposal (admin / cleanup)
"""

from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime
from bson import ObjectId
from typing import Optional

from app.schemas.schemas import PlanPreview, PlanConfirmation, PlanConfirmationOut
from app.core.security import get_current_user
from app.db.database import get_database
from app.services.plan_service import create_plan_preview, confirm_plan

router = APIRouter(prefix="/plans", tags=["plans"])


def _fmt_proposal(doc: dict) -> dict:
    """Serialize a plan_proposals MongoDB document for the API response."""
    doc["id"] = str(doc.pop("_id"))
    return doc


# ── POST /plans/preview ───────────────────────────────────────────────────

class PlanPreviewRequest:
    """Simple request body for the preview endpoint."""
    def __init__(self, goal_input: str, existing_goal_id: Optional[str] = None):
        self.goal_input = goal_input
        self.existing_goal_id = existing_goal_id


from pydantic import BaseModel

class PlanPreviewBody(BaseModel):
    goal_input: str
    existing_goal_id: Optional[str] = None   # If set, skip GoalParser and use this goal


@router.post("/preview", response_model=PlanPreview)
async def preview_plan(
    body: PlanPreviewBody,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    """
    Step 1 of the new flow:
    - Run GoalParser on goal_input (or load existing goal if existing_goal_id provided)
    - Save goal to DB
    - Run TaskGenerator to propose tasks
    - Store plan_proposal with status=pending_confirmation
    - Return PlanPreview (NOT yet creating any tasks)
    """
    user_id = str(current_user["_id"])
    try:
        preview = await create_plan_preview(
            db=db,
            user_id=user_id,
            raw_input=body.goal_input,
            existing_goal_id=body.existing_goal_id
        )
        return preview
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Plan generation failed: {str(e)}")


# ── POST /plans/confirm/{plan_id} ─────────────────────────────────────────

@router.post("/confirm/{plan_id}", response_model=PlanConfirmationOut)
async def confirm_plan_route(
    plan_id: str,
    body: PlanConfirmation,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    """
    Step 2 of the new flow — user makes a decision on the plan:

    action=approve → All proposed tasks saved as status=pending, linked to goal
    action=edit    → Apply edits (body.edits list), then save as pending
    action=reject  → Mark proposal rejected; goal stays, no tasks created

    body.edits format:
    [
      {"index": 0, "changes": {"title": "New title", "difficulty": 6}},
      {"index": 2, "changes": {"estimated_minutes": 60}}
    ]
    """
    user_id = str(current_user["_id"])
    try:
        result = await confirm_plan(
            db=db,
            user_id=user_id,
            plan_id=plan_id,
            action=body.action,
            edits=body.edits,
            rejection_reason=body.rejection_reason
        )
        return PlanConfirmationOut(
            action=result["action"],
            goal_id=result["goal_id"],
            created_task_ids=result["created_task_ids"],
            message=result["message"]
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Confirmation failed: {str(e)}")


# ── GET /plans ────────────────────────────────────────────────────────────

@router.get("")
async def list_plans(
    status: Optional[str] = None,
    limit: int = 20,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    """
    List all plan proposals for the current user.
    Optional ?status=pending_confirmation|approved|edited|rejected
    """
    user_id = str(current_user["_id"])
    query: dict = {"user_id": user_id}
    if status:
        query["status"] = status

    plans = await db.plan_proposals.find(query).sort("created_at", -1).limit(limit).to_list(limit)
    return [_fmt_proposal(p) for p in plans]


# ── GET /plans/{plan_id} ──────────────────────────────────────────────────

@router.get("/{plan_id}")
async def get_plan(
    plan_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    """Get a single plan proposal by ID."""
    user_id = str(current_user["_id"])
    try:
        plan = await db.plan_proposals.find_one({
            "_id": ObjectId(plan_id),
            "user_id": user_id
        })
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid plan ID")

    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    return _fmt_proposal(plan)


# ── DELETE /plans/{plan_id} ───────────────────────────────────────────────

@router.delete("/{plan_id}")
async def delete_plan(
    plan_id: str,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    """Hard delete a plan proposal (e.g. already actioned or cleanup)."""
    user_id = str(current_user["_id"])
    try:
        result = await db.plan_proposals.delete_one({
            "_id": ObjectId(plan_id),
            "user_id": user_id
        })
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid plan ID")

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Plan not found")
    return {"deleted": True, "plan_id": plan_id}
