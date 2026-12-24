# One Byte Too Many: The login of an old building door reads your name into a box of sixteen letters and never checks how much you type.
FROM pwnlabs/room-base:latest

COPY app.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
