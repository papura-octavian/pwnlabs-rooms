# Cloud Nine: a balloon company whose website fetches any picture, and the cloud account behind it.
FROM pwnlabs/room-base:latest

COPY app.py cloud.py company.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
