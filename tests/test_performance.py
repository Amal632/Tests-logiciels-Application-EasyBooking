import json
import math
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import timedelta
from pathlib import Path
from time import perf_counter

import httpx
import pytest

from backend.registration import password_hash


WARMUP = 5
TARGET_EMAIL = "performance-0@example.com"
PASSWORD = "Performance-Test-123"


@dataclass(frozen=True)
class Scenario:
    case: str
    action: str
    count: int
    concurrency: int
    status: int
    p95_limit_ms: int


@dataclass(frozen=True)
class Measurement:
    elapsed_ms: float
    status: int | None
    error: str | None = None


SCENARIOS = (
    Scenario("P01", "health", 50, 1, 200, 150),
    Scenario("P02", "health/db", 50, 5, 200, 350),
    Scenario("P03", "rooms", 50, 1, 200, 350),
    Scenario("P04", "rooms", 100, 10, 200, 900),
    Scenario("P05", "available", 50, 1, 200, 350),
    Scenario("P06", "occupied", 100, 10, 200, 900),
    Scenario("P07", "reservations", 50, 1, 200, 500),
    Scenario("P08", "reservations", 100, 10, 200, 1200),
    Scenario("P09", "register", 30, 4, 201, 2000),
    Scenario("P10", "book", 50, 8, 201, 1200),
)


@pytest.fixture
def performance_data(database, future_slot):
    database.rooms.insert_many([
        {"_id": f"perf-room-{index}", "name": f"Chambre {index}", "capacity": 2}
        for index in range(97)
    ])
    digest = password_hash.hash(PASSWORD)
    accounts = database.users.insert_many([
        {"email": f"performance-{index}@example.com", "username": f"Test {index}", "password_hash": digest}
        for index in range(100)
    ]).inserted_ids

    # The first account has 100 bookings. The others share the remaining 900.
    bookings = []
    for index in range(1000):
        account = accounts[0 if index < 100 else 1 + (index - 100) % 99]
        start = future_slot + timedelta(hours=index)
        bookings.append({
            "room_id": "demo-azur",
            "room_name": "Azur",
            "user_id": account,
            "start": start,
            "end": start + timedelta(hours=1),
        })
    database.reservations.insert_many(bookings)

    return future_slot


def build_request(client, action, index, first_slot):
    if action in ("available", "occupied"):
        room_id = "demo-lilas" if action == "available" else "demo-azur"
        return client.build_request(
            "GET", f"/rooms/{room_id}/availability",
            params={"start": (first_slot + timedelta(hours=index)).isoformat()},
        )
    if action == "register":
        return client.build_request("POST", "/register", json={
            "username": f"Charge {index}", "email": f"new-{index}@example.com", "password": PASSWORD,
        })
    if action == "book":
        return client.build_request("POST", "/reservations", json={
            "room_id": "demo-lilas", "start": (first_slot + timedelta(hours=index)).isoformat(),
        })
    return client.build_request("GET", f"/{action}")


def measure(client, request, action):
    started = perf_counter()
    try:
        response = client.send(request)
    except httpx.RequestError as error:
        return Measurement((perf_counter() - started) * 1000, None, type(error).__name__)
    elapsed_ms = (perf_counter() - started) * 1000

    if response.status_code == 200 and action in ("available", "occupied"):
        if response.json()["available"] is not (action == "available"):
            return Measurement(elapsed_ms, response.status_code, "Disponibilité inattendue")
    return Measurement(elapsed_ms, response.status_code)


def save_report(report):
    output = os.getenv("EASYBOOKING_PERF_REPORT_DIR")
    if output:
        directory = Path(output)
        directory.mkdir(parents=True, exist_ok=True)
        filename = directory / f'{report["scenario"]["case"]}.json'
        filename.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[scenario.case for scenario in SCENARIOS])
def test_performance(api, performance_data, scenario):
    if scenario.action not in ("health", "health/db", "register"):
        login = api.post("/login", json={"email": TARGET_EMAIL, "password": PASSWORD})
        assert login.status_code == 200

    requests = [
        build_request(api, scenario.action, index, performance_data)
        for index in range(WARMUP + scenario.count)
    ]
    warmup = [measure(api, request, scenario.action) for request in requests[:WARMUP]]
    with ThreadPoolExecutor(max_workers=scenario.concurrency) as pool:
        samples = list(pool.map(lambda request: measure(api, request, scenario.action), requests[WARMUP:]))

    ordered = sorted(sample.elapsed_ms for sample in samples)
    p95_ms = ordered[math.ceil(0.95 * len(ordered)) - 1]
    successes = sum(sample.status == scenario.status and sample.error is None for sample in samples)
    timeouts = sum(sample.error in {"ConnectTimeout", "ReadTimeout", "WriteTimeout", "PoolTimeout"} for sample in samples)
    report = {
        "scenario": asdict(scenario),
        "p95_ms": p95_ms,
        "successes": successes,
        "timeouts": timeouts,
        "other_errors": len(samples) - successes - timeouts,
        "warmup": [asdict(sample) for sample in warmup],
        "samples": [asdict(sample) for sample in samples],
    }
    save_report(report)
    print(f"{scenario.case} : {successes}/{scenario.count}, p95 {p95_ms:.1f} ms / {scenario.p95_limit_ms} ms")

    assert all(sample.status == scenario.status and sample.error is None for sample in warmup)
    assert successes == scenario.count
    assert p95_ms <= scenario.p95_limit_ms
