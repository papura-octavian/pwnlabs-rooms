# Noise Floor: A university has one login page and one night watch, who has stopped reading the alerts: too many of them were about somebody who forgot a password after a holiday.
FROM pwnlabs/room-base:latest

COPY app.py traffic.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
