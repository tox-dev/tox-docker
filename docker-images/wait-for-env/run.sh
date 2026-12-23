#!/bin/sh
while [ ! -f /tmp/tox-docker.env ]; do
    sleep 0.1
done
. /tmp/tox-docker.env
exec nc -kvl 1234
