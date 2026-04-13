from enum import Enum
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel


class Category(str, Enum):
    HEALTH = "health"
    WORK = "work"
    PERSONAL = "personal"


class EnergyLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class RecurrenceType(str, Enum):
    NONE = "none"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


class TaskStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    SKIPPED = "skipped"