from urllib.request import urlopen
import os

from tox_docker.plugin import CONTAINER_ENV_FILE
from tox_docker.tests.util import find_container


def test_default_host_name_var() -> None:
    # [docker:healthcheck-builtin] doesn't specify host_var
    assert "HEALTHCHECK_BUILTIN_HOST" in os.environ


def test_custom_host_name_var() -> None:
    # [docker:healthcheck-custom] _does_ specify host_var=...
    assert "NET_TWO_CUSTOM_HOST" in os.environ


def test_EXPOSEd_ports_are_available_when_expose_is_not_set() -> None:
    # [docker:healthcheck-builtin] does not have expose=
    assert "HEALTHCHECK_BUILTIN_8000_TCP_PORT" in os.environ


def test_EXPOSEd_ports_are_not_available_if_not_listed_in_expose() -> None:
    # [docker:networking-two] doesn't map 5678/udp, but it is EXPOSEd
    assert "NETWORKING_TWO_5678_UDP_PORT" not in os.environ


def test_manually_mapped_ports_dont_get_default_port_envvar() -> None:
    # [docker:networking-two] explicitly maps 1234/tcp
    assert "NETWORKING_TWO_1234_TCP_PORT" not in os.environ


def test_exposed_ports_are_accessible_to_test_runs() -> None:
    host = os.environ["HEALTHCHECK_BUILTIN_HOST"]
    port = os.environ["HEALTHCHECK_BUILTIN_8000_TCP_PORT"]

    response = urlopen(f"http://{host}:{port}/")
    assert response.getcode() == 200
    assert b"Directory listing for /" in response.read()


def test_env_file_is_written_when_requested() -> None:
    # [docker:wait-for-env] sets write_env_file=True and does not listen
    # until /tmp/tox-docker.env is present. Reaching this test means the
    # file was written before the health check ran.
    container = find_container("wait-for-env")
    result = container.exec_run(["cat", CONTAINER_ENV_FILE])
    assert result.exit_code == 0
    written = result.output.decode()

    host = os.environ["WAIT_FOR_ENV_HOST"]
    port = os.environ["WAIT_FOR_ENV_PORT"]
    assert "export WAIT_FOR_ENV_HOST=" in written
    assert host in written
    assert "export WAIT_FOR_ENV_PORT=" in written
    assert port in written

    published = container.attrs["NetworkSettings"]["Ports"]["1234/tcp"]
    assert any(spec["HostPort"] == port for spec in published)


def test_env_file_is_not_written_by_default() -> None:
    container = find_container("networking-one")
    result = container.exec_run(["test", "-f", CONTAINER_ENV_FILE])
    assert result.exit_code != 0
