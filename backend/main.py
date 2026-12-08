import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from .registration import router as registration_router
from .reservations import router as reservations_router
from .rooms import router as rooms_router
from .sessions import router as sessions_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017")
    with MongoClient(mongo_uri, serverSelectionTimeoutMS=3000) as client:
        app.state.mongo_client = client
        yield


app = FastAPI(title="EasyBooking", lifespan=lifespan)
app.include_router(registration_router)
app.include_router(sessions_router)
app.include_router(rooms_router)
app.include_router(reservations_router)

frontend_directory = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/assets", StaticFiles(directory=frontend_directory), name="assets")


@app.get("/", include_in_schema=False)
def frontend() -> FileResponse:
    return FileResponse(frontend_directory / "index.html")


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, error: RequestValidationError) -> JSONResponse:
    # Do not echo submitted data, which may contain a password.
    details = [
        {"loc": item["loc"], "msg": item["msg"], "type": item["type"]}
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details})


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
