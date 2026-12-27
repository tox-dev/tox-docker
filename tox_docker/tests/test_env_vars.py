import pytest

from tox_docker.config import ContainerConfig, ExposedPort, HostVar, Image
from tox_docker.plugin import escape_env_var, get_port_env_var


def test_escape_env_var() -> None:
    assert (
        escape_env_var("my.private.registry/cat/image")
        == "MY_PRIVATE_REGISTRY_CAT_IMAGE"
    )


def test_get_port_env_var() -> None:
    config = ContainerConfig(
        name="foobar",
        image=Image("foobar"),
        dockerfile=None,
        dockerfile_target="",
        stop=True,
        expose=[
            ExposedPort("CUSTOM_ENV_VAR=1234/tcp"),
        ],
    )

    assert "CUSTOM_ENV_VAR" == get_port_env_var(config, "1234/tcp")

    # fall back to the default name if the port isn't specifically mapped
    assert "FOOBAR_5678_TCP_PORT" == get_port_env_var(config, "5678/tcp")


def test_get_port_env_var_protocol_is_case_insensitive() -> None:
    # the protocol is validated case-insensitively, so "1234/TCP" has to end up
    # as the same port spec docker reports, "1234/tcp"
    config = ContainerConfig(
        name="foobar",
        image=Image("foobar"),
        dockerfile=None,
        dockerfile_target="",
        stop=True,
        expose=[
            ExposedPort("CUSTOM_ENV_VAR=1234/TCP"),
        ],
    )

    exposed = next(iter(config.expose))
    assert "1234/tcp" == exposed.container_port_proto
    assert "CUSTOM_ENV_VAR" == get_port_env_var(config, "1234/tcp")


@pytest.mark.parametrize(
    "name",
    [
        "FOO-BAR",
        "FOO.BAR",
        "FOO BAR",
        "FOO$",
        "1FOO",
        "FOO\n",
    ],
)
def test_expose_rejects_invalid_environment_variable_names(name: str) -> None:
    # re.match() only checks the start of the name, so a name that merely
    # begins with valid characters used to be accepted
    with pytest.raises(ValueError, match="is not a valid environment variable"):
        ExposedPort(f"{name}=1234/tcp")


@pytest.mark.parametrize("name", ["MY-HOST", "MY.HOST", "1HOST", "MY HOST"])
def test_host_var_rejects_invalid_environment_variable_names(name: str) -> None:
    with pytest.raises(ValueError, match="is not a valid environment variable"):
        HostVar(name)


@pytest.mark.parametrize("name", ["CUSTOM_ENV_VAR", "_PRIVATE", "PORT_8080"])
def test_valid_environment_variable_names_are_accepted(name: str) -> None:
    assert ExposedPort(f"{name}=1234/tcp").env_var == name
    assert HostVar(name).host_var == name
