# Ghost Writer: a school trusts a detector of essays written by AI, and it can be fooled both ways.
FROM pwnlabs/room-base:latest

COPY app.py essays.py honestink.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
