# Seven Locks: In an old tower every door has a guard, and every guard knows the word for their door.
FROM pwnlabs/room-base:latest

COPY app.py guards.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
