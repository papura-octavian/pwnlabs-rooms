# Over-Helpful Agent: Mira works at the loan desk of the Museum of Small Things.
FROM pwnlabs/room-base:latest

COPY app.py desk.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
