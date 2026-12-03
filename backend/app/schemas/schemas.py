from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Any
from datetime import datetime
from enum import Enum
from app.schemas.sub_schemas import Recurrence, TimeConstraints, Dependency, SkipRules, HabitMeta, ScoringMeta
from app.constants.constants import Category, EnergyLevel, TaskStatus


def PyObjectId(v):
    return str(v)



class Task(BaseModel):
    id: str
    user_id: str
    title: str
    description: Optional[str] = None

    category: Category
    priority: int = 3  # 1–5

    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime
    last_completed_at: Optional[datetime] = None

    # ⏱ Duration & chunking
    estimated_duration: int  # in minutes
    min_chunk_duration: int = 30
    breakable: bool = False

    # 🔁 Recurrence
    recurrence: Recurrence = Recurrence()

    # ⏰ Time rules
    time_constraints: TimeConstraints = TimeConstraints()

    # ⚡ Energy
    energy_required: EnergyLevel = EnergyLevel.MEDIUM

    # 🔗 Dependencies
    dependencies: List[Dependency] = []

    # 🚫 Context rules
    skip_rules: SkipRules = SkipRules()

    # 🔁 Habit tracking
    habit: HabitMeta = HabitMeta()

    # 🎯 Goal linkage
    goal_id: Optional[str] = None

    # 📊 ML / scoring logs
    scoring_meta: ScoringMeta = ScoringMeta()

class TaskInstance(BaseModel):
    id: str
    task_id: str
    date: datetime

    status: TaskStatus = TaskStatus.PENDING

    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None

    actual_duration: Optional[int] = None

class TaskSession(BaseModel):
    id: str
    task_instance_id: str

    start_time: datetime
    expected_duration: int  # minutes

    status: str  # "running" | "completed" | "abandoned"

