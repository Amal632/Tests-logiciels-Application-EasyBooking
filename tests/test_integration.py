import os
import socket
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier, Thread
from uuid import uuid4

import httpx
import pytest
import uvicorn
from bson import ObjectId
from playwright.sync_api import expect, sync_playwright
from pymongo import MongoClient

from backend.main import app
from backend.seed_rooms import DEMO_ROOMS


MONGO_URI = "mongodb://127.0.0.1:27017"
PASSWORD = "Booking-Test-123"
ROOM_ID = "demo-azur"


@pytest.fixture
def database(monkeypatch):
    name = f"easybooking_test_integration_{uuid4().hex}"
    monkeypatch.setenv("MONGODB_URI", MONGO_URI)
    monkeypatch.setenv("MONGODB_DB", name)
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "0")
    with MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000) as mongo:
        mongo.admin.command("ping")
        database = mongo[name]
        try:
            database.rooms.insert_many([dict(room) for room in DEMO_ROOMS])
            yield database
        finally:
            mongo.drop_database(name)


@pytest.fixture
def base_url(database):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(
            uvicorn.Config(app, log_level="warning", timeout_graceful_shutdown=3)
        )
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started and thread.is_alive() and time.monotonic() < deadline:
                time.sleep(0.02)
            assert server.started, "Le serveur de test n'a pas démarré."
            yield f"http://127.0.0.1:{port}"
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            assert not thread.is_alive(), "Le serveur de test ne s'est pas arrêté."


@pytest.fixture
def api(base_url):
    with httpx.Client(base_url=base_url, timeout=10, trust_env=False) as client:
        yield client


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        channel = os.getenv("EASYBOOKING_BROWSER_CHANNEL", "chrome")
        with playwright.chromium.launch(channel=channel) as instance:
            yield instance


@pytest.fixture
def page(browser, base_url):
    context = browser.new_context(base_url=base_url, timezone_id="UTC")
    try:
        page = context.new_page()
        page.goto("/")
        yield page
    finally:
        context.close()


@pytest.fixture
def future_slot():
    return datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) + timedelta(days=2)


def credentials(email):
    return {"email": email, "password": PASSWORD}


def register(client, email):
    response = client.post("/register", json={**credentials(email), "username": "Compte test"})
    assert response.status_code == 201, response.text
    return response.json()


def sign_in(client, email="a@example.com"):
    profile = register(client, email)
    response = client.post("/login", json=credentials(email))
    assert response.status_code == 200, response.text
    return profile


def booking(start, room_id=ROOM_ID):
    return {"room_id": room_id, "start": start.isoformat()}


def ui_sign_in(page):
    page.locator("#login-email").fill("a@example.com")
    page.locator("#login-password").fill(PASSWORD)
    page.get_by_role("button", name="Se connecter", exact=True).click()
    expect(page.locator("#account-email")).to_have_text("a@example.com")


def test_i01_health_and_mongodb(api):
    for path in ("/health", "/health/db"):
        response = api.get(path)
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


def test_i02_registration_form(page, database):
    page.get_by_role("button", name="Créer un compte", exact=True).click()
    page.locator("#register-username").fill("Compte test")
    page.locator("#register-email").fill("a@example.com")
    page.locator("#register-password").fill(PASSWORD)
    with page.expect_response(lambda response: response.url.endswith("/register")) as result:
        page.get_by_role("button", name="Créer mon compte").click()
    assert result.value.status == 201
    expect(page.locator("#feedback")).to_contain_text("Ton compte a été créé")
    assert database.users.count_documents({"email": "a@example.com"}) == 1


def test_i03_duplicate_email_ignores_case(api, database):
    register(api, "a@example.com")
    response = api.post("/register", json={**credentials("A@EXAMPLE.COM"), "username": "Doublon"})
    assert response.status_code == 409
    assert database.users.count_documents({}) == 1


