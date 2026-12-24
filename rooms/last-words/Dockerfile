# Last Words: At the Hollin Hill observatory three astronomers wrote a discovery into the observation book, a file on the computer under the dome.
FROM pwnlabs/room-base:latest

COPY app.py evidence.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
