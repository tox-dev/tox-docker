============
 tox-docker
============

A `tox <https://tox.wiki/en/latest/>`__ plugin which runs one or
more `Docker <https://www.docker.com/>`__ containers during the test run.

Usage and Installation
----------------------

tox loads all plugins automatically. To use tox-docker, ``pip install`` it
into the same Python environment as you install tox into, whether that's a
virtualenv, etc.

You do not need to do anything special when running tox to invoke
tox-docker, however you do need to configure your project to configure
docker containers (see :doc:`configuration`).

Version Compatibility
---------------------

Tox-docker requires tox to be run in Python 3.11 or newer, and requires tox
version 4 or newer. Older versions of tox-docker may work with older
versions of Python or tox, but these configurations are no longer supported.

.. toctree::
   :maxdepth: 1

   configuration
   running
   upgrading
   development
   scope
   changelog
