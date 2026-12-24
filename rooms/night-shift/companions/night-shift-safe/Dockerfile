# The document safe, on a quiet port deep in the closed network. Companion image.
FROM python:3.12-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir Flask==3.1.0 && adduser -D inner
COPY safe.py ./
USER inner
EXPOSE 9099
CMD ["python", "safe.py"]
