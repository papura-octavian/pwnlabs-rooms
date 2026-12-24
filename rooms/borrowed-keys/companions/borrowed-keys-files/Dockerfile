# An open file share with no password, reachable only from inside the network. Companion image.
FROM python:3.12-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir Flask==3.1.0 && adduser -D inner
COPY files.py ./
USER inner
EXPOSE 8080
CMD ["python", "files.py"]
