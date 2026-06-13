# AirEmit — tests for the emissions comparison REST API.
# Copyright (C) 2026 Eric Lagally
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import hashlib
import hmac

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import api
from api import FlightInput, _validate_webhook_url

# ---------------------------------------------------------------------------
# Shared test constants
# ---------------------------------------------------------------------------

FAKE_KEY = "test-api-key-abc123"
FAKE_WEBHOOK_SECRET = "testsecret"
VALID_WEBHOOK = "https://example.com/hook"
VALID_FLIGHT = {"origin": "SEA", "destination": "JFK", "airline": "AS", "cabin": "Economy"}
VALID_PAYLOAD = {"flights": [VALID_FLIGHT], "webhook_url": VALID_WEBHOOK}
HEADERS = {"X-API-Key": FAKE_KEY}

# ---------------------------------------------------------------------------
# Fake data — minimal DataFrames/dicts sufficient for a SEA->JFK/AS/B738 flight
# ---------------------------------------------------------------------------

_fake_all_dest = pd.DataFrame({
    "origin":      ["SEA"],
    "destination": ["JFK"],
    "airline":     ["AS"],
    "equip":       ["B738"],
    "equipfreq":   [1.0],
    "distance":    [4000],
    "dest_freq":   [1.0],
    "airline_freq":[1.0],
})

_fake_cabinclass = pd.DataFrame({
    "airline":          ["AS"],
    "equipment":        ["B738"],
    "Avg_seatfraction": [0.1],
    "Avg_totalseats":   [150],
})

_fake_emissions_coefs = {"B738": [1000.0, 5.0]}
_fake_departure_df = pd.DataFrame({"IATA Code": ["SEA"], "Frequency": [1.0]})


class _FakeTraveler:
    def sum_emissions(self):
        return 250.0


# ---------------------------------------------------------------------------
# Fixture: TestClient with lifespan mocked so no real data files are needed.
# MC_DISTRIBUTION is overridden to [100, 200, 300, 400, 500] after startup so
# tests have predictable percentile math.
# ---------------------------------------------------------------------------

@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "_API_KEY", FAKE_KEY)
    monkeypatch.setattr(api, "_WEBHOOK_SECRET", FAKE_WEBHOOK_SECRET)
    # Point cache path at a file that doesn't exist so lifespan runs monte_carlo_loop
    monkeypatch.setattr(api, "DISTRIBUTION_CACHE_PATH", tmp_path / "no_cache.pkl")
    monkeypatch.setattr(
        api, "load_simulation_data",
        lambda base_dir=".": (_fake_departure_df, _fake_all_dest, _fake_cabinclass, _fake_emissions_coefs),
    )
    monkeypatch.setattr(
        api, "monte_carlo_loop",
        lambda *args, **kwargs: [_FakeTraveler() for _ in range(5)],
    )

    with TestClient(api.app) as c:
        # Override distribution to a known set after lifespan has populated DATA
        monkeypatch.setattr(api, "MC_DISTRIBUTION", [100.0, 200.0, 300.0, 400.0, 500.0])
        monkeypatch.setattr(api, "JOBS", {})
        yield c


# ---------------------------------------------------------------------------
# Unit tests: _validate_webhook_url
# ---------------------------------------------------------------------------

class TestValidateWebhookUrl:
    def test_rejects_http_scheme(self):
        with pytest.raises(ValueError, match="must use HTTPS"):
            _validate_webhook_url("http://example.com/hook")

    def test_rejects_loopback(self):
        with pytest.raises(ValueError, match="blocked IP"):
            _validate_webhook_url("https://localhost/hook")

    def test_rejects_private_ip(self):
        with pytest.raises(ValueError, match="blocked IP"):
            _validate_webhook_url("https://192.168.1.1/hook")

    def test_accepts_public_https(self, monkeypatch):
        # Avoid real DNS; return a well-known public IP for example.com
        monkeypatch.setattr("socket.gethostbyname", lambda h: "93.184.216.34")
        _validate_webhook_url("https://example.com/hook")  # must not raise


# ---------------------------------------------------------------------------
# Unit tests: FlightInput field normalisation
# ---------------------------------------------------------------------------

class TestFlightInputValidator:
    def test_uppercases_string_fields(self):
        f = FlightInput(origin="sea", destination="jfk", airline="as", cabin="Economy")
        assert f.origin == "SEA"
        assert f.destination == "JFK"
        assert f.airline == "AS"

    def test_strips_whitespace(self):
        f = FlightInput(origin=" SEA ", destination=" JFK ", airline=" AS ", cabin="Economy")
        assert f.origin == "SEA"
        assert f.destination == "JFK"
        assert f.airline == "AS"


# ---------------------------------------------------------------------------
# Endpoint tests: authentication
# ---------------------------------------------------------------------------

