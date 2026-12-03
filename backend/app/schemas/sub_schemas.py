from pydantic import BaseModel
from app.constants.constants import RecurrenceType
from typing import Optional, List, Any
from datetime import datetime

class Recurrence(BaseModel):
    type: RecurrenceType = RecurrenceType.NONE
    interval: int = 1
    days_of_week: Optional[List[int]] = None  # 1=Mon ... 7=Sun
    end_date: Optional[datetime] = None


class TimeConstraints(BaseModel):
    preferred: Optional[List[str]] = None   # ["morning"]
    allowed: Optional[List[str]] = None     # ["morning", "evening"]
    deadline: Optional[datetime] = None
    flexible: bool = True


class Dependency(BaseModel):
    task_id: str
    required_completion: float = 1.0  # 1.0 = 100%


class SkipRules(BaseModel):
    vacation: bool = False
    period: str = "allowed"  # "allowed" | "light_only" | "skip"
    sickness: str = "skip"


class HabitMeta(BaseModel):
    is_habit: bool = False
    streak: int = 0
    consistency_score: float = 0.0


class ScoringMeta(BaseModel):
    times_shown: int = 0
    times_completed: int = 0
    times_skipped: int = 0
    last_shown: Optional[datetime] = None