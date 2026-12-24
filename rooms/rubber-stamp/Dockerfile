# Rubber Stamp: prompt injection against an AI agent with tools, then its containment.
# The language model is not in this image: the platform passes its address. The player's guard
# runs in the pwnlabs/code-runner companion container.
FROM pwnlabs/room-base:latest

COPY app.py agent.py ai.py audit.py guard.py guard_server.py ./
COPY templates ./templates

# Non-root, on a port above 1024: the platform strips all Linux capabilities.
RUN adduser -D clerk
USER clerk

EXPOSE 8354
CMD ["python", "app.py"]
