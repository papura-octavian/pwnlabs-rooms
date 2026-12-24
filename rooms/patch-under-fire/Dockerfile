# Patch Under Fire: a defence room. This image is the arena (editor, referee, attacker);
# the player's code runs in the pwnlabs/code-runner companion container.
FROM pwnlabs/room-base:latest

COPY app.py battle.py target_app.py ./
COPY templates ./templates

# Non-root, on a port above 1024: the platform strips all Linux capabilities.
RUN adduser -D arena
USER arena

EXPOSE 8352
CMD ["python", "app.py"]
