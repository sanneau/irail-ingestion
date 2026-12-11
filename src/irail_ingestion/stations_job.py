import argparse
import logging
import time
from datetime import UTC, datetime

from irail_ingestion.bronze_storage import build_storage_path, write_payload_to_adls
from irail_ingestion.client import build_session, fetch_stations
from irail_ingestion.config import load_settings
from irail_ingestion.exceptions import IRailAPIError
from irail_ingestion.logging_config import setup_logging

logger = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    """Collect the iRail station list into the bronze container of the lake (ADLS)."""
    argparse.ArgumentParser(
        description="Collecte la liste des gares iRail dans le bronze du lac (ADLS)."
    ).parse_args(argv)

    start = time.monotonic()
    setup_logging()
    user_settings = load_settings()
    session_request = build_session(user_settings)
    if user_settings.irail_adls_account:
        try:
            fetched_at = datetime.now(tz=UTC)
            payload = fetch_stations(session_request, user_settings)
        except IRailAPIError:
            logger.exception("Stations retrieval failed")
            return 1

        path_azure = build_storage_path(
            "", "stations", "stations", fetched_at
        ).as_posix()
        write_payload_to_adls(path_azure, payload, user_settings.irail_adls_account)
        logger.info("BILAN stations : durée totale %.1f s", time.monotonic() - start)
        return 0
    else:
        logger.info("ADLS Account not configured, skipping stations ingestion")
    logger.info("BILAN stations : durée totale %.1f s", time.monotonic() - start)
    return 1
