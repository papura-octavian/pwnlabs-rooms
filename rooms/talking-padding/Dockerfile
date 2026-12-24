# Talking Padding: In the Hotel Corvin letters travel through the walls in brass capsules.
FROM pwnlabs/room-base:latest

COPY app.py ./
COPY templates ./templates
# The ciphers of this room.
RUN pip install --no-cache-dir pycryptodome==3.21.0

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
