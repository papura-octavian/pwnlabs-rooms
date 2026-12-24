# Dependency Hell: The ticket kiosk of the planetarium has run for three years without an update, because the last person who tried one had to stay until midnight.
FROM pwnlabs/room-base:latest

COPY app.py packages.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
