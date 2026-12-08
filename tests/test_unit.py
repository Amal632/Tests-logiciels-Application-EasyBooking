from datetime import datetime, timezone

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from backend.registration import Registration
from backend.rooms import slot_start_utc


@pytest.fixture
def registration_data():
    return {
        "username": "Amal",
        "email": "amal@example.com",
        "password": "password",
    }


def test_u01_normalizes_email(registration_data):
    registration_data["email"] = " Amal@Example.com "

    assert Registration(**registration_data).email == "amal@example.com"


def test_u02_rejects_malformed_email(registration_data):
    registration_data["email"] = "amal.example.com"

    with pytest.raises(ValidationError) as error:
        Registration(**registration_data)

    assert error.value.errors()[0]["loc"] == ("email",)


def test_u03_trims_username(registration_data):
    registration_data["username"] = "  Amal  "

    assert Registration(**registration_data).username == "Amal"


def test_u04_rejects_blank_username(registration_data):
    registration_data["username"] = "   "

    with pytest.raises(ValidationError) as error:
        Registration(**registration_data)

    assert error.value.errors()[0]["loc"] == ("username",)


@pytest.mark.parametrize("length", [
    pytest.param(7, id="U05"),
    pytest.param(129, id="U07"),
])
def test_rejects_password_outside_length_limit(registration_data, length):
    registration_data["password"] = "a" * length

    with pytest.raises(ValidationError) as error:
        Registration(**registration_data)

    assert error.value.errors()[0]["loc"] == ("password",)


def test_u06_accepts_eight_character_password(registration_data):
    assert len(Registration(**registration_data).password.get_secret_value()) == 8


def test_u08_converts_slot_to_utc():
    start = datetime.fromisoformat("2030-07-01T14:00:00+02:00")

    converted = slot_start_utc(start)

    assert converted == datetime(2030, 7, 1, 12, tzinfo=timezone.utc)
    assert converted.tzinfo is timezone.utc


@pytest.mark.parametrize("start", [
    pytest.param("2030-07-01T12:15:00Z", id="U09"),
    pytest.param("2030-07-01T12:00:01Z", id="U10"),
])
def test_rejects_slot_outside_full_hour(start):
    with pytest.raises(HTTPException) as error:
        slot_start_utc(datetime.fromisoformat(start))

    assert error.value.status_code == 422
