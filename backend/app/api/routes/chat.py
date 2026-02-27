from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime
from bson import ObjectId
from app.schemas.schemas import ChatMessage, ChatResponse
from app.core.security import get_current_user
from app.db.database import get_database
from app.services.llm_service import parse_intent, score_task
from app.services.activity_service import log_event
from app.services.scheduler_service import generate_daily_schedule

router = APIRouter(prefix="/chat", tags=["chat"])


def fmt_id(doc):
    doc["id"] = str(doc.pop("_id"))
    return doc


@router.post("", response_model=ChatResponse)
async def chat(
    body: ChatMessage,
    current_user=Depends(get_current_user),
    db=Depends(get_database)
):
    user_id = str(current_user["_id"])
    
    # Get persona context
    persona = await db.personas.find_one({"user_id": user_id})
    context = f"Energy: {persona.get('energy_level', 7)}/10, Mood: {persona.get('mood', 'focused')}, Mode: {persona.get('current_mode', 'maintenance')}" if persona else ""
    
    # Parse intent via LLaMA3
    parsed = await parse_intent(body.message, context)
    intent = parsed.get("intent", "general_chat")
    entities = parsed.get("entities", {})
    reply = parsed.get("reply", "I'm here to help!")
    
    # Log the chat message
    await log_event(db, user_id, "chat_message", payload={"message": body.message, "intent": intent})
    
    action_taken = None
    data = None

    # ── Handle each intent ──────────────────────────────────────────────────

    if intent == "create_task":
        title = entities.get("title") or body.message
        scored = await score_task(title, entities.get("description", ""))
        
        now = datetime.utcnow()
        task_doc = {
            "user_id": user_id,
            "goal_id": entities.get("goal_id"),
            "title": title,
            "description": entities.get("description"),
            "status": "pending",
            "task_type": entities.get("task_type") or scored.get("task_type", "deep_work"),
            "difficulty": scored.get("difficulty", 5),
            "estimated_minutes": entities.get("estimated_minutes") or scored.get("estimated_minutes"),
            "deadline": None,
            "subtasks": [],
            "scheduled_date": None,
            "completed_at": None,
            "tags": entities.get("tags", []),
            "created_at": now,
            "updated_at": now
        }
        result = await db.tasks.insert_one(task_doc)
        task_doc["_id"] = result.inserted_id
        
        await log_event(db, user_id, "task_created", "task", str(result.inserted_id),
                        {"task_title": title, "difficulty": task_doc["difficulty"], "task_type": task_doc["task_type"]})
        
        action_taken = "task_created"
        data = fmt_id(task_doc)
        reply = f"✅ Task added: **{title}** (Type: {task_doc['task_type']}, Difficulty: {task_doc['difficulty']}/10)"

    elif intent == "create_goal":
        title = entities.get("title") or body.message
        now = datetime.utcnow()
        goal_doc = {
            "user_id": user_id,
            "title": title,
            "description": entities.get("description"),
            "status": "active",
            "clarity_score": entities.get("clarity_score", 70),
            "priority": entities.get("priority") or 3,
            "deadline": None,
            "task_ids": [],
            "tags": entities.get("tags", []),
            "created_at": now,
            "updated_at": now
        }
        result = await db.goals.insert_one(goal_doc)
        goal_doc["_id"] = result.inserted_id
        
        await log_event(db, user_id, "goal_created", "goal", str(result.inserted_id),
                        {"goal_title": title})
        action_taken = "goal_created"
        data = fmt_id(goal_doc)
        reply = f"🎯 Goal created: **{title}**"

    elif intent == "update_energy":
        energy = entities.get("energy_level", 5)
        mood = entities.get("mood", "neutral")
        
        from app.services.scheduler_service import determine_strategy
        has_deadline = bool(await db.tasks.find_one({
            "user_id": user_id,
            "status": {"$in": ["pending", "in_progress"]},
            "deadline": {"$exists": True, "$ne": None}
        }))
        new_mode = determine_strategy(energy, has_deadline, mood)
        
        await db.personas.update_one(
            {"user_id": user_id},
            {"$set": {"energy_level": energy, "mood": mood, "current_mode": new_mode, "updated_at": datetime.utcnow()}},
            upsert=True
        )
        await log_event(db, user_id, "energy_update", "persona", None,
                        {"energy_level": energy, "mood": mood, "new_mode": new_mode})
        
        action_taken = "energy_updated"
        data = {"energy_level": energy, "mood": mood, "current_mode": new_mode}
        
        mode_labels = {
            "recovery": "🧘 Recovery Mode — light tasks only",
            "deep_work": "🔥 Deep Work Mode — full focus blocks",
            "deadline": "⚡ Deadline Mode — priority focus",
            "maintenance": "⚖️ Maintenance Mode — balanced day"
        }
        reply = f"Energy updated to {energy}/10. {mode_labels.get(new_mode, new_mode)}"

    elif intent == "query_schedule":
        persona = await db.personas.find_one({"user_id": user_id}) or {}
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        
        schedule = await db.schedules.find_one({"user_id": user_id, "date": today})
        if not schedule:
            schedule = await generate_daily_schedule(db, user_id, persona)
            result = await db.schedules.insert_one(schedule)
            schedule["_id"] = result.inserted_id
            await log_event(db, user_id, "schedule_generated", "schedule", str(schedule["_id"]),
                            {"strategy": schedule["strategy"]})
        
        action_taken = "schedule_fetched"
        data = fmt_id(schedule)
        reply = f"📅 Here's your {schedule['strategy'].replace('_', ' ')} day plan!"

    elif intent == "query_tasks":
        tasks = await db.tasks.find(
            {"user_id": user_id, "status": {"$in": ["pending", "in_progress"]}}
        ).sort("created_at", -1).limit(20).to_list(20)
        
        action_taken = "tasks_fetched"
        data = [fmt_id(t) for t in tasks]
        reply = f"📋 You have {len(tasks)} pending task{'s' if len(tasks) != 1 else ''}."

    elif intent == "query_goals":
        goals = await db.goals.find(
            {"user_id": user_id, "status": "active"}
        ).sort("priority", 1).to_list(20)
        
        action_taken = "goals_fetched"
        data = [fmt_id(g) for g in goals]
        reply = f"🎯 You have {len(goals)} active goal{'s' if len(goals) != 1 else ''}."

    elif intent == "complete_task":
        # Try to find task by partial title match
        title_hint = entities.get("title", "")
        task = None
        if title_hint:
            task = await db.tasks.find_one({
                "user_id": user_id,
                "title": {"$regex": title_hint, "$options": "i"},
                "status": {"$ne": "completed"}
            })
        
        if task:
            now = datetime.utcnow()
            await db.tasks.update_one(
                {"_id": task["_id"]},
                {"$set": {"status": "completed", "completed_at": now, "updated_at": now}}
            )
            await log_event(db, user_id, "task_completed", "task", str(task["_id"]),
                            {"task_title": task["title"]})
            action_taken = "task_completed"
            data = {"task_id": str(task["_id"]), "task_title": task["title"]}
            reply = f"✅ Completed: **{task['title']}** — great work!"
        else:
            reply = "I couldn't find that task. Can you be more specific?"

    elif intent == "defer_task":
        title_hint = entities.get("title", "")
        task = None
        if title_hint:
            task = await db.tasks.find_one({
                "user_id": user_id,
                "title": {"$regex": title_hint, "$options": "i"},
                "status": {"$nin": ["completed", "deferred"]}
            })
        
        if task:
            from datetime import timedelta
            tomorrow = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
            await db.tasks.update_one(
                {"_id": task["_id"]},
                {"$set": {"status": "deferred", "scheduled_date": tomorrow, "updated_at": datetime.utcnow()}}
            )
            await log_event(db, user_id, "task_deferred", "task", str(task["_id"]),
                            {"task_title": task["title"]})
            action_taken = "task_deferred"
            data = {"task_id": str(task["_id"]), "task_title": task["title"]}
            reply = f"↩️ Deferred: **{task['title']}** to tomorrow."

    return ChatResponse(reply=reply, action_taken=action_taken, data=data)
