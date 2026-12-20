from urllib.request import urlopen
import os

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


def test_expose_port_is_available_in_container_environment() -> None:
    # [docker:networking-one] expands {env:ONE_1234_TCP_PORT} into the
    # container environment. That only works if the host port is chosen
    # and written to setenv before the container starts.
    host_port = os.environ["ONE_1234_TCP_PORT"]
    container = find_container("networking-one")
    env = dict(
        item.split("=", 1) for item in container.attrs["Config"]["Env"] if "=" in item
    )

    assert env["HOST_PORT"] == host_port
    assert env["HOST_PORT_WITH_DEFAULT"] == host_port

    published = container.attrs["NetworkSettings"]["Ports"]["1234/tcp"]
    assert any(spec["HostPort"] == host_port for spec in published)
