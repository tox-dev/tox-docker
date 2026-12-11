# Based on the tcp-udp-test image by sashimi3 (ksdn117 on Docker Hub):
# https://github.com/sashimi3/tcp-udp-test/blob/09b00c1372d591c356493bbb310e9d33a02f27e8/Dockerfile

FROM ubuntu:24.04

# the ubuntu base image no longer includes netcat; tests also run nc as a
# client inside this container, to check container links
RUN apt-get update \
    && apt-get install -y --no-install-recommends netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

COPY run.sh /run.sh

EXPOSE 1234/tcp 5678/udp
CMD ["/run.sh"]
