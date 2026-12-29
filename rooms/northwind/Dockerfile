# Northwind: a deliberately vulnerable customer portal with twelve flags across it.
# One container, python/Flask + SQLite. A staff member who reads customer messages is a
# separate "clerk" machine (pwnlabs/page-reader), so the stored-XSS flag needs a real browser.
FROM python:3.12-alpine

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py shop.py ./

# A plain user; the platform also strips every capability and forbids gaining new ones, so the
# app binds a port above 1024. The command-injection flag (on purpose) runs in this same folder,
# where the app writes a file at startup.
RUN adduser -D northwind
USER northwind

EXPOSE 8090
CMD ["python", "app.py"]
