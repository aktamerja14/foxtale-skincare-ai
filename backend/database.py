from motor.motor_asyncio import AsyncIOMotorClient

from backend.config import settings

client = AsyncIOMotorClient(settings.MONGODB_URL)
db = client[settings.DB_NAME]

users_collection = db["users"]
chat_history_collection = db["chat_history"]


async def ensure_indexes() -> None:
    await users_collection.create_index("email", unique=True)
