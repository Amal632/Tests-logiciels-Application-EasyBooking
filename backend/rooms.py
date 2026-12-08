from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import AwareDatetime, BaseModel
from pymongo.errors import PyMongoError

from .registration import account_database
from .sessions import current_account


router = APIRouter(dependencies=[Depends(current_account)])


class Room(BaseModel):
    id: str
    name: str
    capacity: int


@router.get("/rooms")
def list_rooms(request: Request) -> list[Room]:
    try:
        rooms = account_database(request).rooms.find(
            {}, {"name": 1, "capacity": 1}
        ).sort([("name", 1), ("_id", 1)])
        return [
            Room(id=str(room["_id"]), name=room["name"], capacity=room["capacity"])
            for room in rooms
        ]
    except PyMongoError as error:
        raise HTTPException(
            status_code=503, detail="La base de données est indisponible."
        ) from error


class Availability(BaseModel):
    available: bool


def slot_start_utc(start: AwareDatetime) -> datetime:
    try:
        start_utc = start.astimezone(timezone.utc)
    except OverflowError as error:
        raise HTTPException(status_code=422, detail="Date de début invalide.") from error
    if start_utc.minute or start_utc.second or start_utc.microsecond:
        raise HTTPException(status_code=422, detail="Le créneau doit commencer à une heure pile.")

    return start_utc


def find_room(database, room_id: str):
    room = database.rooms.find_one({"_id": room_id}, {"name": 1})
    if room is None and ObjectId.is_valid(room_id):
        room = database.rooms.find_one({"_id": ObjectId(room_id)}, {"name": 1})
    if room is None:
        raise HTTPException(status_code=404, detail="Chambre introuvable.")
    return room


@router.get("/rooms/{room_id}/availability")
def room_availability(room_id: str, start: AwareDatetime, request: Request) -> Availability:
    start_utc = slot_start_utc(start)
    database = account_database(request)
    try:
        room = find_room(database, room_id)
        reservation = database.reservations.find_one(
            {"room_id": room["_id"], "start": start_utc}, {"_id": 1}
        )
    except PyMongoError as error:
        raise HTTPException(
            status_code=503, detail="La base de données est indisponible."
        ) from error

    return Availability(available=reservation is None)
