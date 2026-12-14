from contextlib import contextmanager
from typing import Iterator
from unittest.mock import patch
import sys

import pytest

from tox_docker.plugin import get_gateway_ip


@contextmanager
def sys_platform_as(value: str) -> Iterator[None]:
    old_value = sys.platform
    sys.platform = value
    try:
        yield
    finally:
        sys.platform = old_value


class NotARealContainer(object):
    attrs = {"NetworkSettings": {"Gateway": "1.2.3.4"}}


class NotARealContainerFromDocker28(object):
    # before Docker 29, the default network's gateway appears both at the top
    # level and under Networks
    attrs = {
        "NetworkSettings": {
            "Gateway": "172.17.0.1",
            "Networks": {"bridge": {"Gateway": "172.17.0.1"}},
        }
    }


class NotARealContainerFromDocker29(object):
    # Docker 29 removed the top-level Gateway
    attrs = {"NetworkSettings": {"Networks": {"bridge": {"Gateway": "172.17.0.1"}}}}


class NotARealContainerWithoutGateway(object):
    # eg a container using the host network has no gateway at all
    attrs = {
        "NetworkSettings": {
            "Gateway": "",
            "Networks": {"host": {"Gateway": ""}},
        }
    }


def test_gateway_ip_is_read_from_container_attrs_on_linux() -> None:
    container = NotARealContainer()
    with sys_platform_as("linux2"):
        assert get_gateway_ip(container) == "1.2.3.4"


def test_gateway_ip_is_read_from_docker_28_attrs_on_linux() -> None:
    container = NotARealContainerFromDocker28()
    with sys_platform_as("linux2"):
        assert get_gateway_ip(container) == "172.17.0.1"


def test_gateway_ip_is_read_from_docker_29_attrs_on_linux() -> None:
    container = NotARealContainerFromDocker29()
    with sys_platform_as("linux2"):
        assert get_gateway_ip(container) == "172.17.0.1"


def test_gateway_ip_is_zero_zero_zero_zero_without_a_gateway_on_linux() -> None:
    container = NotARealContainerWithoutGateway()
    with sys_platform_as("linux2"):
        assert get_gateway_ip(container) == "0.0.0.0"


def test_gateway_ip_is_zero_zero_zero_zero_on_macos() -> None:
    container = NotARealContainer()
    with sys_platform_as("darwin"):
        assert get_gateway_ip(container) == "0.0.0.0"


@pytest.mark.parametrize("sys_platform", ["linux2", "darwin"])
def test_gateway_ip_from_env_var_overrides_attrs_on_linux(sys_platform: str) -> None:
    container = NotARealContainer()
    with sys_platform_as(sys_platform):
        with patch.dict("os.environ", {"TOX_DOCKER_GATEWAY": "192.168.1.1"}):
            assert get_gateway_ip(container) == "192.168.1.1"


@pytest.mark.parametrize("sys_platform", ["linux2", "darwin"])
def test_gateway_ip_is_looked_up_from_hostname(sys_platform: str) -> None:
    container = NotARealContainer()
    with sys_platform_as(sys_platform):
        with patch.dict("os.environ", {"TOX_DOCKER_GATEWAY": "localhost"}):
            assert get_gateway_ip(container) in {"127.0.0.1", "::1"}
