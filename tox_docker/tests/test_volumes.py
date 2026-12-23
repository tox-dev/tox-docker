from pathlib import Path
from unittest.mock import Mock, patch
import os

import pytest

from tox_docker.config import ContainerConfig, Image, Volume
from tox_docker.plugin import docker_run
from tox_docker.tests.util import find_container


def test_bind_volume_parsing() -> None:
    mount = Volume("bind:ro:/host_dir:/container_dir").docker_mount

    assert mount["Source"] == "/host_dir"
    assert mount["Target"] == "/container_dir"
    assert mount["Type"] == "bind"
    assert mount["ReadOnly"] is True


def test_tmpfs_volume_parsing() -> None:
    mount = Volume("tmpfs:rw;size=1m;mode=1777:/container_dir").docker_mount

    assert mount["Source"] == ""
    assert mount["Target"] == "/container_dir"
    assert mount["Type"] == "tmpfs"
    assert mount["ReadOnly"] is False
    assert mount["TmpfsOptions"] == {
        "SizeBytes": 1024 * 1024,
        "Mode": 0o1777,
    }


@pytest.mark.parametrize(("access_mode", "read_only"), [("rw", False), ("ro", True)])
def test_tmpfs_access_mode(access_mode: str, read_only: bool) -> None:
    mount = Volume(f"tmpfs:{access_mode}:/container_dir").docker_mount

    assert mount["ReadOnly"] is read_only


def test_tmpfs_rejects_unknown_option() -> None:
    with pytest.raises(ValueError, match="not a valid option"):
        Volume("tmpfs:rw;unknown=value:/container_dir")


@pytest.mark.parametrize(
    "config_line",
    [
        "tmpfs:rw;size:/container_dir",
        "tmpfs:rw;:/container_dir",
        "tmpfs:rw;size=1m=2g:/container_dir",
    ],
)
def test_tmpfs_rejects_malformed_options(config_line: str) -> None:
    with pytest.raises(ValueError) as exc_info:
        Volume(config_line)
    assert config_line in str(exc_info.value)


@pytest.mark.parametrize("option", ["size=", "size=0", "size=-1m", "size=rwx"])
def test_tmpfs_rejects_invalid_size(option: str) -> None:
    config_line = f"tmpfs:rw;{option}:/container_dir"
    with pytest.raises(ValueError) as exc_info:
        Volume(config_line)
    assert config_line in str(exc_info.value)


@pytest.mark.parametrize("option", ["mode=", "mode=rwx", "mode=0", "mode=10000"])
def test_tmpfs_rejects_invalid_mode(option: str) -> None:
    config_line = f"tmpfs:rw;{option}:/container_dir"
    with pytest.raises(ValueError) as exc_info:
        Volume(config_line)
    assert config_line in str(exc_info.value)


def test_tmpfs_strips_option_whitespace() -> None:
    mount = Volume("tmpfs:rw; size = 1m ; mode = 1777 :/container_dir").docker_mount

    assert mount["TmpfsOptions"] == {
        "SizeBytes": 1024 * 1024,
        "Mode": 0o1777,
    }


def test_tmpfs_rejects_duplicate_options() -> None:
    config_line = "tmpfs:rw;size=1m; size = 1g:/container_dir"
    with pytest.raises(ValueError, match="Duplicate option") as exc_info:
        Volume(config_line)
    assert config_line in str(exc_info.value)


def test_unknown_volume_type_is_rejected_before_options() -> None:
    with pytest.raises(ValueError, match="type must be 'bind' or 'tmpfs'"):
        Volume("unknown:invalid:/host_dir:/container_dir")


def test_tmpfs_rejects_outside_path() -> None:
    with pytest.raises(ValueError, match="must not have an outside path"):
        Volume("tmpfs:rw:/host_dir:/container_dir")


def test_bind_rejects_additional_options() -> None:
    with pytest.raises(ValueError, match="not a valid option"):
        Volume("bind:rw;size=1m:/host_dir:/container_dir")


def test_docker_run_skips_host_source_check_for_tmpfs() -> None:
    config = ContainerConfig(
        name="tmpfs",
        image=Image("redis:7-alpine"),
        dockerfile=None,
        dockerfile_target="",
        stop=True,
        volumes=[Volume("tmpfs:rw:/data")],
    )
    config.runnable_image = Mock(id="image-id", short_id="image")
    client = Mock()

    with patch("tox_docker.plugin.docker_module.from_env", return_value=client), patch(
        "tox_docker.plugin.os.path.exists"
    ) as exists:
        docker_run(config, {}, "integration")

    exists.assert_not_called()
    assert client.containers.run.call_args.kwargs["mounts"] == list(config.mounts)


def test_the_image_is_healthy() -> None:
    # the healthcheck creates a file "healthy" in the volume from within
    # the container; this test proves it's visible outside the container,
    # and thus the bind mount worked as expected
    volume = os.environ["VOLUME_DIR"]
    assert "healthy" in os.listdir(volume)


def test_tmpfs_mount_is_configured() -> None:
    container = find_container("redis")
    mount = next(
        mount
        for mount in container.attrs["HostConfig"]["Mounts"]
        if mount["Target"] == "/data"
    )

    assert mount["Type"] == "tmpfs"
    assert mount["TmpfsOptions"]["SizeBytes"] == 1024 * 1024
    assert mount["TmpfsOptions"]["Mode"] == 0o1777


def test_docker_run_rejects_missing_bind_source(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist"
    config = ContainerConfig(
        name="missing-source",
        image=Image("redis:7-alpine"),
        dockerfile=None,
        dockerfile_target="",
        stop=True,
        volumes=[Volume(f"bind:rw:{missing}:/data")],
    )
    config.runnable_image = Mock(id="image-id", short_id="image")
    client = Mock()

    with patch("tox_docker.plugin.docker_module.from_env", return_value=client):
        with pytest.raises(ValueError, match="Volume source .* does not exist"):
            docker_run(config, {}, "integration")

    client.containers.run.assert_not_called()
