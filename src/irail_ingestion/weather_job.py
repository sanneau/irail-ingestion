import argparse
import logging
import time
from datetime import UTC, date, datetime, timedelta

import requests

from irail_ingestion.bronze_storage import build_storage_path, write_payload_to_adls
from irail_ingestion.client import build_session, fetch_stations
from irail_ingestion.config import load_settings
from irail_ingestion.exceptions import IRailAPIError
from irail_ingestion.logging_config import setup_logging
from irail_ingestion.weather_client import fetch_weather, locate_stations

DAYS_TO_COLLECT = 7

logger = logging.getLogger(__name__)


def last_full_days(today: date, days: int = DAYS_TO_COLLECT) -> tuple[date, date]:
    """Renvoie le premier et le dernier des `days` derniers jours complets.

    Le dernier est toujours hier : pour aujourd'hui, Open-Meteo complète les heures
    à venir avec des prévisions.
    """
    return today - timedelta(days=days), today - timedelta(days=1)


def main(argv: list[str] | None = None) -> int:
    """Collect the hourly weather of each station into the bronze container (ADLS)."""
    parser = argparse.ArgumentParser(
        description="Collecte la météo horaire de chaque gare dans le bronze (ADLS)."
    )
    parser.add_argument(
        "--start-date",
        type=date.fromisoformat,
        help="premier jour à récupérer, AAAA-MM-JJ (par défaut : il y a 7 jours)",
    )
    args = parser.parse_args(argv)
    start, end = last_full_days(datetime.now(tz=UTC).date())
    if args.start_date:
        start = args.start_date
    if start > end:
        parser.error(f"--start-date doit être au plus tard hier ({end})")

    started_at = time.monotonic()
    count_error = count_succeed = 0
    setup_logging()
    user_settings = load_settings()
    if not user_settings.irail_adls_account:
        logger.error("IRAIL_ADLS_ACCOUNT is not set")
        return 1

    try:
        stations = fetch_stations(build_session(user_settings), user_settings)
        locations = locate_stations(stations, user_settings.station_ids)
    except IRailAPIError:
        logger.exception("Stations retrieval failed")
        return 1

    # Session à part : le User-Agent d'iRail (avec un contact) n'est pas pour Open-Meteo
    weather_session = requests.Session()
    for location in locations:
        try:
            fetched_at = datetime.now(tz=UTC)
            payload = fetch_weather(
                weather_session, user_settings, location, start, end
            )
        except IRailAPIError:
            count_error += 1
            logger.exception("weather of station %s did not work", location.station_id)
            continue

        # Open-Meteo ne connaît que le point GPS : on ajoute la gare et l'heure
        record = {
            "station_id": location.station_id,
            "fetched_at": fetched_at.isoformat(),
            **payload,
        }
        write_payload_to_adls(
            build_storage_path(
                "", "weather", location.station_id, fetched_at
            ).as_posix(),
            record,
            user_settings.irail_adls_account,
        )
        count_succeed += 1

    logger.info(
        "BILAN météo du %s au %s : %d gares réussies, %d en échec, durée %.1f s",
        start,
        end,
        count_succeed,
        count_error,
        time.monotonic() - started_at,
    )
    return 1 if count_error else 0
