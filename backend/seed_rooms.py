import os

from pymongo import MongoClient


DEMO_ROOMS = (
    {"_id": "demo-azur", "name": "Azur", "capacity": 2},
    {"_id": "demo-lilas", "name": "Lilas", "capacity": 4},
    {"_id": "demo-terracotta", "name": "Terracotta", "capacity": 6},
)


def main() -> None:
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017")
    database_name = os.getenv("MONGODB_DB", "easybooking")
    with MongoClient(mongo_uri, serverSelectionTimeoutMS=3000) as client:
        rooms = client[database_name].rooms
        for room in DEMO_ROOMS:
            rooms.update_one({"_id": room["_id"]}, {"$setOnInsert": room}, upsert=True)
    print("Chambres de démonstration disponibles.")


if __name__ == "__main__":
    main()
