from unittest.mock import Mock, patch
import logging

from docker.errors import APIError
import pytest

from tox_docker.plugin import tox_before_run_commands


def test_cleanup_error_does_not_hide_startup_error(
    caplog: pytest.LogCaptureFixture,
) -> None:
    config = Mock(stop=True, runas_name="db-tox-1")
    config.name = "db"
    container = Mock(short_id="abc123")
    container.remove.side_effect = APIError("remove failed")
    tox_env = Mock()
    tox_env.conf.load.return_value = [Mock()]

    with patch(
        "tox_docker.plugin.parse_container_config", return_value=config
    ), patch("tox_docker.plugin.docker_build_or_pull"), patch(
        "tox_docker.plugin.docker_run", side_effect=ValueError("startup failed")
    ), patch(
        "tox_docker.plugin.docker_get", return_value=container
    ), caplog.at_level(
        logging.WARNING
    ), pytest.raises(
        ValueError, match="startup failed"
    ):
        tox_before_run_commands(tox_env)

    container.remove.assert_called_once()
    assert "remove failed" in caplog.text
