============
 Change Log
============

* 6.0.1 (unreleased)
    * Reject invalid environment variable names in ``expose`` and
      ``host_var`` (thanks @romilp619)
* 6.0.0
    * Removed support for Python 3.10 and earlier
    * Moved CI from Azure Pipelines to GitHub Actions
    * Added support for digest-pinned images, eg ``postgres@sha256:...``
      (thanks @cosmoh8sgrass)
    * Added the failing check's output to the error when a health check fails
      (thanks @businessdeveloper69)
    * Removed already-started containers when a later container fails to
      start (thanks @vinilpolepalli)
    * Normalize case handling in ``expose`` so that eg ``5432/TCP`` is accepted
      if the protocol is written in upper case (thanks @Eruditi)
    * Fixed parallel runs (``tox -p``) of environments that use the same
      containers (thanks @sourenaraya)
    * Added support for ``tmpfs`` volumes (thanks @sourenaraya)
    * Added ``write_env_file`` to write host and port variables into the
      container (thanks @settlermine)
* 5.0.1
    * Corrected link & typos in README (thanks @kurtmckee)
    * Removed redundant seed-isort-config precommit hook (thanks @kurtmckee)
    * Fixed CI on Python 3.12
    * Added a Project Scope page to the documentation
    * Fixed ``KeyError: 'Gateway'`` on Docker 29 and newer (thanks @altaurog)
* 5.0.0
    * Remove support for tox 3
    * Removed support for Python 3.7 and earlier
    * Remove ``ports``; add ``expose`` and ``host_var``
    * Support ``docker`` (the Python module) 7.x (thanks @jonathangreen)
* 4.1.1
    * Fix typo in README (thanks @akx)
* 4.1.0
    * Drop test support for docker (Python library) 3.x; add test support
      for docker 6.x. Other versions may work, but we only support tested
      versions.
    * Add support for ``dockerfile`` and ``dockerfile_target`` directives
      to build local images
* 4.0.0
    * Support tox 4 as well as tox 3
    * Drop support for Python 3.6
    * Give running containers a unique name to support concurrent & parallel
      tox use cases (thanks @chaitu-tk and @goodtune for inspiration)
    * Add support for image registry URLs that contain a port
* 3.1.0
    * Support docker-py 5.x
* 3.0.0
    * Support tox 3 and newer only
    * Automatically cleans up started docker containers, even if Tox
      encounters an error during the test run (thanks @d9pouces)
* 2.0.0
    * Support Python 3.6 and newer only
    * Move all container configuration to ``[docker:container-name]``
      sections
    * Don't infer container health by pinging TCP ports; only the
      healthcheck indicates a container's health
