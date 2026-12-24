# PwnPad Pro: a Reverse training room (key generator for a license check).

# Stage 1: compile the program players download. The compiler stays in this stage
# and never reaches the lab container.
FROM debian:bookworm-slim AS build
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY pwnpad.c .
# -O0 keeps the code close to the source (easy to read in a decompiler);
# -s strips the symbols, so function names are not given away.
RUN gcc -O0 -s -Wall -Wextra -o pwnpad pwnpad.c

# Stage 2: the activation portal that runs in the lab.
FROM pwnlabs/room-base:latest

COPY app.py .
COPY templates ./templates
COPY --from=build /src/pwnpad ./pwnpad

# Run as a non-root user; the platform also strips all Linux capabilities and
# forbids gaining new ones, so the app must bind a port above 1024.
RUN adduser -D pwnpad
USER pwnpad

EXPOSE 8351
CMD ["python", "app.py"]
