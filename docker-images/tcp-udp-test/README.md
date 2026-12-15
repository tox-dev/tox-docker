# tcp-udp-test

A Docker image to test tox-docker's port mapping and container links.

The container listens on TCP port 1234 and UDP port 5678 with netcat, and
prints whatever it receives to the container log. It also includes `nc`, so
tests can use it as a client to connect to other containers.

Based on [sashimi3/tcp-udp-test](https://github.com/sashimi3/tcp-udp-test),
which no longer works on current Ubuntu images, since they don't include
netcat.
