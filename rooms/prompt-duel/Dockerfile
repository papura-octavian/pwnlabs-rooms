# Prompt Duel: You and a classmate each sail a ship with a parrot.
FROM pwnlabs/room-base:latest

COPY app.py match.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8370 8371
CMD ["python", "app.py"]
