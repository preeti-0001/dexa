import asyncio
from app.servicesv2.scheduler_service import RuleEngine
from app.constants.helper_functions import HelperFunctions
from datetime import datetime
from app.db.database import get_database, connect_db

async def tasks():
    await connect_db()
    db = await get_database()
    rules = RuleEngine(db)
    topTasks = await rules.get_top_tasks(user_id="1", now=datetime.now())
    for task in topTasks:
        print(f"- {task['title']} (score: {task['score']:.2f})")

async def main():
    text = input(
        "To start press enter, to get user tasks say 'task', To stop say 'stop'."
    )

    while True:
        user_input = input()

        if user_input:
            if "task" in user_input.lower():
                await tasks()
            elif "stop" in user_input.lower():
                print("Goodbye!")
                break
            else:
                print(f"You said {user_input}")

if __name__ == "__main__":
    asyncio.run(main())