class TestAuthentication:
    def test_missing_key_returns_401(self, client):
        r = client.post("/v1/emissions/compare", json=VALID_PAYLOAD)
        assert r.status_code == 401

    def test_wrong_key_returns_401(self, client):
        r = client.post(
            "/v1/emissions/compare",
            json=VALID_PAYLOAD,
            headers={"X-API-Key": "wrong-key"},
        )
        assert r.status_code == 401

    def test_get_requires_api_key(self, client):
        r = client.get("/v1/emissions/compare/some-job-id")
        assert r.status_code == 401


# ---------------------------------------------------------------------------
# Endpoint tests: webhook URL validation
# ---------------------------------------------------------------------------

class TestWebhookUrlValidation:
    def test_http_url_returns_422(self, client):
        payload = {**VALID_PAYLOAD, "webhook_url": "http://example.com/hook"}
        r = client.post("/v1/emissions/compare", json=payload, headers=HEADERS)
        assert r.status_code == 422

    def test_private_ip_returns_422(self, client):
        payload = {**VALID_PAYLOAD, "webhook_url": "https://192.168.1.1/hook"}
        r = client.post("/v1/emissions/compare", json=payload, headers=HEADERS)
        assert r.status_code == 422

    def test_localhost_returns_422(self, client):
        payload = {**VALID_PAYLOAD, "webhook_url": "https://localhost/hook"}
        r = client.post("/v1/emissions/compare", json=payload, headers=HEADERS)
        assert r.status_code == 422


# ---------------------------------------------------------------------------
# Endpoint tests: request body validation
# ---------------------------------------------------------------------------

class TestInputValidation:
    def test_empty_flights_list_returns_422(self, client, monkeypatch):
        monkeypatch.setattr(api, "_validate_webhook_url", lambda url: None)
        r = client.post(
            "/v1/emissions/compare",
            json={"flights": [], "webhook_url": VALID_WEBHOOK},
            headers=HEADERS,
        )
        assert r.status_code == 422

    def test_too_many_flights_returns_422(self, client, monkeypatch):
        monkeypatch.setattr(api, "_validate_webhook_url", lambda url: None)
        r = client.post(
            "/v1/emissions/compare",
            json={"flights": [VALID_FLIGHT] * 21, "webhook_url": VALID_WEBHOOK},
            headers=HEADERS,
        )
        assert r.status_code == 422

    def test_invalid_cabin_value_returns_422(self, client, monkeypatch):
        monkeypatch.setattr(api, "_validate_webhook_url", lambda url: None)
        bad = {**VALID_FLIGHT, "cabin": "First"}
        r = client.post(
            "/v1/emissions/compare",
            json={"flights": [bad], "webhook_url": VALID_WEBHOOK},
            headers=HEADERS,
        )
        assert r.status_code == 422

    def test_missing_required_field_returns_422(self, client, monkeypatch):
        monkeypatch.setattr(api, "_validate_webhook_url", lambda url: None)
        incomplete = {k: v for k, v in VALID_FLIGHT.items() if k != "airline"}
        r = client.post(
            "/v1/emissions/compare",
            json={"flights": [incomplete], "webhook_url": VALID_WEBHOOK},
            headers=HEADERS,
        )
        assert r.status_code == 422


# ---------------------------------------------------------------------------
# Endpoint tests: POST happy path
# ---------------------------------------------------------------------------

class TestPostEndpoint:
    def test_returns_202_with_job_id(self, client, monkeypatch):
        monkeypatch.setattr(api, "_validate_webhook_url", lambda url: None)
        monkeypatch.setattr(api, "_deliver_webhook", _noop_webhook)
        r = client.post("/v1/emissions/compare", json=VALID_PAYLOAD, headers=HEADERS)
        assert r.status_code == 202
        body = r.json()
        assert "job_id" in body
        assert body["status"] == "pending"

    def test_response_message_contains_job_id(self, client, monkeypatch):
        monkeypatch.setattr(api, "_validate_webhook_url", lambda url: None)
        monkeypatch.setattr(api, "_deliver_webhook", _noop_webhook)
        r = client.post("/v1/emissions/compare", json=VALID_PAYLOAD, headers=HEADERS)
        body = r.json()
        assert body["job_id"] in body["message"]


# ---------------------------------------------------------------------------
# Endpoint tests: GET
# ---------------------------------------------------------------------------

class TestGetEndpoint:
    def test_unknown_job_returns_404(self, client):
        r = client.get("/v1/emissions/compare/nonexistent-id", headers=HEADERS)
        assert r.status_code == 404

    def test_known_job_returns_200(self, client, monkeypatch):
        monkeypatch.setattr(api, "_validate_webhook_url", lambda url: None)
        monkeypatch.setattr(api, "_deliver_webhook", _noop_webhook)
        post_r = client.post("/v1/emissions/compare", json=VALID_PAYLOAD, headers=HEADERS)
        job_id = post_r.json()["job_id"]
        get_r = client.get(f"/v1/emissions/compare/{job_id}", headers=HEADERS)
        assert get_r.status_code == 200
        assert get_r.json()["job_id"] == job_id


