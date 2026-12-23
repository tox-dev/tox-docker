from unittest.mock import Mock, patch
import logging
import os

from docker.errors import APIError
import pytest

from tox_docker.plugin import clean_up_containers, tox_before_run_commands


def labelled_container(name: str) -> Mock:
    container = Mock(short_id=f"{name}-id")
    container.labels = {"tox-docker.container-name": name}
    return container


def container_config(name: str, stop: bool = True) -> Mock:
    config = Mock(stop=stop)
    config.name = name
    return config


def test_cleanup_error_does_not_hide_startup_error(
    caplog: pytest.LogCaptureFixture,
) -> None:
    config = container_config("db")
    container = labelled_container("db")
    container.remove.side_effect = APIError("remove failed")
    client = Mock()
    client.containers.list.return_value = [container]
    tox_env = Mock()
    tox_env.conf.load.return_value = [Mock()]

    with patch("tox_docker.plugin.parse_container_config", return_value=config), patch(
        "tox_docker.plugin.docker_build_or_pull"
    ), patch(
        "tox_docker.plugin.docker_run", side_effect=ValueError("startup failed")
    ), patch(
        "tox_docker.plugin.docker_module.from_env", return_value=client
    ), caplog.at_level(
        logging.WARNING
    ), pytest.raises(
        ValueError, match="startup failed"
    ):
        tox_before_run_commands(tox_env)

    container.remove.assert_called_once()
    assert "remove failed" in caplog.text


def test_cleanup_finds_containers_by_env_and_pid_labels() -> None:
    client = Mock()
    client.containers.list.return_value = []
    tox_env = Mock()
    tox_env.name = "py312"
    tox_env.conf.load.return_value = []

    with patch("tox_docker.plugin.docker_module.from_env", return_value=client):
        clean_up_containers(tox_env)

    client.containers.list.assert_called_once_with(
        all=True,
        filters={
            "label": [
                "tox-docker.env-name=py312",
                f"tox-docker.pid={os.getpid()}",
            ]
        },
    )


def test_cleanup_matches_containers_to_config_by_name() -> None:
    db = labelled_container("db")
    cache = labelled_container("cache")
    unstarted = container_config("never-started")
    configs = [container_config("db"), container_config("cache", stop=False), unstarted]
    client = Mock()
    client.containers.list.return_value = [cache, db]
    tox_env = Mock()
    tox_env.conf.load.return_value = [Mock(), Mock(), Mock()]

    with patch("tox_docker.plugin.parse_container_config", side_effect=configs), patch(
        "tox_docker.plugin.docker_module.from_env", return_value=client
    ):
        clean_up_containers(tox_env)

    db.remove.assert_called_once_with(v=True, force=True)
    cache.remove.assert_not_called()
