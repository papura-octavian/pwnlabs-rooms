# Firewall Friday: Last Friday, in the middle of the second act, all seats of the Marlow Theatre were suddenly sold to nobody.
FROM pwnlabs/room-base:latest

COPY app.py evening.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
