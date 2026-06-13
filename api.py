# AirEmit — REST API for CO2 emissions percentile comparison.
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

import asyncio
import hashlib
import hmac
import ipaddress
import os
import pickle
import socket
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import httpx
import numpy as np
from dotenv import load_dotenv
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request, Security
from fastapi.security.api_key import APIKeyHeader
from pydantic import AnyHttpUrl, BaseModel, Field, field_validator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from montecarlo import (
    calculate_emissions,
    get_route_distance,
    get_typical_aircraft,
    load_simulation_data,
    monte_carlo_loop,
)

load_dotenv()

# ---------------------------------------------------------------------------
# App-level state
# ---------------------------------------------------------------------------

MC_DISTRIBUTION: list[float] = []
DATA: dict = {}
JOBS: dict[str, dict] = {}
DISTRIBUTION_CACHE_PATH = Path("distribution_cache.pkl")
MC_ITERATIONS = int(os.getenv("MC_ITERATIONS", "1000"))

_API_KEY = os.getenv("AIREMIT_API_KEY", "")
_WEBHOOK_SECRET = os.getenv("AIREMIT_WEBHOOK_SECRET", "")

# ---------------------------------------------------------------------------
# Startup / shutdown
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    global MC_DISTRIBUTION

    departure_df, all_dest, cabinclass, emissions_coefs = load_simulation_data()
    DATA["departure_df"] = departure_df
    DATA["all_dest"] = all_dest
    DATA["cabinclass"] = cabinclass
    DATA["emissions_coefs"] = emissions_coefs

    if DISTRIBUTION_CACHE_PATH.exists():
        with open(DISTRIBUTION_CACHE_PATH, "rb") as f:
            MC_DISTRIBUTION = pickle.load(f)
        print(f"Loaded MC distribution ({len(MC_DISTRIBUTION)} travelers) from cache.")
    else:
        travelers = monte_carlo_loop(
            MC_ITERATIONS, departure_df, all_dest, cabinclass, emissions_coefs
        )
        MC_DISTRIBUTION = [float(t.sum_emissions()) for t in travelers]
        with open(DISTRIBUTION_CACHE_PATH, "wb") as f:
            pickle.dump(MC_DISTRIBUTION, f)

    yield


# ---------------------------------------------------------------------------
# Rate limiter
# ---------------------------------------------------------------------------

limiter = Limiter(key_func=get_remote_address)

# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="AirEmit Emissions API",
    description="Compare a set of round-trip flights against the AirEmit Monte Carlo emissions distribution.",
    version="1.0.0",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["X-API-Key", "Content-Type"],
)

# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------

_API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Security(_API_KEY_HEADER)) -> str:
    if not _API_KEY:
        raise RuntimeError("AIREMIT_API_KEY is not set in environment")
    if not api_key or not hmac.compare_digest(api_key, _API_KEY):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    return api_key


# ---------------------------------------------------------------------------
# Webhook URL security
# ---------------------------------------------------------------------------

def _validate_webhook_url(url: str) -> None:
    """Raise ValueError for non-HTTPS or private/loopback destinations (SSRF guard)."""
    from urllib.parse import urlparse
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise ValueError("webhook_url must use HTTPS")
    hostname = parsed.hostname or ""
    try:
        ip = ipaddress.ip_address(socket.gethostbyname(hostname))
    except (socket.gaierror, ValueError):
        raise ValueError(f"Cannot resolve webhook hostname: {hostname!r}")
    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast:
        raise ValueError(f"webhook_url resolves to a blocked IP range: {ip}")


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------

class FlightInput(BaseModel):
    origin: str = Field(..., description="IATA departure airport code, e.g. 'SEA'")
    destination: str = Field(..., description="IATA arrival airport code, e.g. 'JFK'")
    airline: str = Field(..., description="IATA airline code, e.g. 'AS'")
    cabin: Literal["Business", "Economy"]

    @field_validator("origin", "destination", "airline", mode="before")
    @classmethod
    def _uppercase_strip(cls, v: str) -> str:
        return v.strip().upper()


class EmissionsCompareRequest(BaseModel):
    flights: list[FlightInput] = Field(..., min_length=1, max_length=20)
    webhook_url: AnyHttpUrl | None = Field(None, description="Optional HTTPS URL to receive the result webhook")


class EmissionsCompareResponse(BaseModel):
    job_id: str
    status: str
    message: str


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    total_emissions_kg: float | None = None
    percentile: float | None = None
    flights_count: int | None = None
    resolved_aircraft: list[str] | None = None
    error: str | None = None


class WebhookPayload(BaseModel):
    job_id: str
    status: str
    total_emissions_kg: float | None = None
    percentile: float | None = None
    resolved_aircraft: list[str] | None = None
    error: str | None = None
    timestamp: str


# ---------------------------------------------------------------------------
# Webhook delivery
# ---------------------------------------------------------------------------