def test_i04_session_survives_reload(api, page):
    register(api, "a@example.com")
    ui_sign_in(page)
    expect(page.locator("#history")).to_be_visible()
    page.reload()
    expect(page.locator("#account-email")).to_be_visible()
    expect(page.locator("#account-email")).to_have_text("a@example.com")
    expect(page.locator("#history")).to_be_visible()


def test_i05_demo_rooms_are_displayed(api, page):
    register(api, "a@example.com")
    ui_sign_in(page)
    cards = page.locator("#rooms li")
    expect(cards).to_have_count(3)
    for position, room in enumerate(DEMO_ROOMS):
        expect(cards.nth(position).locator("strong")).to_have_text(room["name"])
        expect(cards.nth(position).locator("span")).to_have_text(f'{room["capacity"]} personnes')


def test_i06_booking_updates_history_and_availability(api, page, future_slot):
    register(api, "a@example.com")
    ui_sign_in(page)
    page.get_by_role("button", name="Choisir Azur").click()
    page.locator("#booking-date").fill(future_slot.date().isoformat())
    page.locator("#booking-hour").select_option(f"{future_slot.hour:02}")
    verify = page.get_by_role("button", name="Vérifier la disponibilité")
    verify.click()
    expect(page.locator("#slot-status")).to_contain_text("Créneau libre")
    page.get_by_role("button", name="Confirmer la réservation").click()
    expect(page.locator("#slot-status")).to_have_text("Réservation confirmée.")
    expect(page.locator("#upcoming")).to_contain_text("Azur")
    verify.click()
    expect(page.locator("#slot-status")).to_contain_text("déjà réservé")


def test_i07_only_one_concurrent_booking_succeeds(api, base_url, database, future_slot):
    sign_in(api)
    with httpx.Client(base_url=base_url, timeout=10, trust_env=False) as other:
        sign_in(other, "b@example.com")
        barrier = Barrier(2, timeout=5)

        def reserve(client):
            barrier.wait()
            return client.post("/reservations", json=booking(future_slot)).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = sorted(pool.map(reserve, (api, other)))

    assert statuses == [201, 409]
    assert database.reservations.count_documents({"room_id": ROOM_ID, "start": future_slot}) == 1


def test_i08_consecutive_slots_can_be_booked(api, future_slot):
    sign_in(api)
    for offset in (0, 1):
        start = future_slot + timedelta(hours=offset)
        response = api.post("/reservations", json=booking(start))
        assert response.status_code == 201, response.text


def test_i09_history_classifies_and_sorts_bookings(api, database):
    user = sign_in(api)
    now = datetime.now(timezone.utc)
    offsets = (120, -180, 60, -120, -30)
    starts = {offset: now + timedelta(minutes=offset) for offset in offsets}
    documents = [
        {
            "room_id": ROOM_ID,
            "room_name": "Azur",
            "user_id": ObjectId(user["id"]),
            "start": starts[offset],
            "end": starts[offset] + timedelta(hours=1),
        }
        for offset in offsets
    ]
    inserted = database.reservations.insert_many(documents)
    ids = {offset: str(identifier) for offset, identifier in zip(offsets, inserted.inserted_ids)}

    response = api.get("/reservations")
    assert response.status_code == 200
    history = response.json()
    assert [item["id"] for item in history["past"]] == [ids[-120], ids[-180]]
    assert [item["id"] for item in history["upcoming"]] == [ids[-30], ids[60], ids[120]]


def test_i10_invalid_bookings_do_not_write(api, database, future_slot):
    sign_in(api)
    past_slot = future_slot - timedelta(days=3)
    invalid_requests = (
        (booking(past_slot), 422),
        (booking(future_slot, "unknown"), 404),
    )
    for selection, expected_status in invalid_requests:
        response = api.post("/reservations", json=selection)
        assert response.status_code == expected_status, response.text

    assert database.reservations.count_documents({}) == 0
