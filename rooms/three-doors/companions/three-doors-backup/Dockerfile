# The backup server. It trusts a token that lives in the website's database. Companion image.
FROM python:3.12-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir Flask==3.1.0 && adduser -D inner
COPY backup.py ./
USER inner
EXPOSE 8080
CMD ["python", "backup.py"]
