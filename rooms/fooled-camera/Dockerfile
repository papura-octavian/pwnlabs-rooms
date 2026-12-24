# Fooled Camera: Farmer Odile bought a door for the hen house with a camera and artificial intelligence.
FROM pwnlabs/room-base:latest

COPY app.py train.py ./
COPY templates ./templates
# The camera goes to school while the image is built.
RUN python train.py

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
