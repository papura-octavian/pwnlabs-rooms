# Packed Lunch: A sample came out of the sandbox.
FROM debian:bookworm-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY sample.c .
RUN gcc -O0 -o sample sample.c

FROM pwnlabs/room-base:latest

COPY app.py ./
COPY templates ./templates
COPY --from=build /src/sample ./sample

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
