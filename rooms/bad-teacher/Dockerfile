# Bad Teacher: The mail robot of a school learns by itself.
FROM pwnlabs/room-base:latest

COPY app.py filter.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
