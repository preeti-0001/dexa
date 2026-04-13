from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Any
from datetime import datetime
from enum import Enum


def PyObjectId(v):
    return str(v)


# ── Enums ──────────────────────────────────────────────────────────────────

class GoalStatus(str, Enum):
    active = "active"
    paused = "paused"
    completed = "completed"
    abandoned = "abandoned"


class TaskStatus(str, Enum):
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"
    skipped = "skipped"
    deferred = "deferred"


class TaskType(str, Enum):
    deep_work = "deep_work"
    admin = "admin"
    communication = "communication"
    review = "review"
    creative = "creative"


class StrategyMode(str, Enum):
    deep_work = "deep_work"
    recovery = "recovery"
    deadline = "deadline"
    maintenance = "maintenance"


class EventType(str, Enum):
    task_created = "task_created"
    task_completed = "task_completed"
    task_skipped = "task_skipped"
    task_deferred = "task_deferred"
    task_updated = "task_updated"
    goal_created = "goal_created"
    goal_updated = "goal_updated"
    goal_completed = "goal_completed"
    energy_update = "energy_update"
    mood_update = "mood_update"
    schedule_generated = "schedule_generated"
    mode_switched = "mode_switched"
    chat_message = "chat_message"
    plan_proposed = "plan_proposed"
    plan_approved = "plan_approved"
    plan_edited = "plan_edited"
    plan_rejected = "plan_rejected"


class PlanStatus(str, Enum):
    pending_confirmation = "pending_confirmation"
    approved = "approved"
    edited = "edited"
    rejected = "rejected"


# ── User ───────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    name: str
    password: str
    timezone: str = "UTC"


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    email: str
    name: str
    timezone: str
    work_hours: dict = {"start": "09:00", "end": "18:00"}
    created_at: datetime


# ── Goal ───────────────────────────────────────────────────────────────────

class GoalCreate(BaseModel):
    title: str
    description: Optional[str] = None
    priority: int = Field(default=3, ge=1, le=5)
    deadline: Optional[datetime] = None
    tags: List[str] = []


class GoalOut(BaseModel):
    id: str
    user_id: str
    title: str
    description: Optional[str]
    status: GoalStatus
    clarity_score: Optional[int]
    priority: int
    deadline: Optional[datetime]
    task_ids: List[str]
    tags: List[str]
    created_at: datetime
    updated_at: datetime


# ── Task ───────────────────────────────────────────────────────────────────

class Subtask(BaseModel):
    title: str
    completed: bool = False


class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    goal_id: Optional[str] = None
    deadline: Optional[datetime] = None
    estimated_minutes: Optional[int] = None
    tags: List[str] = []
    plan_proposal_id: Optional[str] = None   # set by confirm_plan, traces task back to its plan
     

class TaskUpdate(BaseModel):
    status: Optional[TaskStatus] = None
    title: Optional[str] = None
    description: Optional[str] = None
    scheduled_date: Optional[datetime] = None
    subtasks: Optional[List[Subtask]] = None


class TaskOut(BaseModel):
    id: str
    user_id: str
    goal_id: Optional[str]
    title: str
    description: Optional[str]
    status: TaskStatus
    task_type: TaskType
    difficulty: int
    estimated_minutes: Optional[int]
    deadline: Optional[datetime]
    subtasks: List[Subtask]
    scheduled_date: Optional[datetime]
    completed_at: Optional[datetime]
    tags: List[str]
    created_at: datetime
    updated_at: datetime


# ── Plan Preview / Confirmation ────────────────────────────────────────────

class ProposedTask(BaseModel):
    """A single task proposed by the TaskGenerator — not yet saved as pending."""
    title: str
    description: Optional[str] = None
    task_type: TaskType
    difficulty: int = Field(ge=1, le=10)
    estimated_minutes: Optional[int] = None
    priority: int = Field(default=3, ge=1, le=5)
    tags: List[str] = []
    subtasks: List[str] = []          # plain strings at proposal stage
    reasoning: Optional[str] = None   # why this task was proposed


class PlanPreview(BaseModel):
    """The full plan returned to the user for confirmation."""
    plan_id: str                       # stored in plan_proposals collection
    goal_id: str
    goal_title: str
    goal_description: Optional[str]
    proposed_tasks: List[ProposedTask]
    total_estimated_minutes: int
    total_difficulty_score: int
    summary: str                       # human-readable overview from LLM
    created_at: datetime


class TaskEdit(BaseModel):
    """A user edit on a single proposed task during confirmation."""
    title: Optional[str] = None
    description: Optional[str] = None
    task_type: Optional[TaskType] = None
    difficulty: Optional[int] = Field(default=None, ge=1, le=10)
    estimated_minutes: Optional[int] = None
    priority: Optional[int] = Field(default=None, ge=1, le=5)
    tags: Optional[List[str]] = None
    subtasks: Optional[List[str]] = None


class PlanConfirmation(BaseModel):
    """Sent by the user to approve / edit / reject the plan."""
    action: str = Field(..., pattern="^(approve|edit|reject)$")
    # For 'edit': a list of (task_index, edits) pairs. Index matches proposed_tasks order.
    edits: Optional[List[dict]] = None   # [{"index": 0, "changes": TaskEdit}]
    # For 'reject': optional reason
    rejection_reason: Optional[str] = None


class PlanConfirmationOut(BaseModel):
    """Response after the user confirms a plan."""
    action: str
    goal_id: str
    created_task_ids: List[str] = []
    message: str



class TimeBlock(BaseModel):
    start_time: str
    end_time: str
    task_id: Optional[str]
    task_title: str
    block_type: str  # deep_work, admin, break, communication
    status: str = "pending"  # pending, completed, skipped


class ScheduleOut(BaseModel):
    id: str
    user_id: str
    date: datetime
    strategy: StrategyMode
    persona_snapshot: dict
    time_blocks: List[TimeBlock]
    total_load_score: int
    created_at: datetime
    updated_at: datetime


# ── Persona ────────────────────────────────────────────────────────────────

class PersonaState(BaseModel):
    user_id: str
    energy_level: int = Field(default=7, ge=1, le=10)
    mood: str = "focused"
    peak_hours: List[str] = ["09:00-11:00", "14:00-16:00"]
    current_mode: StrategyMode = StrategyMode.maintenance
    updated_at: datetime


class EnergyUpdate(BaseModel):
    energy_level: int = Field(ge=1, le=10)
    mood: Optional[str] = None
    note: Optional[str] = None


# ── Activity Log ───────────────────────────────────────────────────────────

class ActivityLogOut(BaseModel):
    id: str
    user_id: str
    event_type: EventType
    entity_type: Optional[str]
    entity_id: Optional[str]
    payload: Optional[dict]
    timestamp: datetime
    source: str


# ── Chat / NLP ─────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str
    action_taken: Optional[str] = None
    data: Optional[Any] = None


# ── Token ──────────────────────────────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserOut
