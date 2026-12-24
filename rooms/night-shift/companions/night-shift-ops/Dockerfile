# The operations dashboard inside the closed network. It draws a map of the other machines. Companion image.
FROM python:3.12-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir Flask==3.1.0 && adduser -D inner
COPY ops.py ./
USER inner
EXPOSE 8080
CMD ["python", "ops.py"]
