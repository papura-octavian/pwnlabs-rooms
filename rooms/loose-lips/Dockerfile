# Loose Lips: Harbour Lockers trained a small writing machine on ten years of help desk chats.
FROM pwnlabs/room-base:latest

COPY app.py model.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
