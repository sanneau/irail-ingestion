"""Collecte la météo horaire de chaque gare (Open-Meteo) dans le bronze (ADLS)."""

import argparse
from datetime import UTC, date, datetime, timedelta

import requests

from irail_ingestion.bronze_storage import build_storage_path, write_payload_to_adls
from irail_ingestion.client import build_session, fetch_stations
from irail_ingestion.config import load_settings
from irail_ingestion.logging_config import setup_logging

OPEN_METEO_URL = "https://archive-api.open-meteo.com/v1/archive"


def fetch_weather(station: dict, start: date, end: date) -> dict:
    """Renvoie la météo d'une gare, heure par heure, de start à end inclus (UTC)."""
    params = {
        "latitude": station["locationY"],
        "longitude": station["locationX"],
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "hourly": "temperature_2m,precipitation,snowfall,wind_gusts_10m",
        "timezone": "UTC",
    }
    response = requests.get(OPEN_METEO_URL, params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--start-date",
        type=date.fromisoformat,
        help="premier jour, AAAA-MM-JJ (par défaut : il y a 7 jours)",
    )
    args = parser.parse_args(argv)
    setup_logging()
    settings = load_settings()

    now = datetime.now(tz=UTC)
    start = args.start_date or now.date() - timedelta(days=7)
    # Jusqu'à hier : pour aujourd'hui, l'API complète avec des prévisions
    end = now.date() - timedelta(days=1)

    payload = fetch_stations(build_session(settings), settings)
    stations = {station["id"]: station for station in payload["station"]}
    for station_id in settings.station_ids:
        weather = fetch_weather(stations[station_id], start, end)
        record = {"station_id": station_id, "fetched_at": now.isoformat(), **weather}
        path = build_storage_path("", "weather", station_id, now).as_posix()
        write_payload_to_adls(path, record, settings.irail_adls_account)
