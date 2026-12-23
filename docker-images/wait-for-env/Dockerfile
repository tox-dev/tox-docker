# Image for testing write_env_file: the service starts only after
# tox-docker writes /tmp/tox-docker.env with the mapped host and port.
FROM ubuntu:24.04

RUN apt-get update \
    && apt-get install -y --no-install-recommends netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

COPY run.sh /run.sh

EXPOSE 1234/tcp
CMD ["/run.sh"]
