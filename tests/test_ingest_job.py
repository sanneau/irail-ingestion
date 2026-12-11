import pytest
import responses

from irail_ingestion.ingest_job import main

BASE_URL = "https://api.irail.be"
LIVEBOARD_URL = f"{BASE_URL}/liveboard"


@pytest.fixture
def ingest_env(monkeypatch):
    monkeypatch.setenv("IRAIL_BASE_URL", BASE_URL)
    monkeypatch.setenv("IRAIL_USER_AGENT", "irail-test")
    monkeypatch.setenv("IRAIL_STATION_IDS", "BE.NMBS.008813003")
    monkeypatch.setenv("IRAIL_ADLS_ACCOUNT", "testaccount")

    appels = []

    monkeypatch.setattr("irail_ingestion.ingest_job.PAUSE_BETWEEN_STATIONS_S", 0)
    monkeypatch.setattr(
        "irail_ingestion.ingest_job.write_payload_to_adls",
        lambda path, payload, account: appels.append((path, payload, account)),
    )
    return appels


@responses.activate
def test_all_stations_ok_returns_0(ingest_env, payload):
    responses.add(responses.GET, LIVEBOARD_URL, json=payload, status=200)
    exit_code = main()
    assert exit_code == 0
    assert len(ingest_env) == 1


@responses.activate
def test_one_failing_station_does_not_stop_the_others(ingest_env, monkeypatch, payload):
    monkeypatch.setenv("IRAIL_STATION_IDS", "BE.NMBS.000000000,BE.NMBS.008813003")
    responses.add(responses.GET, LIVEBOARD_URL, status=404)
    responses.add(responses.GET, LIVEBOARD_URL, json=payload, status=200)
    exit_code = main()
    assert exit_code == 1
    assert len(ingest_env) == 1


@responses.activate
def test_no_account_adls(monkeypatch, ingest_env):
    monkeypatch.delenv("IRAIL_ADLS_ACCOUNT")
    exit_code = main()
    assert exit_code == 1
    assert len(responses.calls) == 0
    assert len(ingest_env) == 0
