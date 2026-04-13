"""
plan_service.py
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
The full new task-creation pipeline:

    User Input
        │
        ▼
    GoalParser      ← parse_goal()
    (parse + save goal)
        │
        ▼
    TaskGenerator   ← generate_proposed_tasks()
    (LLM → proposed tasks, NOT yet pending)
        │
        ▼
    PlanPreview     ← build_plan_preview()
    (stored in plan_proposals, returned to frontend)
        │
        ▼
    User Confirmation  ← confirm_plan()
        ├─ approve  → convert proposed → pending tasks
        ├─ edit     → apply edits, then convert → pending tasks
        └─ reject   → delete proposed, mark plan rejected
"""

import aiohttp
import json
import asyncio
from datetime import datetime, timedelta
from typing import List, Optional
from bson import ObjectId

from app.core.config import settings
from app.schemas.schemas import ProposedTask, PlanPreview, TaskType
from app.services.activity_service import log_event


# ── LLM: Goal Parser ──────────────────────────────────────────────────────

GOAL_PARSER_PROMPT = """You are Dexa's Goal Parser. Given a user's goal description, extract a clean, structured goal.

Respond ONLY with a valid JSON object — no markdown, no extra text:
{
  "title": "<concise goal title, max 60 chars>",
  "description": "<1-2 sentence clear description of what success looks like>",
  "priority": <1-5 integer, 1=critical/urgent, 3=normal, 5=someday>,
  "tags": ["tag1", "tag2"],
  "clarity_score": <0-100, how well-defined this goal is based on the input>,
  "deadline_hint": "<ISO date string if deadline was mentioned, else null>"
}

Priority guide:
- 1 = Critical / blocking other work / has hard deadline
- 2 = High importance, near-term
- 3 = Normal / medium-term
- 4 = Low / nice to have
- 5 = Someday / backlog"""


async def parse_goal(raw_input: str) -> dict:
    """GoalParser: extract structured goal fields from free-form user input."""
    payload = {
        "model": settings.OLLAMA_MODEL,
        "prompt": f"User's goal input: {raw_input}",
        "system": GOAL_PARSER_PROMPT,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.1, "num_predict": 400}
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{settings.OLLAMA_BASE_URL}/api/generate",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as resp:
                if resp.status != 200:
                    return _fallback_goal_parse(raw_input)
                data = await resp.json()
                raw = data.get("response", "{}").strip()
                if raw.startswith("```"):
                    raw = raw.split("```")[1].lstrip("json").strip()
                return json.loads(raw)
    except Exception as e:
        print(f"GoalParser Ollama error: {e}")
        return _fallback_goal_parse(raw_input)


def _fallback_goal_parse(raw_input: str) -> dict:
    return {
        "title": raw_input[:60].strip(),
        "description": f"Complete: {raw_input}",
        "priority": 3,
        "tags": [],
        "clarity_score": 50,
        "deadline_hint": None
    }


# ── LLM: Task Generator ───────────────────────────────────────────────────

TASK_GENERATOR_PROMPT = """You are Dexa's Task Generator. Given a goal, generate a realistic, actionable set of tasks to achieve it.

Respond ONLY with a valid JSON object — no markdown, no extra text:
{
  "tasks": [
    {
      "title": "<short, action-verb-led title, max 80 chars>",
      "description": "<1 sentence explaining what to do and why>",
      "task_type": "<deep_work|admin|communication|review|creative>",
      "difficulty": <1-10>,
      "estimated_minutes": <realistic integer>,
      "priority": <1-5>,
      "tags": ["tag1"],
      "subtasks": ["subtask 1", "subtask 2"],
      "reasoning": "<1 sentence: why this task is necessary for the goal>"
    }
  ],
  "summary": "<2-3 sentence overview of the plan for the user>"
}

Rules:
- Generate 3–7 tasks. More complex goals need more tasks.
- Order tasks logically (foundational tasks first).
- task_type: coding/design/research/architecture = deep_work, email/meetings = communication, reading/audits = review, filing/admin = admin, writing/ideation = creative
- difficulty: trivial=1-2, simple=3-4, moderate=5-6, hard=7-8, very complex=9-10
- estimated_minutes: be realistic. deep_work tasks are rarely < 30 min. admin tasks rarely > 30 min.
- subtasks: only include if a task naturally breaks into 2-4 distinct steps. Empty list otherwise.
- Avoid vague tasks like "do the thing". Every task must be independently completable."""


