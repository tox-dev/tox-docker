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