async def _deliver_webhook(url: str, payload: WebhookPayload, max_retries: int = 3) -> None:
    payload_bytes = payload.model_dump_json().encode("utf-8")
    sig = hmac.new(_WEBHOOK_SECRET.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
    headers = {
        "Content-Type": "application/json",
        "X-AirEmit-Signature": f"sha256={sig}",
        "X-AirEmit-Job-Id": payload.job_id,
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        for attempt in range(max_retries):
            try:
                r = await client.post(url, content=payload_bytes, headers=headers)
                if r.status_code < 500:
                    return
            except (httpx.ConnectError, httpx.TimeoutException):
                pass
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)  # 1 s, 2 s
    print(f"WARNING: webhook delivery failed for job {payload.job_id} after {max_retries} attempts")


# ---------------------------------------------------------------------------
# Background task
# ---------------------------------------------------------------------------

async def _process_emissions_job(job_id: str, flights: list[FlightInput], webhook_url: str | None) -> None:
    JOBS[job_id]["status"] = "processing"
    try:
        total_emissions = 0.0
        resolved_aircraft: list[str] = []
        all_dest = DATA["all_dest"]

        for flight in flights:
            aircraft = get_typical_aircraft(
                flight.origin, flight.destination, flight.airline, all_dest
            )
            resolved_aircraft.append(aircraft)
            distance = get_route_distance(flight.origin, flight.destination, all_dest)
            inputs = {
                "equip": aircraft,
                "distance": distance,
                "airline": flight.airline,
                "cabin": flight.cabin,
            }
            # calculate_emissions applies 2× for round-trips, matching the API contract
            total_emissions += calculate_emissions(inputs, DATA["emissions_coefs"], DATA["cabinclass"])

        dist = np.array(MC_DISTRIBUTION)
        pct_greater = float(np.mean(dist > total_emissions) * 100)

        JOBS[job_id].update(
            {
                "status": "completed",
                "total_emissions_kg": round(total_emissions, 2),
                "percentile": round(pct_greater, 2),
                "flights_count": len(flights),
                "resolved_aircraft": resolved_aircraft,
            }
        )
        payload = WebhookPayload(
            job_id=job_id,
            status="completed",
            total_emissions_kg=round(total_emissions, 2),
            percentile=round(pct_greater, 2),
            resolved_aircraft=resolved_aircraft,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
    except Exception as exc:
        JOBS[job_id].update({"status": "failed", "error": str(exc)})
        payload = WebhookPayload(
            job_id=job_id,
            status="failed",
            error=str(exc),
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    if webhook_url is not None:
        await _deliver_webhook(webhook_url, payload)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/v1/options")
async def get_options() -> dict:
    """Return airports and route map for populating client-side dropdowns. No auth required."""
    departure_df = DATA["departure_df"]
    all_dest = DATA["all_dest"]
    airports = sorted(departure_df["IATA Code"].str.strip().tolist())
    route_map: dict[str, dict[str, list[str]]] = {}
    for _, row in all_dest[["origin", "destination", "airline"]].drop_duplicates().iterrows():
        route_map.setdefault(row["origin"], {}).setdefault(row["destination"], []).append(row["airline"])
    return {"airports": airports, "route_map": route_map}


@app.post("/v1/emissions/compare", response_model=EmissionsCompareResponse, status_code=202)
@limiter.limit("10/minute")
async def compare_emissions(
    request: Request,
    body: EmissionsCompareRequest,
    background_tasks: BackgroundTasks,
    _: str = Depends(verify_api_key),
) -> EmissionsCompareResponse:
    """Submit a set of round-trip flights for emissions comparison against the MC distribution."""
    if body.webhook_url is not None:
        try:
            _validate_webhook_url(str(body.webhook_url))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc))

    job_id = str(uuid.uuid4())
    JOBS[job_id] = {"status": "pending"}

    background_tasks.add_task(
        _process_emissions_job,
        job_id=job_id,
        flights=body.flights,
        webhook_url=str(body.webhook_url) if body.webhook_url is not None else None,
    )

    return EmissionsCompareResponse(
        job_id=job_id,
        status="pending",
        message=f"Job accepted. Poll GET /v1/emissions/compare/{job_id} for status.",
    )


@app.get("/v1/emissions/compare/{job_id}", response_model=JobStatusResponse)
async def get_job_status(
    job_id: str,
    _: str = Depends(verify_api_key),
) -> JobStatusResponse:
    """Poll for the result of a previously submitted emissions comparison job."""
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id!r} not found")
    return JobStatusResponse(
        job_id=job_id,
        status=job["status"],
        total_emissions_kg=job.get("total_emissions_kg"),
        percentile=job.get("percentile"),
        flights_count=job.get("flights_count"),
        resolved_aircraft=job.get("resolved_aircraft"),
        error=job.get("error"),
    )
