============
 tox-docker
============

A `tox <https://tox.wiki/en/latest/>`__ plugin which runs one or more `Docker
<https://www.docker.com/>`__ containers during the test run.

Links: `Source Code <https://github.com/tox-dev/tox-docker>`__ |
`Documentation <https://tox-docker.readthedocs.io/en/latest/>`__

.. image:: https://github.com/tox-dev/tox-docker/actions/workflows/ci.yml/badge.svg?branch=master
   :target: https://github.com/tox-dev/tox-docker/actions/workflows/ci.yml
   :alt: Build Status

Install with: ``pip install tox-docker``

Each docker container you want to run must be configured via a
``[docker:container-name]`` section. The ``container-name`` is a name you choose
which must start with a letter and consist of only letters, numbers, dots,
hyphens, and underscores. Each ``[docker:container-name]`` section must contain
at least an ``image`` directive, which must name a `Docker image
<https://docs.docker.com/glossary/#image>`__ as you'd pass to ``docker run``; or
a ``build`` directive, containing the path to a `Dockerfile
<https://docs.docker.com/glossary/#dockerfile>`__ as you'd pass to ``docker
build``::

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

All of the configuration options, and a complete example, are in the
`documentation <https://tox-docker.readthedocs.io/en/latest>`__.
