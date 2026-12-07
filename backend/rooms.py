from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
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
