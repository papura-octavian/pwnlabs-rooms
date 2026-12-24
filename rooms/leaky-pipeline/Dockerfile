# Leaky Pipeline: Four volunteers keep the timetable of the island ferries.
FROM pwnlabs/room-base:latest

COPY app.py repo.py ./
COPY templates ./templates
# Reads the pipeline file.
RUN pip install --no-cache-dir pyyaml==6.0.2

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
