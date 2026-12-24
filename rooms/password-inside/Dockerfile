# Password Inside: Marlin Draw 3 is an old drawing program that still asks for a license key.
# Compile the program the player downloads; the compiler stays in a throwaway stage.
FROM debian:bookworm-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY activate.c .
RUN gcc -O0 -o activate activate.c

FROM pwnlabs/room-base:latest

COPY app.py ./
COPY templates ./templates
COPY --from=build /src/activate ./activate

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
