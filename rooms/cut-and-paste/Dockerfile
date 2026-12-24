# Cut and Paste: The Glue Club makes a paper magazine with scissors and too much coffee.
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
