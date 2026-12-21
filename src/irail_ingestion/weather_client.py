"""Client HTTP pour Open-Meteo : la météo passée, heure par heure, à un point GPS."""

import logging
from dataclasses import dataclass, replace
from datetime import date

import requests
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random_exponential,
)

from irail_ingestion.client import MAX_ATTEMPTS, MAX_WAIT_S, get_json
from irail_ingestion.config import Settings
from irail_ingestion.exceptions import InvalidResponseError, TransientAPIError

OPEN_METEO_URL = "https://archive-api.open-meteo.com/v1"
HOURLY_VARIABLES = ("temperature_2m", "precipitation", "snowfall", "wind_gusts_10m")
HOURS_PER_DAY = 24

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StationLocation:
    station_id: str
    latitude: str
    longitude: str


def locate_stations(
    payload: dict, station_ids: tuple[str, ...]
) -> list[StationLocation]:
    """Retrouve le point GPS de chaque gare dans la réponse /stations d'iRail."""
    stations = {station["id"]: station for station in payload["station"]}
    missing = [station_id for station_id in station_ids if station_id not in stations]
    if missing:
        raise InvalidResponseError(f"Gares absentes de /stations : {missing}")

    return [
        StationLocation(
            station_id=station_id,
            latitude=stations[station_id]["locationY"],
            longitude=stations[station_id]["locationX"],
        )
        for station_id in station_ids
    ]


def validate_weather(payload: dict, station_id: str, start: date, end: date) -> None:
    """Vérifie que la réponse est en UTC et couvre chaque heure de start à end."""
    if payload.get("utc_offset_seconds") != 0:
        raise InvalidResponseError("Météo reçue hors UTC", station_id=station_id)

    hourly = payload.get("hourly", {})
    absent = [name for name in ("time", *HOURLY_VARIABLES) if name not in hourly]
    if absent:
        raise InvalidResponseError(
            f"Variables météo absentes : {absent}", station_id=station_id
        )

    expected_hours = ((end - start).days + 1) * HOURS_PER_DAY
    for name in ("time", *HOURLY_VARIABLES):
        if len(hourly[name]) != expected_hours:
            raise InvalidResponseError(
                f"{name} : {len(hourly[name])} heures reçues, "
                f"{expected_hours} attendues",
                station_id=station_id,
            )

    first_hour, last_hour = f"{start}T00:00", f"{end}T23:00"
    if (hourly["time"][0], hourly["time"][-1]) != (first_hour, last_hour):
        raise InvalidResponseError(
            f"Période reçue : {hourly['time'][0]} à {hourly['time'][-1]}, "
            f"attendue : {first_hour} à {last_hour}",
            station_id=station_id,
        )

    empty_values = sum(hourly[name].count(None) for name in HOURLY_VARIABLES)
    if empty_values:
        logger.warning("%d valeurs météo vides pour %s", empty_values, station_id)


@retry(
    retry=retry_if_exception_type(TransientAPIError),
    stop=stop_after_attempt(MAX_ATTEMPTS),
    wait=wait_random_exponential(multiplier=1, min=1, max=MAX_WAIT_S),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def fetch_weather(
    session: requests.Session,
    settings: Settings,
    location: StationLocation,
    start: date,
    end: date,
) -> dict:
    """Récupère la météo horaire d'une gare de start à end (inclus), la valide
    et la renvoie."""
    params = {
        "latitude": location.latitude,
        "longitude": location.longitude,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "hourly": ",".join(HOURLY_VARIABLES),
        "timezone": "UTC",
    }
    payload, elapsed_s = get_json(
        session,
        replace(settings, base_url=OPEN_METEO_URL),
        "archive",
        params,
        location.station_id,
    )

    validate_weather(payload, location.station_id, start, end)
    logger.info(
        "gare : %s, heures de météo : %d, durée de l'appel : %.2f s",
        location.station_id,
        len(payload["hourly"]["time"]),
        elapsed_s,
    )
    return payload
