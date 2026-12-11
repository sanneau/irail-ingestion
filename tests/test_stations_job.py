from pathlib import Path

import pytest
import responses
from tenacity import wait_none

from irail_ingestion.client import fetch_stations
from irail_ingestion.stations_job import main

BASE_URL = "https://api.irail.be/v1"
STATIONS_URL = f"{BASE_URL}/stations"


@pytest.fixture
def stations_env(tmp_path, monkeypatch) -> Path:
    """Configuration pointing bronze and silver to tmp_path (no .env needed)."""
    monkeypatch.setenv("IRAIL_BASE_URL", BASE_URL)
    monkeypatch.setenv("IRAIL_USER_AGENT", "irail-test")
    monkeypatch.setenv("IRAIL_STATION_IDS", "BE.NMBS.008813003")
    monkeypatch.setenv("IRAIL_DATA_DIR", str(tmp_path / "raw"))
    monkeypatch.setenv("IRAIL_SILVER_DIR", str(tmp_path / "silver"))
    return tmp_path


@responses.activate
def test_job_writes_to_adls_when_account_is_set(
    stations_env, payload_station, monkeypatch
):
    monkeypatch.setenv("IRAIL_ADLS_ACCOUNT", "testaccount")
    appels = []
    monkeypatch.setattr(
        "irail_ingestion.stations_job.write_payload_to_adls",
        lambda relative_path, payload, account: appels.append((relative_path, account)),
    )
    responses.add(responses.GET, STATIONS_URL, json=payload_station, status=200)

    exit_code = main([])

    assert exit_code == 0
    assert len(appels) == 1
    assert appels[0][0].startswith("stations/date=")
    assert appels[0][1] == "testaccount"
    assert list((stations_env / "raw").glob("**/*.json")) == []


@responses.activate
def test_api_down_returns_1_and_writes_nothing(stations_env, monkeypatch):
    monkeypatch.setenv("IRAIL_ADLS_ACCOUNT", "testaccount")
    appels = []
    monkeypatch.setattr(
        "irail_ingestion.stations_job.fetch_stations",
        fetch_stations.retry_with(wait=wait_none()),
    )
    monkeypatch.setattr(
        "irail_ingestion.stations_job.write_payload_to_adls",
        lambda path, payload, account: appels.append(path),
    )

    responses.add(responses.GET, STATIONS_URL, status=500)
    exit_code = main([])

    assert exit_code == 1
    assert len(appels) == 0


@responses.activate
def test_job_returns_1_without_adls_account(stations_env, payload_station):
    responses.add(responses.GET, STATIONS_URL, json=payload_station, status=200)
    exit_code = main([])
    assert exit_code == 1
    assert len(responses.calls) == 0
