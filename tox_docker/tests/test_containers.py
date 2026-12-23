from unittest.mock import Mock, patch

from tox_docker.config import runas_name
from tox_docker.tests.util import find_container


def test_runas_name_includes_process_and_thread_ids() -> None:
    with patch("tox_docker.config.os.getpid", return_value=123), patch(
        "tox_docker.config.get_ident", return_value=456
    ):
        assert runas_name("db") == "db-tox-123-456"


def test_find_container_matches_tox_env() -> None:
    other = Mock()
    other.attrs = {
        "Config": {
            "Labels": {
                "tox_docker_container_name": "db",
                "tox_docker_pid": "123",
                "tox_docker_env_name": "a",
            }
        }
    }
    matching = Mock()
    matching.attrs = {
        "Config": {
            "Labels": {
                "tox_docker_container_name": "db",
                "tox_docker_pid": "123",
                "tox_docker_env_name": "b",
            }
        }
    }
    client = Mock()
    client.containers.list.return_value = [other, matching]

    with patch("tox_docker.tests.util.os.getppid", return_value=123), patch(
        "tox_docker.tests.util.docker.from_env", return_value=client
    ), patch.dict("tox_docker.tests.util.os.environ", {"TOX_ENV_NAME": "b"}):
        assert find_container("db") is matching


def test_it_can_run_two_of_the_same_image() -> None:
    hc_builtin = find_container("networking-one")
    hc_custom = find_container("networking-two")

    assert hc_builtin.id != hc_custom.id
    assert hc_builtin.attrs["Image"] == hc_custom.attrs["Image"]


def test_container_has_unique_runas_suffix() -> None:
    container = find_container("healthcheck-builtin")
    assert container.name.startswith("healthcheck-builtin")
    assert container.name != "healthcheck-builtin"
    # don't test the details of how we do this; the suffix could be some
    # randomly-chosen suffix, could be PID (it is), or something else
