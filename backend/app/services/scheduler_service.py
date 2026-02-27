from datetime import datetime, timedelta
from typing import List, Optional
from bson import ObjectId
from app.schemas.schemas import StrategyMode, TimeBlock


def determine_strategy(energy_level: int, has_deadline_task: bool, mood: str) -> StrategyMode:
    """Execution Engine: Strategy Selector logic."""
    if has_deadline_task:
        return StrategyMode.deadline
    if energy_level <= 4 or mood in ["tired", "exhausted", "drained"]:
        return StrategyMode.recovery
    if energy_level >= 8 and mood in ["focused", "motivated", "energized"]:
        return StrategyMode.deep_work
    return StrategyMode.maintenance


def calculate_load_score(tasks: List[dict]) -> int:
    """Sum difficulty scores for load balancing."""
    return sum(t.get("difficulty", 5) for t in tasks)


def filter_tasks_by_strategy(tasks: List[dict], strategy: StrategyMode) -> List[dict]:
    """Execution Engine: Constraint Solver - filter and sort tasks by strategy."""
    pending = [t for t in tasks if t.get("status") in ["pending", "in_progress"]]
    
    if strategy == StrategyMode.recovery:
        # Light tasks only (difficulty <= 5), prefer communication and admin
        filtered = [t for t in pending if t.get("difficulty", 5) <= 5]
        filtered.sort(key=lambda t: t.get("difficulty", 5))
        return filtered[:5]  # Max 5 tasks in recovery
    
    elif strategy == StrategyMode.deadline:
        # Deadline tasks first, then by priority
        deadline_tasks = [t for t in pending if t.get("deadline")]
        other_tasks = [t for t in pending if not t.get("deadline")]
        deadline_tasks.sort(key=lambda t: t.get("deadline") or datetime.max)
        return (deadline_tasks + other_tasks)[:6]
    
    elif strategy == StrategyMode.deep_work:
        # Prioritize high-difficulty deep_work tasks
        deep = [t for t in pending if t.get("task_type") == "deep_work"]
        other = [t for t in pending if t.get("task_type") != "deep_work"]
        deep.sort(key=lambda t: -t.get("difficulty", 5))
        other.sort(key=lambda t: t.get("difficulty", 5))
        return (deep + other)[:7]
    
    else:  # maintenance
        # Balanced mix
        pending.sort(key=lambda t: (t.get("difficulty", 5) < 3, -t.get("difficulty", 5)))
        return pending[:6]


def build_time_blocks(tasks: List[dict], strategy: StrategyMode, work_start: str = "09:00") -> List[TimeBlock]:
    """Execution Engine: Scheduler - build time blocks with load balancing."""
    blocks = []
    
    # Parse start time
    h, m = map(int, work_start.split(":"))
    current = datetime.today().replace(hour=h, minute=m, second=0, microsecond=0)
    
    # Strategy-specific block durations
    if strategy == StrategyMode.deep_work:
        deep_duration = 90
        break_duration = 15
        shallow_duration = 30
    elif strategy == StrategyMode.recovery:
        deep_duration = 45
        break_duration = 20
        shallow_duration = 25
    elif strategy == StrategyMode.deadline:
        deep_duration = 60
        break_duration = 10
        shallow_duration = 30
    else:  # maintenance
        deep_duration = 60
        break_duration = 15
        shallow_duration = 30

    task_count = 0
    for task in tasks:
        if task_count > 0 and task_count % 2 == 0:
            # Insert break after every 2 tasks
            break_end = current + timedelta(minutes=break_duration)
            blocks.append(TimeBlock(
                start_time=current.strftime("%H:%M"),
                end_time=break_end.strftime("%H:%M"),
                task_id=None,
                task_title="Break",
                block_type="break",
                status="pending"
            ))
            current = break_end

        task_type = task.get("task_type", "deep_work")
        est = task.get("estimated_minutes")
        
        if est:
            duration = est
        elif task_type == "deep_work":
            duration = deep_duration
        elif task_type in ["communication", "admin"]:
            duration = shallow_duration
        else:
            duration = 45

        end = current + timedelta(minutes=duration)
        blocks.append(TimeBlock(
            start_time=current.strftime("%H:%M"),
            end_time=end.strftime("%H:%M"),
            task_id=str(task["_id"]),
            task_title=task.get("title", "Task"),
            block_type=task_type,
            status="pending"
        ))
        current = end
        task_count += 1

    return blocks


async def generate_daily_schedule(db, user_id: str, persona: dict) -> dict:
    """Full schedule generation pipeline."""
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # Check for deadline tasks
    tomorrow = today + timedelta(days=2)
    deadline_task = await db.tasks.find_one({
        "user_id": user_id,
        "status": {"$in": ["pending", "in_progress"]},
        "deadline": {"$lte": tomorrow}
    })
    
    energy = persona.get("energy_level", 7)
    mood = persona.get("mood", "focused")
    strategy = determine_strategy(energy, bool(deadline_task), mood)
    
    # Get all pending tasks
    tasks = await db.tasks.find({
        "user_id": user_id,
        "status": {"$in": ["pending", "in_progress"]}
    }).to_list(50)
    
    # Filter by strategy
    selected_tasks = filter_tasks_by_strategy(tasks, strategy)
    
    # Build time blocks
    work_start = persona.get("work_hours", {}).get("start", "09:00")
    time_blocks = build_time_blocks(selected_tasks, strategy, work_start)
    
    # Load score
    load_score = calculate_load_score(selected_tasks)
    
    # Persona snapshot
    persona_snapshot = {
        "energy_level": energy,
        "mood": mood,
        "peak_hours": persona.get("peak_hours", ["09:00-11:00", "14:00-16:00"])
    }
    
    return {
        "user_id": user_id,
        "date": today,
        "strategy": strategy,
        "persona_snapshot": persona_snapshot,
        "time_blocks": [b.model_dump() for b in time_blocks],
        "total_load_score": load_score,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
