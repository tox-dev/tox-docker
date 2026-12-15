from typing import Dict, List, Mapping, Optional, Tuple
from unittest.mock import patch

from docker.errors import ImageNotFound
import pytest

from tox_docker.config import ContainerConfig, Image
from tox_docker.plugin import docker_pull

SAMPLE_DIGEST = (
    "sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
)


class _FakeImageStore:
    """Stateful fake mimicking Docker's local image cache and pull API."""

    def __init__(self, local_images: Optional[Mapping[str, object]] = None) -> None:
        self.local_images: Dict[str, object] = dict(local_images or {})
        self.pulls: List[Tuple[str, Optional[str]]] = []

    def get(self, ref: str) -> object:
        if ref not in self.local_images:
            raise ImageNotFound(ref)
        return self.local_images[ref]

    def pull(self, repository: str, tag: Optional[str] = None) -> object:
        if tag and tag.startswith("sha256:"):
            if ":" in repository.rsplit("/", 1)[-1]:
                raise ValueError(f"Repository {repository!r} must not include a tag")
            canonical_ref = f"{repository}@{tag}"
        elif tag:
            canonical_ref = f"{repository}:{tag}"
        else:
            canonical_ref = repository
        self.pulls.append((repository, tag))
        image = object()
        self.local_images[canonical_ref] = image
        return image


class _FakeDockerClient:
    __slots__ = ("images",)

    def __init__(self, images: _FakeImageStore) -> None:
        self.images = images


def test_it_parses_name_and_tag() -> None:
    i = Image("nginx:latest")
    assert i.name == "nginx"
    assert i.tag == "latest"
    assert i.digest is None
    assert str(i) == "nginx:latest"


def test_it_defaults_tag_to_None() -> None:
    i = Image("nginx")
    assert i.name == "nginx"
    assert i.tag is None
    assert i.digest is None
    assert str(i) == "nginx"


def test_it_parses_registry_url_into_name() -> None:
    i = Image("docker.io/toxdocker/healthcheck:latest")
    assert i.name == "docker.io/toxdocker/healthcheck"
    assert i.tag == "latest"
    assert i.digest is None


def test_it_allows_port_in_registry_url() -> None:
    i = Image("private-registry:5000/namespace/image-name:1.0.0")
    assert i.name == "private-registry:5000/namespace/image-name"
    assert i.tag == "1.0.0"
    assert i.digest is None


def test_it_allows_port_in_registry_url_without_tag() -> None:
    i = Image("private-registry:5000/namespace/image-name")
    assert i.name == "private-registry:5000/namespace/image-name"
    assert i.tag is None
    assert i.digest is None


@pytest.mark.parametrize(
    "config_line, expected_name, expected_tag, expected_digest",
    [
        (
            f"postgres@{SAMPLE_DIGEST}",
            "postgres",
            None,
            SAMPLE_DIGEST,
        ),
        (
            f"postgres:16-alpine@{SAMPLE_DIGEST}",
            "postgres",
            "16-alpine",
            SAMPLE_DIGEST,
        ),
        (
            f"docker.io/toxdocker/healthcheck@{SAMPLE_DIGEST}",
            "docker.io/toxdocker/healthcheck",
            None,
            SAMPLE_DIGEST,
        ),
        (
            f"ghcr.io/org/repo:1.0.0@{SAMPLE_DIGEST}",
            "ghcr.io/org/repo",
            "1.0.0",
            SAMPLE_DIGEST,
        ),
        (
            f"private-registry:5000/namespace/image-name@{SAMPLE_DIGEST}",
            "private-registry:5000/namespace/image-name",
            None,
            SAMPLE_DIGEST,
        ),
        (
            f"private-registry:5000/namespace/image-name:1.0.0@{SAMPLE_DIGEST}",
            "private-registry:5000/namespace/image-name",
            "1.0.0",
            SAMPLE_DIGEST,
        ),
    ],
)
def test_it_parses_digest_references(
    config_line: str,
    expected_name: str,
    expected_tag: Optional[str],
    expected_digest: str,
) -> None:
    i = Image(config_line)
    assert i.name == expected_name
    assert i.tag == expected_tag
    assert i.digest == expected_digest
    assert str(i) == config_line
    assert repr(i) == repr(config_line)


