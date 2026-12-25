# Image for testing write_env_file: the service starts only after
# tox-docker writes the configured env file with the mapped host and port.
FROM alpine:3.23

COPY run.sh /run.sh

EXPOSE 1234/tcp
CMD ["/run.sh"]