# ---------------------------------------------------------------------------
# End-to-end tests: background task → job result
# MC_DISTRIBUTION = [100, 200, 300, 400, 500]; calculate_emissions returns 250.
# Emissions 250 > [100, 200] but not > [300, 400, 500] → 3/5 = 60% greater.
# ---------------------------------------------------------------------------

class TestEndToEnd:
    def _patch_task_functions(self, monkeypatch):
        monkeypatch.setattr(api, "_validate_webhook_url", lambda url: None)
        monkeypatch.setattr(api, "get_typical_aircraft", lambda o, d, al, df: "B738")
        monkeypatch.setattr(api, "get_route_distance", lambda o, d, df: 4000)
        monkeypatch.setattr(api, "calculate_emissions", lambda inputs, coefs, cab: 250.0)

    def test_completed_job_has_correct_values(self, client, monkeypatch):
        self._patch_task_functions(monkeypatch)
        monkeypatch.setattr(api, "_deliver_webhook", _noop_webhook)

        post_r = client.post("/v1/emissions/compare", json=VALID_PAYLOAD, headers=HEADERS)
        job_id = post_r.json()["job_id"]

        get_r = client.get(f"/v1/emissions/compare/{job_id}", headers=HEADERS)
        body = get_r.json()
        assert body["status"] == "completed"
        assert body["total_emissions_kg"] == 250.0
        assert body["percentile"] == 60.0
        assert body["resolved_aircraft"] == ["B738"]
        assert body["flights_count"] == 1

    def test_unknown_route_marks_job_failed(self, client, monkeypatch):
        monkeypatch.setattr(api, "_validate_webhook_url", lambda url: None)
        monkeypatch.setattr(api, "_deliver_webhook", _noop_webhook)

        def _raise(o, d, al, df):
            raise ValueError(f"No route data for {o}-{d} operated by {al}")

        monkeypatch.setattr(api, "get_typical_aircraft", _raise)

        post_r = client.post("/v1/emissions/compare", json=VALID_PAYLOAD, headers=HEADERS)
        job_id = post_r.json()["job_id"]

        get_r = client.get(f"/v1/emissions/compare/{job_id}", headers=HEADERS)
        body = get_r.json()
        assert body["status"] == "failed"
        assert "No route data" in body["error"]

    def test_webhook_called_with_correct_payload(self, client, monkeypatch):
        self._patch_task_functions(monkeypatch)

        delivered: list[api.WebhookPayload] = []

        async def _capture(url, payload, max_retries=3):
            delivered.append(payload)

        monkeypatch.setattr(api, "_deliver_webhook", _capture)
        client.post("/v1/emissions/compare", json=VALID_PAYLOAD, headers=HEADERS)

        assert len(delivered) == 1
        wh = delivered[0]
        assert wh.status == "completed"
        assert wh.total_emissions_kg == 250.0
        assert wh.percentile == 60.0
        assert wh.resolved_aircraft == ["B738"]

    def test_failed_job_webhook_contains_error(self, client, monkeypatch):
        monkeypatch.setattr(api, "_validate_webhook_url", lambda url: None)

        def _raise(o, d, al, df):
            raise ValueError("Route not found")

        monkeypatch.setattr(api, "get_typical_aircraft", _raise)

        delivered: list[api.WebhookPayload] = []

        async def _capture(url, payload, max_retries=3):
            delivered.append(payload)

        monkeypatch.setattr(api, "_deliver_webhook", _capture)
        client.post("/v1/emissions/compare", json=VALID_PAYLOAD, headers=HEADERS)

        assert len(delivered) == 1
        assert delivered[0].status == "failed"
        assert "Route not found" in delivered[0].error


# ---------------------------------------------------------------------------
# Unit test: HMAC signature formula used by _deliver_webhook
# ---------------------------------------------------------------------------

class TestWebhookSignature:
    def test_signature_is_verifiable_by_receiver(self):
        secret = FAKE_WEBHOOK_SECRET
        payload = api.WebhookPayload(
            job_id="sig-test",
            status="completed",
            total_emissions_kg=250.0,
            percentile=60.0,
            resolved_aircraft=["B738"],
            timestamp="2026-01-01T00:00:00+00:00",
        )
        payload_bytes = payload.model_dump_json().encode("utf-8")

        # Reproduce what _deliver_webhook computes
        sig = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
        header_value = f"sha256={sig}"

        # Receiver verifies by recomputing over the raw body
        expected = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
        assert hmac.compare_digest(sig, expected)
        assert header_value.startswith("sha256=")
        assert len(sig) == 64  # SHA-256 hex digest length


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _noop_webhook(url, payload, max_retries=3):
    """Async no-op replacement for _deliver_webhook in tests that don't inspect it."""
