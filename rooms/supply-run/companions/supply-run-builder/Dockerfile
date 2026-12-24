# The build server. Every few seconds it installs the newest version of its dependency from the internal
# registry and runs that package's install step. Companion image (no room.json).
FROM python:3.12-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY builder.py ./
RUN adduser -D builder
USER builder
CMD ["python", "builder.py"]
