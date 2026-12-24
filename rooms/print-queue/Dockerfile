# Print Queue: The Kestrel 4100 on the third floor has a little web panel.
FROM pwnlabs/room-base:latest

COPY app.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
