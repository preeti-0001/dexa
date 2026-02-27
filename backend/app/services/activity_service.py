from datetime import datetime
from typing import Optional
from bson import ObjectId


async def log_event(
    db,
    user_id: str,
    event_type: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    payload: Optional[dict] = None,
    source: str = "user"
):
    """Append an immutable event to activity_logs."""
    await db.activity_logs.insert_one({
        "user_id": user_id,
        "event_type": event_type,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "payload": payload or {},
        "timestamp": datetime.utcnow(),
        "source": source
    })
