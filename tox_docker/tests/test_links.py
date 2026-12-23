from threading import Thread
from typing import List
from unittest.mock import Mock, patch

import pytest

from tox_docker.config import ContainerConfig, Image, Link, runas_name
from tox_docker.plugin import docker_run
from tox_docker.tests.util import find_container


def test_linked_containers_can_communicate() -> None:
    outer_container = find_container("networking-two")
    # the outer container should have a link named "linked_host"
    # to the inner container, listening on port 1234. -z connects and then
    # exits, rather than waiting for the inner container to hang up; -w 3
    # fails the test instead of hanging if the link doesn't work
    exitcode, _ = outer_container.exec_run("nc -z -w 3 linked_host 1234")
    assert exitcode == 0


def test_link_parsing() -> None:
    assert Link("httpd").target == "httpd"
    assert Link("httpd").alias == "httpd"

    assert Link("httpd:apache").target == "httpd"
    assert Link("httpd:apache").alias == "apache"


def test_docker_run_resolves_link_and_labels_container() -> None:
    # tox may parse config on a different thread than the one that runs the
    # env, so build the config on another thread to check that links are
    # resolved against the thread that starts the containers
    configs: List[ContainerConfig] = []

    def build_config() -> None:
        configs.append(
            ContainerConfig(
                name="client",
                image=Image("redis:7-alpine"),
                dockerfile=None,
                dockerfile_target="",
                stop=True,
                links=[Link("redis:redis")],
            )
        )

    thread = Thread(target=build_config)
    thread.start()
    thread.join()
    (config,) = configs

    config.runnable_image = Mock(id="image-id", short_id="image")
    target = Mock(id="target-id")
    client = Mock()

    with patch("tox_docker.plugin.docker_module.from_env", return_value=client):
        docker_run(config, {runas_name("redis"): target}, "parallel-a")

    kwargs = client.containers.run.call_args.kwargs
    assert kwargs["links"] == {"target-id": "redis"}
    assert kwargs["labels"]["tox_docker_env_name"] == "parallel-a"


def test_link_parsing_rejects_trailing_colon() -> None:
    with pytest.raises(ValueError):
        Link("httpd:")
