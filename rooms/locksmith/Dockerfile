# Locksmith: Four hundred years of locks stand in the glass cases of the Lock Museum.
FROM pwnlabs/room-base:latest

COPY app.py inspector.py login_app.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
