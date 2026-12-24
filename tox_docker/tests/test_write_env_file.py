import os
import shlex

import pytest

from tox_docker.config import ContainerConfig, Image
from tox_docker.plugin import docker_write_env_file, format_env_file
from tox_docker.tests.util import find_container

# [docker:wait-for-env] asks tox-docker to write this path
ENV_FILE = "/tmp/tox-docker.env"


def test_format_env_file_is_sourceable() -> None:
    content = format_env_file(
        {"KAFKA_9092_TCP_PORT": "34567", "KAFKA_HOST": "172.17.0.1"}
    )
    assert content == (
        "export KAFKA_9092_TCP_PORT=34567\n" "export KAFKA_HOST=172.17.0.1\n"
    )


def test_env_file_is_written_when_requested() -> None:
    container = find_container("wait-for-env")
    result = container.exec_run(["cat", ENV_FILE])
    assert result.exit_code == 0
    written = result.output.decode()

    host = os.environ["WAIT_FOR_ENV_HOST"]
    port = os.environ["WAIT_FOR_ENV_PORT"]
    values: dict[str, str] = {}
    for line in written.splitlines():
        tokens = shlex.split(line)
        if not tokens:
            continue
        assert tokens[0] == "export"
        assert len(tokens) == 2
        name, separator, value = tokens[1].partition("=")
        assert separator == "="
        values[name] = value
    assert values["WAIT_FOR_ENV_HOST"] == host
    assert values["WAIT_FOR_ENV_PORT"] == port

    published = container.attrs["NetworkSettings"]["Ports"]["1234/tcp"]
    assert any(spec["HostPort"] == port for spec in published)


def test_write_env_file_missing_directory_names_container_and_path() -> None:
    container = find_container("wait-for-env")
    config = ContainerConfig(
        name="wait-for-env",
        image=Image("wait-for-env"),
        dockerfile=None,
        dockerfile_target="",
        stop=True,
        write_env_file="/missing/tox-docker.env",
    )

    with pytest.raises(
        RuntimeError,
        match="failed to write '/missing/tox-docker.env' into 'wait-for-env'",
    ):
        docker_write_env_file(config, container)

    missing = container.exec_run(["test", "-d", "/missing"])
    assert missing.exit_code != 0