async def generate_proposed_tasks(goal_title: str, goal_description: str, tags: List[str] = []) -> dict:
    """TaskGenerator: propose tasks for a goal. Returns raw LLM output dict."""
    context = f"Goal: {goal_title}\nDescription: {goal_description}"
    if tags:
        context += f"\nTags: {', '.join(tags)}"

    payload = {
        "model": settings.OLLAMA_MODEL,
        "prompt": context,
        "system": TASK_GENERATOR_PROMPT,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.3, "num_predict": 1500}
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{settings.OLLAMA_BASE_URL}/api/generate",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=45)
            ) as resp:
                if resp.status != 200:
                    return _fallback_task_generate(goal_title)
                data = await resp.json()
                raw = data.get("response", "{}").strip()
                if raw.startswith("```"):
                    raw = raw.split("```")[1].lstrip("json").strip()
                return json.loads(raw)
    except Exception as e:
        print(f"TaskGenerator Ollama error: {e}")
        return _fallback_task_generate(goal_title)


def _fallback_task_generate(goal_title: str) -> dict:
    return {
        "tasks": [
            {
                "title": f"Research and plan: {goal_title}",
                "description": "Gather information and define concrete next steps.",
                "task_type": "review",
                "difficulty": 4,
                "estimated_minutes": 30,
                "priority": 2,
                "tags": [],
                "subtasks": [],
                "reasoning": "Every goal needs an initial scoping phase."
            },
            {
                "title": f"Execute core work: {goal_title}",
                "description": "Implement the main deliverable for this goal.",
                "task_type": "deep_work",
                "difficulty": 7,
                "estimated_minutes": 90,
                "priority": 1,
                "tags": [],
                "subtasks": [],
                "reasoning": "Core execution task."
            },
            {
                "title": f"Review and finalize: {goal_title}",
                "description": "Review the output, fix issues, and mark goal complete.",
                "task_type": "review",
                "difficulty": 4,
                "estimated_minutes": 30,
                "priority": 3,
                "tags": [],
                "subtasks": [],
                "reasoning": "Quality check before closing the goal."
            }
        ],
        "summary": f"Three-phase plan to achieve: {goal_title}. Start with research, execute the core work, then review and finalize."
    }


# ── DB Helpers ────────────────────────────────────────────────────────────

def _build_proposed_task(raw: dict) -> dict:
    """Normalize a raw LLM task dict into a clean ProposedTask-shaped dict."""
    try:
        task_type = raw.get("task_type", "deep_work")
        valid_types = {t.value for t in TaskType}
        if task_type not in valid_types:
            task_type = "deep_work"

        return {
            "title": str(raw.get("title", "Untitled task"))[:80],
            "description": raw.get("description"),
            "task_type": task_type,
            "difficulty": max(1, min(10, int(raw.get("difficulty", 5)))),
            "estimated_minutes": int(raw.get("estimated_minutes", 45)) if raw.get("estimated_minutes") else None,
            "priority": max(1, min(5, int(raw.get("priority", 3)))),
            "tags": [str(t) for t in raw.get("tags", [])],
            "subtasks": [str(s) for s in raw.get("subtasks", [])],
            "reasoning": raw.get("reasoning"),
        }
    except Exception:
        return {
            "title": str(raw.get("title", "Task"))[:80],
            "description": None,
            "task_type": "deep_work",
            "difficulty": 5,
            "estimated_minutes": 45,
            "priority": 3,
            "tags": [],
            "subtasks": [],
            "reasoning": None,
        }


# ── Main Orchestration: GoalParser → TaskGenerator → PlanPreview ──────────

