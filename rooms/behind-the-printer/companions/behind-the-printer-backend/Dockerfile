# The file server that stands behind the printer. Only the printer can reach it, so it asks for no
# password. A companion image (no room.json): the room puts it behind the main container.
FROM python:3.12-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir Flask==3.1.0 && adduser -D inner
COPY backend.py ./
USER inner
EXPOSE 8080
CMD ["python", "backend.py"]
