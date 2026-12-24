# Picture Perfect: Entry 17 won the contest for wild birds.
FROM pwnlabs/room-base:latest

COPY app.py ./
COPY templates ./templates
# Draws the photo and writes its EXIF data.
RUN pip install --no-cache-dir pillow==11.0.0 piexif==1.1.3

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
