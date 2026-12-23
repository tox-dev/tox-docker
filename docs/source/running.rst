===============
 Running Tests
===============

Command-Line Arguments
----------------------

All Docker container configuration is specified in ``tox.ini``, but some
aspects of tox-docker's behavior can be changed at run-time:

``--docker-dont-stop=CONTAINER``
    After the test run, don't stop & remove the named ``CONTAINER`` --
    leaving the container running allows manual inspection of it, eg via
    ``docker exec ...``. May be specified multiple times to leave several
    containers running.

    If a container fails to start or fails its health check, tox-docker
    removes the containers it already started before reporting the error,
    unless ``--docker-dont-stop`` is set.

Container Naming & Parallel Runs
--------------------------------

Since version 4, tox-docker adds a suffix to the name of running containers,
so that parallel invocations of tox may succeed (eg on a busy CI server).
Environments run in parallel with ``tox -p`` each get their own copy of the
containers they use, even when several environments use the same container.
The details of the name suffix are not specified, and may change in a future
version -- you should not rely on the details of the generated name.

Even with unique container names, parallel runs may still fail, if you map a
static exposed port number for a container (as the tox host will not let two
processes bind the same port).

Environment Variables
---------------------

If you are running in a Docker-in-Docker environment, you can override the
address used for port checking using the environment variable
``TOX_DOCKER_GATEWAY``. This variable should be the hostname or IP address
used to connect to the container.
