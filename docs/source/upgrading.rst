===========
 Upgrading
===========

Some configuration options were removed:

New in 5.0:

``ports``
    This directive was removed in tox-docker version 5.0. Use ``expose``
    instead. The ability to map a container port to a specific host port was
    completely removed.
