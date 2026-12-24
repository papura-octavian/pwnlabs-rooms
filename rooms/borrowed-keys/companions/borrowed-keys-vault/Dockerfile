# The vault server. It asks for a password, but it is the one the admin reused. Companion image.
FROM python:3.12-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir Flask==3.1.0 && adduser -D inner
COPY vault.py ./
USER inner
EXPOSE 8080
CMD ["python", "vault.py"]
