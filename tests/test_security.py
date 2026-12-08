from datetime import datetime, timedelta, timezone
from hashlib import sha256

import httpx
from playwright.sync_api import expect
from pwdlib import PasswordHash


COOKIE = "easybooking_session"
EMAIL = "security-a@example.com"
PASSWORD = "Security-Test-123"


def register(client, email=EMAIL):
    response = client.post(
        "/register",
        json={"email": email, "username": "Compte de test", "password": PASSWORD},
    )
    assert response.status_code == 201


def login(client, email=EMAIL):
    response = client.post("/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200
    return client.cookies[COOKIE]


def reserve(client, start):
    return client.post("/reservations", json={"room_id": "demo-azur", "start": start.isoformat()})


def test_s01_rooms_require_session(api):
    assert api.get("/rooms").status_code == 401


def test_s02_anonymous_booking_does_not_write(api, database, future_slot):
    assert reserve(api, future_slot).status_code == 401
    assert database.reservations.count_documents({}) == 0


def test_s03_anonymous_history_contains_no_bookings(api):
    response = api.get("/reservations")

    assert response.status_code == 401
    assert set(response.json()) == {"detail"}


def test_s04_history_is_private_to_the_account(api, base_url, future_slot):
    register(api)
    login(api)
    booking = reserve(api, future_slot)
    assert booking.status_code == 201
    assert api.get("/reservations").json()["upcoming"][0]["id"] == booking.json()["id"]

    with httpx.Client(base_url=base_url, timeout=10, trust_env=False) as other:
        email = "security-b@example.com"
        register(other, email)
        login(other, email)
        response = other.get("/reservations")

    assert response.status_code == 200
    assert response.json() == {"upcoming": [], "past": []}


def test_s05_invalid_logins_have_same_response_and_no_session(api, database):
    register(api)
    unknown = api.post("/login", json={"email": "unknown@example.com", "password": PASSWORD})
    incorrect = api.post("/login", json={"email": EMAIL, "password": "Wrong-Test-123"})

    assert unknown.status_code == incorrect.status_code == 401
    assert unknown.json() == incorrect.json()
    assert "set-cookie" not in unknown.headers
    assert "set-cookie" not in incorrect.headers
    assert database.sessions.count_documents({}) == 0


def test_s06_browser_receives_protected_session_cookie(api, page):
    register(api)
    page.locator("#login-email").fill(EMAIL)
    page.locator("#login-password").fill(PASSWORD)
    with page.expect_response(lambda response: response.url.endswith("/login")) as result:
        page.get_by_role("button", name="Se connecter", exact=True).click()

    assert result.value.status == 200
    header = result.value.header_value("set-cookie")
    assert header is not None
    attributes = {attribute.strip().lower() for attribute in header.split(";")[1:]}
    assert {"httponly", "samesite=lax", "max-age=2592000"} <= attributes
    expect(page.locator("#history")).to_be_visible()
    cookies = [cookie for cookie in page.context.cookies() if cookie["name"] == COOKIE]
    assert len(cookies) == 1
    assert cookies[0]["httpOnly"] is True
    assert cookies[0]["sameSite"] == "Lax"


def test_s07_mongodb_stores_verifiable_argon2id_hash(api, database):
    register(api)
    user = database.users.find_one({"email": EMAIL})

    assert user is not None
    assert "password" not in user
    assert PASSWORD not in repr(user)
    assert user["password_hash"].startswith("$argon2id$")
    assert PasswordHash.recommended().verify(PASSWORD, user["password_hash"])


def test_s08_logout_revokes_the_test_session(api, database):
    register(api)
    token = login(api)
    identifier = sha256(token.encode()).hexdigest()
    assert database.sessions.count_documents({"_id": identifier}) == 1

    assert api.post("/logout").status_code == 204
    assert COOKIE not in api.cookies
    assert database.sessions.count_documents({"_id": identifier}) == 0
    api.cookies.set(COOKIE, token)
    assert api.get("/me").status_code == 401


def test_s09_expired_session_is_rejected_before_ttl_cleanup(api, database):
    register(api)
    token = login(api)
    identifier = sha256(token.encode()).hexdigest()
    # Keep the expired document in this test database until the API checks it.
    database.sessions.drop_index("expires_at_1")
    changed = database.sessions.update_one(
        {"_id": identifier},
        {"$set": {"expires_at": datetime.now(timezone.utc) - timedelta(minutes=1)}},
    )

    assert changed.modified_count == 1
    assert api.get("/me").status_code == 401
    assert database.sessions.count_documents({"_id": identifier}) == 1


def test_s10_validation_does_not_echo_submitted_data(api):
    email = "adresse-invalide"
    response = api.post(
        "/register",
        json={"username": "Compte de test", "email": email, "password": PASSWORD},
    )

    assert response.status_code == 422
    assert PASSWORD not in response.text
    assert email not in response.text
    details = response.json()["detail"]
    assert details
    assert all(set(error) == {"loc", "msg", "type"} for error in details)
