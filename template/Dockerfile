# pwnlabs/room-base has Python 3.12, Flask and the pwnlabs page style. You can start from any
# other public image too, for example php:8.3-cli-alpine or node:22-alpine.
FROM pwnlabs/room-base:latest

COPY app.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D shop
USER shop

EXPOSE 8080
CMD ["python", "app.py"]
