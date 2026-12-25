# Aftermath: the morning after a break-in at a clinic. Read the log, shut the attacker out and close the hole.
FROM pwnlabs/room-base:latest

COPY app.py incident.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
