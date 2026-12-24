# Poisoned Library: In the mountain village of Hohenau hikers ask Alma, a language model next to the notice board.
FROM pwnlabs/room-base:latest

COPY app.py village.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
