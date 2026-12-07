import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from pymongo import MongoClient
from pymongo.errors import PyMongoError


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017")
    with MongoClient(mongo_uri, serverSelectionTimeoutMS=3000) as client:
        app.state.mongo_client = client
        yield


app = FastAPI(title="EasyBooking", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
def database_health(request: Request) -> dict[str, str]:
    try:
        request.app.state.mongo_client.admin.command("ping")
    except PyMongoError as error:
        raise HTTPException(
            status_code=503, detail="MongoDB is unavailable"
        ) from error

    return {"status": "ok"}
