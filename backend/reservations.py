from datetime import datetime, timedelta, timezone
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import AwareDatetime, BaseModel
from pymongo.errors import DuplicateKeyError, PyMongoError

from .registration import PublicAccount, account_database
from .rooms import find_room, slot_start_utc
from .sessions import current_account


router = APIRouter()
SLOT_DURATION = timedelta(hours=1)


class ReservationRequest(BaseModel):
    room_id: str
    start: AwareDatetime


class Reservation(BaseModel):
    id: str
    room_id: str
    room_name: str
    start: AwareDatetime
    end: AwareDatetime


class ReservationHistory(BaseModel):
    upcoming: list[Reservation]
    past: list[Reservation]


def reservation_details(document) -> Reservation:
    return Reservation(
        id=str(document["_id"]),
        room_id=str(document["room_id"]),
        room_name=document["room_name"],
        start=document["start"].replace(tzinfo=timezone.utc),
        end=document["end"].replace(tzinfo=timezone.utc),
    )


@router.get("/reservations")
def list_my_reservations(
    request: Request,
    account: Annotated[PublicAccount, Depends(current_account)],
) -> ReservationHistory:
    now = datetime.now(timezone.utc)
    history = ReservationHistory(upcoming=[], past=[])
    try:
        reservations = account_database(request).reservations.find(
            {"user_id": ObjectId(account.id)}
        ).sort([("start", 1), ("_id", 1)])
        for document in reservations:
            booking = reservation_details(document)
            if booking.end <= now:
                history.past.append(booking)
            else:
                history.upcoming.append(booking)
    except PyMongoError as error:
        raise HTTPException(status_code=503, detail="La base de données est indisponible.") from error

    history.past.reverse()
    return history


@router.post("/reservations", status_code=status.HTTP_201_CREATED)
def reserve_room(
    selection: ReservationRequest,
    request: Request,
    account: Annotated[PublicAccount, Depends(current_account)],
) -> Reservation:
    start = slot_start_utc(selection.start)
    if start <= datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="Choisis un créneau à venir.")
    try:
        end = start + SLOT_DURATION
    except OverflowError as error:
        raise HTTPException(status_code=422, detail="Date de début invalide.") from error

    database = account_database(request)
    try:
        room = find_room(database, selection.room_id)
        database.reservations.create_index([("room_id", 1), ("start", 1)], unique=True)
        document = {
            "room_id": room["_id"],
            "room_name": room["name"],
            "user_id": ObjectId(account.id),
            "start": start,
            "end": end,
        }
        document["_id"] = database.reservations.insert_one(document).inserted_id
    except DuplicateKeyError as error:
        raise HTTPException(status_code=409, detail="Ce créneau est déjà réservé.") from error
    except PyMongoError as error:
        raise HTTPException(status_code=503, detail="La base de données est indisponible.") from error

    return reservation_details(document)
