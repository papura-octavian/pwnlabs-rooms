# Coffee Shop Wi-Fi: Slow Bean has good coffee, soft chairs and Wi-Fi without a password.
FROM pwnlabs/room-base:latest

COPY app.py capture.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
