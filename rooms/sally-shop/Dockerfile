# Sally's Shop: a deliberately vulnerable training room (SQL injection at login).
FROM pwnlabs/room-base:latest

COPY app.py .
COPY templates ./templates

# Run as a non-root user; the platform also strips all Linux capabilities and
# forbids gaining new ones, so the app must bind a port above 1024.
RUN adduser -D sally
USER sally

EXPOSE 8349
CMD ["python", "app.py"]
