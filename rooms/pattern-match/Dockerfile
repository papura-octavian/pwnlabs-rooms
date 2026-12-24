# Pattern Match: a YARA room. The (harmless) sample files are generated when the lab starts.
FROM pwnlabs/room-base:latest

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py samples.py ./
COPY templates ./templates
COPY kit ./kit

# Non-root, on a port above 1024: the platform strips all Linux capabilities.
RUN adduser -D analyst
USER analyst

EXPOSE 8356
CMD ["python", "app.py"]
