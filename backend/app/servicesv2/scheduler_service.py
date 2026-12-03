
from datetime import datetime, timedelta
from app.constants.helper_functions import HelperFunctions

from app.schemas.schemas import Task
from app.db.database import get_database

class RuleEngine:
    def __init__(self, db):
        self.db = db

    
    async def get_top_tasks(self, user_id: str, now: datetime, limit: int = 3):
        tasks = list(self.db.tasks.find({"user_id": user_id}))

        valid_tasks = []

        for task in tasks:
            if not self._is_time_valid(task, now):
                continue

            if not self._dependencies_satisfied(task, user_id):
                continue

            task["score"] = self._score_task(task, now)
            valid_tasks.append(task)

        # Sort by score descending
        valid_tasks.sort(key=lambda x: x["score"], reverse=True)

        return valid_tasks[:limit]
    
    def _is_time_valid(self, task, now: datetime):
        tc = task.get("time_constraints", {})

        # Deadline check
        deadline = tc.get("deadline")
        if deadline:
            deadline = HelperFunctions.parse_date(deadline)
            if now > deadline:
                return False

        # Allowed time check (simple version)
        allowed = tc.get("allowed")
        if allowed:
            current_slot = self._get_time_slot(now)
            if current_slot not in allowed:
                return False

        return True
        
    def _dependencies_satisfied(self, task, user_id):
        dependencies = task.get("dependencies", [])

        for dep in dependencies:
            dep_task_id = dep["task_id"]
            required = dep.get("required_completion", 1.0)

            completed = self.db.task_instances.count_documents({
                "task_id": dep_task_id,
                "user_id": user_id,
                "status": "completed"
            })

            if completed < required:
                return False

        return True
    
    def check_active_sessions(self, user_id):
        now = datetime.utcnow()

        sessions = list(self.db.task_sessions.find({
            "user_id": user_id,
            "status": "running"
        }))

        alerts = []

        for session in sessions:
            start = session["start_time"]
            duration = session["expected_duration"]

            if now >= start + timedelta(minutes=duration):
                alerts.append({
                    "task_instance_id": session["task_instance_id"],
                    "message": "Time box completed. Mark done or switch task."
                })

        return alerts
    def _score_task(self, task, now):
        score = 0

        # Base priority
        score += task.get("priority", 3) * 10

        # Deadline boost
        tc = task.get("time_constraints", {})
        deadline = tc.get("deadline")

        if deadline:
            deadline = HelperFunctions.parse_date(deadline)
            time_left = (deadline - now).total_seconds()

            if time_left > 0:
                score += 1000 / (time_left + 1)

        return score