@pytest.mark.parametrize(
    "bad_image",
    [
        "",
        ":latest",
        f"@{SAMPLE_DIGEST}",
        "registry.io/",
        f"registry.io/@{SAMPLE_DIGEST}",
        "nginx:",
        f"nginx:@{SAMPLE_DIGEST}",
        "nginx@",
        "nginx@sha256:",
        "nginx@sha256:" + "a" * 63,
        "nginx@sha256:" + "a" * 65,
        "nginx@sha256:" + "g" * 64,
        "nginx@sha256:" + "A" * 64,
        "nginx@md5:" + "a" * 32,
        f"nginx@{SAMPLE_DIGEST}:latest",
        f"nginx@{SAMPLE_DIGEST}@{SAMPLE_DIGEST}",
        "nginx\n",
    ],
)
def test_it_rejects_invalid_image_names(bad_image: str) -> None:
    with pytest.raises(ValueError, match="is not a valid image name"):
        Image(bad_image)


@pytest.mark.parametrize(
    "image_spec, expected_ref, expected_pull_name, expected_pull_tag",
    [
        ("nginx", "nginx", "nginx", None),
        ("nginx:1.25", "nginx:1.25", "nginx", "1.25"),
        (
            f"postgres@{SAMPLE_DIGEST}",
            f"postgres@{SAMPLE_DIGEST}",
            "postgres",
            SAMPLE_DIGEST,
        ),
        (
            f"postgres:16-alpine@{SAMPLE_DIGEST}",
            f"postgres@{SAMPLE_DIGEST}",
            "postgres",
            SAMPLE_DIGEST,
        ),
        (
            f"private-registry:5000/ns/app:1.0@{SAMPLE_DIGEST}",
            f"private-registry:5000/ns/app@{SAMPLE_DIGEST}",
            "private-registry:5000/ns/app",
            SAMPLE_DIGEST,
        ),
    ],
)
def test_docker_pull_uses_digest_when_present(
    image_spec: str,
    expected_ref: str,
    expected_pull_name: str,
    expected_pull_tag: Optional[str],
) -> None:
    store = _FakeImageStore()
    client = _FakeDockerClient(store)

    config = ContainerConfig(
        name="db",
        image=Image(image_spec),
        dockerfile=None,
        dockerfile_target="",
        stop=True,
    )

    with patch("tox_docker.plugin.docker_module.from_env", return_value=client):
        docker_pull(config)

    assert expected_ref in store.local_images
    assert config.runnable_image is store.local_images[expected_ref]
    assert store.pulls == [(expected_pull_name, expected_pull_tag)]


@pytest.mark.parametrize(
    "image_spec, cached_ref",
    [
        ("nginx:1.25", "nginx:1.25"),
        (f"postgres@{SAMPLE_DIGEST}", f"postgres@{SAMPLE_DIGEST}"),
        (f"postgres:16-alpine@{SAMPLE_DIGEST}", f"postgres@{SAMPLE_DIGEST}"),
    ],
)
def test_docker_pull_skips_pull_when_image_is_cached(
    image_spec: str, cached_ref: str
) -> None:
    cached_image = object()
    store = _FakeImageStore(local_images={cached_ref: cached_image})
    client = _FakeDockerClient(store)

    config = ContainerConfig(
        name="db",
        image=Image(image_spec),
        dockerfile=None,
        dockerfile_target="",
        stop=True,
    )

    with patch("tox_docker.plugin.docker_module.from_env", return_value=client):
        docker_pull(config)

    assert store.pulls == []
    assert config.runnable_image is cached_image
