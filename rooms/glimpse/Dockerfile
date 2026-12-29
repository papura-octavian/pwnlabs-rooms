# Glimpse: a photo-sharing app with 24 flags, one target account, several ways in.
#
# One main container runs the whole site (python/Flask + SQLite) on 8090 and sshd on 22, so from
# Kali it looks like a real machine. A separate "viewer" companion (pwnlabs/page-reader) is the
# victim/staff browser that opens new messages; it only talks to the room, never to Kali.
#
# Debian, not Alpine, because the room needs steghide at run time to hide a per-lab flag in a photo.
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        openssh-server sudo steghide libimage-exiftool-perl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Two accounts with different reach. The web app runs as "glimpse" and can read the app's own
# config and flag files. SSH lets you in as "www", a scoped maintenance user that can read only the
# live session store (group "peek") — never the config, the secrets, or root. Root stays a climb.
RUN groupadd -r peek \
    && useradd -m -s /bin/bash -u 1001 glimpse \
    && useradd -m -s /bin/bash -u 1002 -G peek www

# Host keys at build time, because a lab has a read-only root filesystem. sshd reads /etc/shadow
# directly (UsePAM no), and that file is a symlink into /tmp, the one writable place at run time.
RUN ssh-keygen -A && mkdir -p /run/sshd \
    && printf 'UsePAM no\nUseDNS no\nMaxStartups 200\nLoginGraceTime 120\nPidFile /tmp/sshd.pid\nPrintMotd no\nPasswordAuthentication yes\nKbdInteractiveAuthentication no\nPermitRootLogin no\n' > /etc/ssh/sshd_config.d/00-glimpse.conf \
    && cp /etc/shadow /etc/shadow.tmpl && ln -sf /tmp/shadow /etc/shadow \
    && rm -rf /home/www /root && ln -s /tmp/www /home/www && ln -s /tmp/roothome /root

# A loose maintenance rule: www may run a backup helper as root. It is a GTFOBin, so it is also the
# way to root. (Wired up fully in the escalation slice.)
RUN echo 'www ALL=(root) NOPASSWD: /usr/bin/tar' > /etc/sudoers.d/www && chmod 440 /etc/sudoers.d/www

COPY app.py data.py wifi.py ./
COPY static ./static

EXPOSE 8090 22
# Starts as root to lay out /tmp, set passwords and start sshd, then drops to glimpse for the web app.
CMD ["python", "app.py"]
