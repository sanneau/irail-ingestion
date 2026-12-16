import pytest

from irail_ingestion.config import (
    DbSettings,
    _require_env,
    load_db_settings,
    split_stations,
)
from irail_ingestion.exceptions import MissingSettingError


class TestConfig:
    @pytest.mark.parametrize("test_input", ["DB_HOST", "IRAIL_BASE_URL"])
    def test_require_env_missing_variable(self, test_input, monkeypatch):
        monkeypatch.delenv(test_input, raising=False)

        with pytest.raises(MissingSettingError, match=test_input):
            _require_env(test_input)

    @pytest.mark.parametrize("test_input", ["DB_HOST", "IRAIL_BASE_URL"])
    @pytest.mark.parametrize("valeur_input", ["  ", ""])
    def test_require_env_strip_value_missing_variable(
        self, test_input, valeur_input, monkeypatch
    ):

        monkeypatch.setenv(test_input, valeur_input)

        with pytest.raises(MissingSettingError, match=test_input):
            _require_env(test_input)

    @pytest.mark.parametrize("test_input", ["  ", " ,,,, ", ""])
    def test_split_stations_strip(self, test_input):
        with pytest.raises(
            MissingSettingError, match="IRAIL_STATION_IDS ne contient aucune gare"
        ):
            split_stations(test_input)

    def test_load_db_settings_return(self, monkeypatch):
        dict_settings = {
            "DB_HOST": "localhost",
            "DB_PORT": "5432",
            "DB_NAME": "sncb",
            "DB_USER": "ana",
            "DB_PASSWORD": "secret123",
        }

        for key, value in dict_settings.items():
            monkeypatch.setenv(key, value)
        settings = load_db_settings()
        assert settings == DbSettings(
            host="localhost",
            port=5432,
            name="sncb",
            user="ana",
            password="secret123",
        )
        assert "secret123" not in repr(settings)
