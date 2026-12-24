# A small internal page that the postcard server can reach but a visitor cannot.
# It is a companion image (no room.json): the room names it and puts it behind the main container.
FROM python:3.12-alpine
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir Flask==3.1.0 && adduser -D inner
COPY intranet.py ./
USER inner
EXPOSE 8080
CMD ["python", "intranet.py"]
