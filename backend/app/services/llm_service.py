import aiohttp
import json
from typing import Optional
from app.core.config import settings


SYSTEM_PROMPT = """You are Dexa's intent parser. Your job is to analyze user messages and extract structured intent.

Always respond with a valid JSON object (no markdown, no extra text) with this structure:
{
  "intent": "<one of: create_task, create_goal, update_energy, query_schedule, query_tasks, query_goals, complete_task, defer_task, general_chat>",
  "entities": {
    "title": "<extracted title if applicable>",
    "description": "<description if mentioned>",
    "deadline": "<ISO date string if mentioned, else null>",
    "priority": <1-5 integer if mentioned, else null>,
    "energy_level": <1-10 integer if energy mentioned, else null>,
    "mood": "<mood word if mentioned: focused/tired/stressed/motivated/neutral, else null>",
    "task_type": "<deep_work/admin/communication/review/creative if inferable, else null>",
    "estimated_minutes": <number if duration mentioned, else null>,
    "tags": ["tag1", "tag2"],
    "task_id": "<task id if referencing specific task, else null>"
  },
  "reply": "<friendly, concise Dexa response to user in first person>",
  "confidence": <0.0-1.0>
}

Rules:
- "I'm tired" / "exhausted" / "drained" → intent: update_energy, energy_level: 2-3
- "I'm energized" / "feeling great" → intent: update_energy, energy_level: 8-9
- "Add [X] task" / "Create task [X]" → intent: create_task
- "New goal: [X]" / "I want to [X]" (long-term) → intent: create_goal
- "What should I do today?" / "show my schedule" → intent: query_schedule
- "Show tasks" / "what tasks do I have" → intent: query_tasks
- "Done with [X]" / "completed [X]" / "finished [X]" → intent: complete_task
- "Defer [X]" / "push [X] to tomorrow" → intent: defer_task
- Difficulty inference: deep work / research / coding = 7-9, admin / email = 2-4, review = 4-6
- Task type inference: coding/design/writing = deep_work, email/meeting = communication, reading = review
"""


async def parse_intent(message: str, context: Optional[str] = None) -> dict:
    """Send message to LLaMA3 via Ollama and parse the response."""
    
    prompt = message
    if context:
        prompt = f"Context: {context}\n\nUser message: {message}"

    payload = {
        "model": settings.OLLAMA_MODEL,
        "prompt": prompt,
        "system": SYSTEM_PROMPT,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.1,
            "num_predict": 512,
        }
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{settings.OLLAMA_BASE_URL}/api/generate",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as resp:
                if resp.status != 200:
                    return _fallback_parse(message)
                
                data = await resp.json()
                raw = data.get("response", "{}")
                
                # Clean up potential markdown wrapping
                raw = raw.strip()
                if raw.startswith("```"):
                    raw = raw.split("```")[1]
                    if raw.startswith("json"):
                        raw = raw[4:]
                
                parsed = json.loads(raw)
                return parsed

    except Exception as e:
        print(f"Ollama error: {e}")
        return _fallback_parse(message)


def _fallback_parse(message: str) -> dict:
    """Rule-based fallback if Ollama is unavailable."""
    msg_lower = message.lower()
    
    # Energy signals
    if any(w in msg_lower for w in ["tired", "exhausted", "drained", "sleepy", "fatigued"]):
        return {
            "intent": "update_energy",
            "entities": {"energy_level": 3, "mood": "tired"},
            "reply": "Got it, switching to recovery mode. I'll give you a lighter plan.",
            "confidence": 0.85
        }
    if any(w in msg_lower for w in ["energized", "great", "amazing", "motivated", "pumped"]):
        return {
            "intent": "update_energy",
            "entities": {"energy_level": 9, "mood": "motivated"},
            "reply": "Love the energy! Deep work mode activated.",
            "confidence": 0.85
        }
    
    # Task creation
    if any(w in msg_lower for w in ["add task", "create task", "new task", "add a task"]):
        title = message
        for prefix in ["add task", "create task", "new task", "add a task", "add"]:
            title = title.lower().replace(prefix, "").strip()
        return {
            "intent": "create_task",
            "entities": {"title": title.title() if title else "New Task", "task_type": "deep_work"},
            "reply": f"Adding task: {title.title()}",
            "confidence": 0.8
        }
    
    # Schedule query
    if any(w in msg_lower for w in ["schedule", "today", "what should i do", "plan"]):
        return {
            "intent": "query_schedule",
            "entities": {},
            "reply": "Here's your schedule for today.",
            "confidence": 0.9
        }
    
    # Task query
    if any(w in msg_lower for w in ["tasks", "show tasks", "my tasks", "pending"]):
        return {
            "intent": "query_tasks",
            "entities": {},
            "reply": "Here are your tasks.",
            "confidence": 0.9
        }
    
    return {
        "intent": "general_chat",
        "entities": {},
        "reply": "I'm here to help! You can add tasks, check your schedule, or tell me how you're feeling.",
        "confidence": 0.5
    }


async def score_task(title: str, description: str = "") -> dict:
    """Use LLaMA3 to score a task's difficulty and type."""
    
    payload = {
        "model": settings.OLLAMA_MODEL,
        "prompt": f"Task: {title}\nDescription: {description}",
        "system": """You are a task analyzer. Respond with JSON only:
{
  "difficulty": <1-10, where 1=trivial, 10=extremely complex>,
  "task_type": "<deep_work|admin|communication|review|creative>",
  "estimated_minutes": <realistic estimate in minutes>,
  "clarity_score": <0-100, how well-defined this task is>
}

Guidelines:
- Coding/research/design/architecture = deep_work, difficulty 6-9
- Email/meetings/scheduling = communication, difficulty 2-4  
- Documentation/reading = review, difficulty 3-5
- Admin/expense/filing = admin, difficulty 1-3
- Writing/brainstorming = creative, difficulty 5-8""",
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.1, "num_predict": 256}
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{settings.OLLAMA_BASE_URL}/api/generate",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=20)
            ) as resp:
                if resp.status != 200:
                    return _fallback_score(title)
                data = await resp.json()
                return json.loads(data.get("response", "{}"))
    except:
        return _fallback_score(title)


def _fallback_score(title: str) -> dict:
    title_lower = title.lower()
    if any(w in title_lower for w in ["code", "implement", "build", "design", "research", "develop"]):
        return {"difficulty": 7, "task_type": "deep_work", "estimated_minutes": 90, "clarity_score": 70}
    if any(w in title_lower for w in ["email", "meeting", "call", "reply", "message"]):
        return {"difficulty": 3, "task_type": "communication", "estimated_minutes": 20, "clarity_score": 85}
    if any(w in title_lower for w in ["review", "read", "check", "look"]):
        return {"difficulty": 4, "task_type": "review", "estimated_minutes": 30, "clarity_score": 75}
    return {"difficulty": 5, "task_type": "deep_work", "estimated_minutes": 45, "clarity_score": 65}
