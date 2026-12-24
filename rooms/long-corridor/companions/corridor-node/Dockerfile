# One room along the corridor. The same image is every middle machine; it learns which one it is from the
# PWNLABS_COMPANION name the platform gives it. Each one can reach only the next, so a visitor has to go
# through it to get further. Companion image (no room.json).
FROM python:3.12-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir Flask==3.1.0 && adduser -D inner
COPY node.py ./
USER inner
EXPOSE 8080
CMD ["python", "node.py"]
