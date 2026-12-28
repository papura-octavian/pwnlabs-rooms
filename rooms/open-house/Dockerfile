# Open House: an old library machine with a website, a file server for guests and a console on an unusual port.
FROM pwnlabs/room-base:latest

RUN pip install --no-cache-dir pyftpdlib==2.0.1

COPY app.py ./
COPY templates ./templates

# Not root: Docker lets every program use the ports below 1024 of its own container.
RUN adduser -D player
USER player

EXPOSE 21 80 47110 50021
CMD ["python", "app.py"]