async def create_plan_preview(
    db,
    user_id: str,
    raw_input: str,
    existing_goal_id: Optional[str] = None
) -> PlanPreview:
    """
    Full pipeline:
      1. GoalParser: parse raw_input → structured goal fields
      2. Save goal to DB (status=active)
      3. TaskGenerator: LLM → proposed tasks
      4. Store plan_proposal doc (status=pending_confirmation, TTL=24h)
      5. Return PlanPreview to caller
    """
    now = datetime.utcnow()

    # ── Step 1: Parse the goal ───────────────────────────────────────────
    if existing_goal_id:
        goal = await db.goals.find_one({"_id": ObjectId(existing_goal_id), "user_id": user_id})
        if not goal:
            raise ValueError(f"Goal {existing_goal_id} not found")
        goal_id = existing_goal_id
        goal_title = goal["title"]
        goal_description = goal.get("description", "")
        goal_tags = goal.get("tags", [])
    else:
        parsed_goal = await parse_goal(raw_input)

        # ── Step 2: Save goal ────────────────────────────────────────────
        deadline = None
        if parsed_goal.get("deadline_hint"):
            try:
                deadline = datetime.fromisoformat(parsed_goal["deadline_hint"])
            except (ValueError, TypeError):
                deadline = None

        goal_doc = {
            "user_id": user_id,
            "title": parsed_goal["title"],
            "description": parsed_goal.get("description"),
            "status": "active",
            "clarity_score": parsed_goal.get("clarity_score", 70),
            "priority": parsed_goal.get("priority", 3),
            "deadline": deadline,
            "task_ids": [],
            "tags": parsed_goal.get("tags", []),
            "created_at": now,
            "updated_at": now
        }
        result = await db.goals.insert_one(goal_doc)
        goal_id = str(result.inserted_id)
        goal_title = goal_doc["title"]
        goal_description = goal_doc.get("description", "")
        goal_tags = goal_doc.get("tags", [])

        await log_event(
            db, user_id, "goal_created", "goal", goal_id,
            {"goal_title": goal_title, "clarity_score": parsed_goal.get("clarity_score", 70)},
            source="system"
        )

    # ── Step 3: Generate proposed tasks ─────────────────────────────────
    llm_output = await generate_proposed_tasks(goal_title, goal_description or "", goal_tags)
    raw_tasks = llm_output.get("tasks", [])
    summary = llm_output.get("summary", f"Plan generated for: {goal_title}")

    proposed_tasks = [_build_proposed_task(t) for t in raw_tasks]

    # ── Step 4: Store plan proposal (TTL 24h) ────────────────────────────
    total_minutes = sum(t["estimated_minutes"] or 0 for t in proposed_tasks)
    total_difficulty = sum(t["difficulty"] for t in proposed_tasks)

    proposal_doc = {
        "user_id": user_id,
        "goal_id": goal_id,
        "goal_title": goal_title,
        "goal_description": goal_description,
        "status": "pending_confirmation",
        "proposed_tasks": proposed_tasks,
        "total_estimated_minutes": total_minutes,
        "total_difficulty_score": total_difficulty,
        "summary": summary,
        "created_at": now,
        "expires_at": now + timedelta(hours=24),  # TTL index auto-deletes this
        "confirmed_at": None,
        "created_task_ids": []
    }
    proposal_result = await db.plan_proposals.insert_one(proposal_doc)
    plan_id = str(proposal_result.inserted_id)

    await log_event(
        db, user_id, "plan_proposed", "plan_proposal", plan_id,
        {"goal_id": goal_id, "goal_title": goal_title, "task_count": len(proposed_tasks)},
        source="system"
    )

    # ── Step 5: Return PlanPreview ───────────────────────────────────────
    return PlanPreview(
        plan_id=plan_id,
        goal_id=goal_id,
        goal_title=goal_title,
        goal_description=goal_description,
        proposed_tasks=[ProposedTask(**t) for t in proposed_tasks],
        total_estimated_minutes=total_minutes,
        total_difficulty_score=total_difficulty,
        summary=summary,
        created_at=now
    )


# ── Confirmation Handler ──────────────────────────────────────────────────

