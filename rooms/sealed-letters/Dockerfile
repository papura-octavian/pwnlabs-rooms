# Sealed Letters: talks with an AI assistant are encrypted, and still give their secret away.
FROM pwnlabs/room-base:latest

COPY app.py quill.py wire.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
