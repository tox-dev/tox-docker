# wait-for-env

A Docker image to test tox-docker's `write_env_file` support.

The container waits until `/tmp/tox-docker.env` exists, sources it, and
only then listens on TCP port 1234. The integration config sets
`write_env_file` to that path. If tox-docker never writes the file, the
health check never succeeds.