async def confirm_plan(
    db,
    user_id: str,
    plan_id: str,
    action: str,
    edits: Optional[List[dict]] = None,
    rejection_reason: Optional[str] = None
) -> dict:
    """
    Handle user confirmation:

    approve → convert all proposed tasks → status=pending, link to goal
    edit    → apply user edits to proposed tasks, then convert → pending
    reject  → delete proposed tasks (goal stays), log rejection
    """
    proposal = await db.plan_proposals.find_one({
        "_id": ObjectId(plan_id),
        "user_id": user_id
    })
    if not proposal:
        raise ValueError("Plan proposal not found or expired")
    if proposal["status"] != "pending_confirmation":
        raise ValueError(f"Plan already actioned: {proposal['status']}")

    goal_id = proposal["goal_id"]
    proposed_tasks = proposal["proposed_tasks"]
    now = datetime.utcnow()
    created_task_ids = []

    if action == "reject":
        # ── Reject: just mark plan rejected, leave goal intact ──────────
        await db.plan_proposals.update_one(
            {"_id": ObjectId(plan_id)},
            {"$set": {
                "status": "rejected",
                "rejection_reason": rejection_reason,
                "confirmed_at": now
            }}
        )
        await log_event(
            db, user_id, "plan_rejected", "plan_proposal", plan_id,
            {"goal_id": goal_id, "reason": rejection_reason},
            source="user"
        )
        return {
            "action": "rejected",
            "goal_id": goal_id,
            "created_task_ids": [],
            "message": "Plan rejected. Your goal is saved — you can create a new plan anytime."
        }

    if action == "edit" and edits:
        # ── Apply edits to proposed_tasks list before converting ─────────
        for edit in edits:
            idx = edit.get("index")
            changes = edit.get("changes", {})
            if idx is None or not isinstance(idx, int) or idx >= len(proposed_tasks):
                continue
            for field, value in changes.items():
                if value is not None and field in proposed_tasks[idx]:
                    proposed_tasks[idx][field] = value

    # ── approve / edit: convert proposed tasks → pending ─────────────────
    task_docs = []
    for pt in proposed_tasks:
        task_doc = {
            "user_id": user_id,
            "goal_id": goal_id,
            "title": pt["title"],
            "description": pt.get("description"),
            "status": "pending",
            "task_type": pt["task_type"],
            "difficulty": pt["difficulty"],
            "estimated_minutes": pt.get("estimated_minutes"),
            "deadline": None,
            "subtasks": [{"title": s, "completed": False} for s in pt.get("subtasks", [])],
            "scheduled_date": None,
            "completed_at": None,
            "tags": pt.get("tags", []),
            "plan_proposal_id": plan_id,   # trace back to the proposal
            "created_at": now,
            "updated_at": now
        }
        task_docs.append(task_doc)

    if task_docs:
        insert_result = await db.tasks.insert_many(task_docs)
        created_task_ids = [str(oid) for oid in insert_result.inserted_ids]

        # Link tasks back to goal
        await db.goals.update_one(
            {"_id": ObjectId(goal_id)},
            {"$addToSet": {"task_ids": {"$each": created_task_ids}},
             "$set": {"updated_at": now}}
        )

        # Log each task creation
        for tid, task_doc in zip(created_task_ids, task_docs):
            await log_event(
                db, user_id, "task_created", "task", tid,
                {
                    "task_title": task_doc["title"],
                    "difficulty": task_doc["difficulty"],
                    "task_type": task_doc["task_type"],
                    "from_plan": plan_id
                },
                source="system"
            )

    # Mark proposal as approved/edited
    final_status = "edited" if action == "edit" else "approved"
    await db.plan_proposals.update_one(
        {"_id": ObjectId(plan_id)},
        {"$set": {
            "status": final_status,
            "confirmed_at": now,
            "created_task_ids": created_task_ids,
            "proposed_tasks": proposed_tasks  # store final (possibly edited) version
        }}
    )

    event_type = "plan_edited" if action == "edit" else "plan_approved"
    await log_event(
        db, user_id, event_type, "plan_proposal", plan_id,
        {"goal_id": goal_id, "task_count": len(created_task_ids)},
        source="user"
    )

    count = len(created_task_ids)
    verb = "edited and approved" if action == "edit" else "approved"
    return {
        "action": final_status,
        "goal_id": goal_id,
        "created_task_ids": created_task_ids,
        "message": f"Plan {verb}! {count} task{'s' if count != 1 else ''} added to your board."
    }
