# Deleted, Not Gone: The silver cup of the Oakhurst Chess Club disappeared from a locked cabinet.
FROM pwnlabs/room-base:latest

COPY app.py ./
COPY templates ./templates
# Draws the photo.
RUN pip install --no-cache-dir pillow==11.0.0

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
