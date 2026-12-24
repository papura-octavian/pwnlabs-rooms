# Tiny Machine: TINY-1 is an invented processor with one 8-bit accumulator and seven instructions.
FROM pwnlabs/room-base:latest

COPY app.py vm.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
