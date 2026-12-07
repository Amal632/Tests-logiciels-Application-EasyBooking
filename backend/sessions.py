import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, Request, Response
from pymongo.errors import PyMongoError

from .registration import Credentials, PublicAccount, account_database, password_hash


router = APIRouter()
COOKIE_NAME = "easybooking_session"
SESSION_LIFETIME = timedelta(days=30)
DUMMY_PASSWORD_HASH = password_hash.hash(secrets.token_urlsafe(32))


def session_key(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def cookie_is_secure() -> bool:
    return os.getenv("SESSION_COOKIE_SECURE", "0") == "1"


@router.post("/login")
def login(credentials: Credentials, request: Request, response: Response) -> PublicAccount:
    password = credentials.password.get_secret_value()
    invalid_credentials = HTTPException(status_code=401, detail="E-mail ou mot de passe incorrect.")
    if not 8 <= len(password) <= 128:
        raise invalid_credentials

    database = account_database(request)
    try:
        user = database.users.find_one({"email": credentials.email})
        stored_hash = user["password_hash"] if user else DUMMY_PASSWORD_HASH
        if not password_hash.verify(password, stored_hash) or user is None:
            raise invalid_credentials

        token = secrets.token_urlsafe(32)
        database.sessions.create_index("expires_at", expireAfterSeconds=0)
        old_token = request.cookies.get(COOKIE_NAME)
        if old_token:
            database.sessions.delete_one({"_id": session_key(old_token)})
        database.sessions.insert_one({
            "_id": session_key(token),
            "user_id": user["_id"],
            "expires_at": datetime.now(timezone.utc) + SESSION_LIFETIME,
        })
    except PyMongoError as error:
        raise HTTPException(status_code=503, detail="La base de données est indisponible.") from error

    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(SESSION_LIFETIME.total_seconds()),
        httponly=True,
        secure=cookie_is_secure(),
        samesite="lax",
    )
    return PublicAccount(id=str(user["_id"]), username=user["username"], email=user["email"])


@router.get("/me")
def current_account(request: Request) -> PublicAccount:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=401, detail="Connecte-toi pour continuer.")

    database = account_database(request)
    try:
        session = database.sessions.find_one({
            "_id": session_key(token),
            "expires_at": {"$gt": datetime.now(timezone.utc)},
        })
        user = database.users.find_one({"_id": session["user_id"]}) if session else None
    except PyMongoError as error:
        raise HTTPException(status_code=503, detail="La base de données est indisponible.") from error

    if user is None:
        raise HTTPException(status_code=401, detail="Connecte-toi pour continuer.")
    return PublicAccount(id=str(user["_id"]), username=user["username"], email=user["email"])


@router.post("/logout", status_code=204)
def logout(request: Request) -> Response:
    token = request.cookies.get(COOKIE_NAME)
    if token:
        try:
            account_database(request).sessions.delete_one({"_id": session_key(token)})
        except PyMongoError as error:
            raise HTTPException(status_code=503, detail="La base de données est indisponible.") from error

    response = Response(status_code=204)
    response.delete_cookie(COOKIE_NAME, httponly=True, secure=cookie_is_secure(), samesite="lax")
    return response
