# Parcel Duel: two players, two copies of the same website. This image is the arena; each
# player's code runs in its own pwnlabs/code-runner companion.
FROM pwnlabs/room-base:latest

COPY app.py duel.py visitors.py target_app.py ./
COPY templates ./templates

# Non-root, on ports above 1024: the platform strips all Linux capabilities.
RUN adduser -D arena
USER arena

EXPOSE 8360 8361
CMD ["python", "app.py"]
