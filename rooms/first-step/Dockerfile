# First Step: Sunset Post lets you make a postcard online: you give the address of a picture, and the shop's server fetches it to show you a preview.
FROM pwnlabs/room-base:latest

COPY app.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
