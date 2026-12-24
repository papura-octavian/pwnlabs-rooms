# Cold Trail: a forensics room. The log files of a break-in are generated when the lab starts.
FROM pwnlabs/room-base:latest

COPY app.py incident.py ./
COPY templates ./templates

# Non-root, on a port above 1024: the platform strips all Linux capabilities.
RUN adduser -D archive
USER archive

EXPOSE 8355
CMD ["python", "app.py"]
