# The Robot Did It: Tidebridge Travel has an AI assistant that reads mails, looks for hotels and opens documents, all by itself.
FROM pwnlabs/room-base:latest

COPY app.py case.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
