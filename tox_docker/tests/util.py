import os

from docker.models.containers import Container
import docker
import pytest


def find_container(instance_name: str) -> Container:
    # TODO: refactor this as a pytest fixture

    # Tests run in a child process of the tox process that started containers.
    pid = str(os.getppid())
    env_name = os.environ.get("TOX_ENV_NAME")
    client = docker.from_env(version="auto")
    for container in client.containers.list():
        labels = container.attrs["Config"].get("Labels") or {}
        if (
            labels.get("tox_docker_container_name") == instance_name
            and labels.get("tox_docker_pid") == pid
            and (env_name is None or labels.get("tox_docker_env_name") == env_name)
        ):
            return container

    pytest.fail(f"No running container for {instance_name!r} from tox process {pid}")
