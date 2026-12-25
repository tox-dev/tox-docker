===============
 Configuration
===============

Each docker container you want to run must be configured via a
``[docker:container-name]`` section. The ``container-name`` is a name you
choose which must start with a letter and consist of only letters, numbers,
dots, hyphens, and underscores. Each ``[docker:container-name]`` section must
contain at least an ``image`` directive, which must name a `Docker image
<https://docs.docker.com/glossary/#image>`__ as you'd pass to ``docker
run``; or a ``build`` directive, containing the path to a `Dockerfile
<https://docs.docker.com/glossary/#dockerfile>`__ as you'd pass to
``docker build``::

    [docker:db]
    image = postgres:9-alpine

    # OR

    [docker:app]
    dockerfile = {toxinidir}/Dockerfile

Then, in your ``[testenv]``, use the ``docker`` directive to list containers
you wish to run during those tests::

    [testenv]
    docker =
        db
    commands = ...

The ``[docker:container-name]`` section may contain the following directives:

``image``
    The `Docker image <https://docs.docker.com/glossary/#image>`__ to run.
    This value is passed directly to Docker, and may be of any of the forms
    that Docker accepts in eg ``docker run``. One of ``image`` or
    ``dockerfile`` is required.

``dockerfile``
    Path to a `Dockerfile <https://docs.docker.com/glossary/#dockerfile>`__
    to build and run. One of ``dockerfile`` or ``image`` is required.

``dockerfile_target``
    Name of the build-stage to build in a multi-stage Dockerfile. An error
    is raised if ``dockerfile_target`` is set without ``dockerfile`` set.

``environment``
    A multi-line list of ``KEY=value`` settings which are used to set
    environment variables for the container. The variables are only available
    to the container, not to other containers or the test environment.

``expose``
    A multi-line list of port mapping specifications, as
    ``ENV_VAR=CONTAINER_PORT/PROTO``, where ``PROTO`` is ``tcp`` or ``udp``.
    Within the testenv, the environment variable ``ENV_VAR`` will contain the
    port number to connect to the docker container's ``EXPOSE``\ d port. If
    ``expose`` is specified, only the listed ports will have environment
    variables created for them.

    If ``expose`` is not specified, all the container's ``EXPOSE``\ d ports
    are made available (equivalent to ``docker run -P ...``) using default
    environment variable names of the form
    ``<container-name>_<port-number>_<protocol>_PORT`` (eg ``NGINX_80_TCP_PORT``
    or ``TELEGRAF_8092_UDP_PORT``), with the container name and protocol
    converted to upper case, and non-alphanumeric characters replaced with an
    underscore (``_``).

``host_var``
    The name of an environment variable that will contain the hostname or IP
    address to use to communicate with the container. Defaults to
    ``<container_name>_HOST`` if not set, with the container name converted to
    upper case, and non-alphanumeric characters replaced with an underscore
    (``_``).

``write_env_file``
    Absolute path to a file inside the container, with no ``.`` or ``..``
    parts, where tox-docker writes the same host and port variables that it
    exports to the testenv, for example ``/path/to/tox-docker.env``. The
    file is a list of ``export NAME=value`` lines, so a shell can load it
    with ``. /path/to/tox-docker.env``. If unset, no file is written.

    The parent directory must already exist in the container. tox-docker
    does not create it. If Docker cannot write the file, the run fails with
    an error that names the container and the path.

    Docker assigns ephemeral host ports when the container starts, so those
    values cannot be placed in the container ``environment`` beforehand.
    A service that must advertise its public address at startup, such as
    Kafka, can wait for this file, then start. ``write_env_file`` does not
    change the container command: the image must wait for the file itself,
    typically with a custom Dockerfile::

        # Dockerfile
        FROM confluentinc/cp-kafka:8.3.2
        CMD ["sh", "-c", "while [ ! -f /tmp/tox-docker.env ]; do sleep 0.1; done; . /tmp/tox-docker.env; export KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://$KAFKA_HOST:$KAFKA_9092_TCP_PORT; exec /etc/confluent/docker/run"]

        # tox.ini
        [docker:kafka]
        dockerfile = {toxinidir}/Dockerfile
        write_env_file = /tmp/tox-docker.env

    The file uses the same variable names as the testenv. If ``expose`` is
    set, those names are used instead of the defaults. The file is written
    before health checks run. A health check that talks to the service
    should tolerate the wait loop, for example with
    ``healthcheck_start_period``.

