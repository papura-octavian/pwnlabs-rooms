# Two Front Doors: The Hotel Meridian has a doorman who takes every guest's message and passes it to the house through one speaking tube, one guest after another.
FROM pwnlabs/room-base:latest

COPY app.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
