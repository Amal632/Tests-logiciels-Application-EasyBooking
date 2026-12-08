import os
import socket
import time
from datetime import datetime, timedelta, timezone
from threading import Thread
from uuid import uuid4

import httpx
import pytest
import uvicorn
from playwright.sync_api import sync_playwright
from pymongo import MongoClient

from backend.main import app
from backend.seed_rooms import DEMO_ROOMS


MONGO_URI = "mongodb://127.0.0.1:27017"


@pytest.fixture
def database(monkeypatch):
    name = f"easybooking_test_{uuid4().hex}"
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