``links``
    A multi-line list of `container links
    <https://docs.docker.com/network/links/>`__, as ``other-container-name``
    or ``other-container-name:alias``. If no alias is given, the
    ``other-container-name`` is used. Within the container, the ``EXPOSE``\ d
    ports of the other container will be available via the alias as hostname.

    When using links, you must specify containers in the correct start order
    in the ``docker`` directive of your testenv -- tox-docker does not attempt
    to resolve a valid start order.

``volumes``
    A multi-line list of `volumes
    <https://docs.docker.com/storage/volumes/>`__ to make available to the
    container, as ``<type>:<options>:[<outside_path>:]<inside_path>``.
    The ``type`` must be ``bind`` or ``tmpfs``, and ``options`` must start
    with ``rw`` (read-write) or ``ro`` (read-only). Both paths must be
    absolute.

    For ``bind``, ``outside_path`` is required and must exist on the host
    system, eg ``bind:ro:/srv/fixtures:/fixtures``.

    For ``tmpfs``, omit ``outside_path``. You may add ``size`` and ``mode``
    after the access mode as ``key=value`` pairs, separated by ``;``, eg
    ``tmpfs:rw;size=64m;mode=1777:/tmp``. ``size`` is in bytes, or with a
    ``k``, ``m``, or ``g`` suffix; ``mode`` is octal. If they're omitted,
    Docker's defaults apply. A ``tmpfs`` mount is kept in memory and
    discarded when the container is removed.

``healthcheck_cmd``, ``healthcheck_interval``, ``healthcheck_retries``, ``healthcheck_start_period``, ``healthcheck_timeout``
    These set or customize parameters of the container `health check
    <https://docs.docker.com/engine/reference/builder/#healthcheck>`__. The
    ``healthcheck_interval``, ``healthcheck_start_period``, and
    ``healthcheck_timeout`` are specified as a number of seconds.
    ``healthcheck_cmd`` is an argv list which must name a command and
    arguments that can be run within the container; if not specified, any
    health check built in to the container is used.

    If any healthcheck parameters are defined, tox-docker will delay the
    test run until the container reports healthy, and will fail the test
    run if it never does so (within the parameters specified). When the
    health check fails, the error includes the most recent output from the
    failing check, if it printed any.

Example
-------

.. code-block:: ini

    [testenv:integration-tests]
    deps = pytest
    commands = py.test {toxinidir}/tests
    docker =
        db
        appserv

    [docker:db]
    image = postgres:11-alpine
    # Environment variables are passed to the container. They are only
    # available to that container, and not to the testenv, other
    # containers, or as replacements in other parts of tox.ini
    environment =
        POSTGRES_PASSWORD=hunter2
        POSTGRES_USER=dbuser
        POSTGRES_DB=tox_test_db
    # The healthcheck ensures that tox-docker won't run tests until the
    # container is up and the command finishes with exit code 0 (success)
    healthcheck_cmd = PGPASSWORD=$POSTGRES_PASSWORD psql \
        --user=$POSTGRES_USER --dbname=$POSTGRES_DB \
        --host=127.0.0.1 --quiet --no-align --tuples-only \
        -1 --command="SELECT 1"
    healthcheck_timeout = 1
    healthcheck_retries = 30
    healthcheck_interval = 1
    healthcheck_start_period = 1
    # Configure a bind-mounted volume on the host to store Postgres' data and
    # a tmpfs mount at /tmp/
    # NOTE: this is included for demonstration purposes of tox-docker's
    # volume capability; you probably _don't_ want to do this for real
    # testing use cases, as this could persist data between test runs
    volumes =
        bind:rw:/my/own/datadir:/var/lib/postgresql/data
        tmpfs:rw;size=64m;mode=1777:/tmp

    [docker:appserv]
    # You can use any value that `docker run` would accept as the image
    image = your-registry.example.org:1234/your-appserv
    # Within the appserv container, host "db" is linked to the postgres container
    links =
        db:db
    # Expose ports to the testenv
    expose =
        APP_HTTP_PORT=8080/tcp
