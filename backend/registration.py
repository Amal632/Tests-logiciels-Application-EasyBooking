import os
from typing import Annotated

from email_validator import EmailNotValidError, validate_email
from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, SecretStr, StringConstraints, field_validator
from pwdlib import PasswordHash
from pymongo.errors import DuplicateKeyError, PyMongoError


router = APIRouter()
password_hash = PasswordHash.recommended()


class Registration(BaseModel):
    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    email: Annotated[str, StringConstraints(strip_whitespace=True, max_length=254)]
    password: SecretStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        try:
            return validate_email(value, check_deliverability=False).normalized.casefold()
        except EmailNotValidError:
            raise ValueError("Saisis une adresse e-mail valide.") from None

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: SecretStr) -> SecretStr:
        if not 8 <= len(value.get_secret_value()) <= 128:
            raise ValueError("Le mot de passe doit contenir entre 8 et 128 caractères.")
        return value


class CreatedAccount(BaseModel):
    id: str
    username: str
    email: str


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(account: Registration, request: Request) -> CreatedAccount:
    db_name = os.getenv("MONGODB_DB", "easybooking")
    users = request.app.state.mongo_client[db_name]["users"]
    try:
        users.create_index("email", unique=True)
        result = users.insert_one({
            "username": account.username,
            "email": account.email,
            "password_hash": password_hash.hash(account.password.get_secret_value()),
        })
    except DuplicateKeyError as error:
        raise HTTPException(status_code=409, detail="Cette adresse e-mail est déjà utilisée.") from error
    except PyMongoError as error:
        raise HTTPException(status_code=503, detail="La base de données est indisponible.") from error

    return CreatedAccount(id=str(result.inserted_id), username=account.username, email=account.email)
