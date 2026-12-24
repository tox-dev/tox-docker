#!/bin/sh
while [ ! -f /tmp/tox-docker.env ]; do
    sleep 0.1
done
. /tmp/tox-docker.env

while true; do
    nc -l -p 1234
done
