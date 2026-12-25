# Sally's Shop Advanced: a deliberately vulnerable training room 
# with three flags: exposed .git history -> admin login -> command injection
# (flag.txt) -> reverse shell -> database -> premium.
FROM python:3.12-alpine

# Do not write .pyc files (the root filesystem is read-only at runtime) and
# stream logs straight to stdout.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# The database shell: whoever gets into the server expects it next to a .db file.
RUN apk add --no-cache sqlite

COPY app.py config.py leaked_git.py templates.py ./

# Flag "server": the app writes it to /tmp/flag.txt at startup (the root filesystem is
# read-only, /tmp is the writable tmpfs). The link makes it show up next to the code, so
# `ls` in the app's folder (where the diagnostics command runs) finds flag.txt.
# The "leaked" .git repository is also written to /tmp at startup (see leaked_git.py).
RUN ln -s /tmp/flag.txt /app/flag.txt

# Run as a non-root user; the platform also strips all Linux capabilities and
# forbids gaining new ones, so the app must bind a port above 1024.
RUN adduser -D shop
USER shop

EXPOSE 8350
CMD ["python", "app.py"]
