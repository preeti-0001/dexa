from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings

client: AsyncIOMotorClient = None


async def connect_db():
    global client
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB_NAME]
    # Create indexes
    await db.users.create_index("email", unique=True)
    await db.goals.create_index([("user_id", 1), ("status", 1)])
    await db.goals.create_index([("user_id", 1), ("deadline", 1)])
    await db.tasks.create_index([("user_id", 1), ("status", 1)])
    await db.tasks.create_index([("user_id", 1), ("scheduled_date", 1)])
    await db.tasks.create_index("goal_id")
    await db.tasks.create_index([("user_id", 1), ("deadline", 1), ("status", 1)])
    await db.schedules.create_index([("user_id", 1), ("date", 1)], unique=True)
    await db.activity_logs.create_index([("user_id", 1), ("timestamp", -1)])
    await db.activity_logs.create_index([("user_id", 1), ("event_type", 1), ("timestamp", -1)])
    await db.plan_proposals.create_index([("user_id", 1), ("status", 1)])
    await db.plan_proposals.create_index([("user_id", 1), ("created_at", -1)])
    await db.plan_proposals.create_index("expires_at", expireAfterSeconds=0)  # TTL: auto-delete expired proposals
    print("✅ Connected to MongoDB and indexes created")


async def close_db():
    global client
    if client:
        client.close()


async def get_database():
    return client[settings.MONGODB_DB_NAME]
