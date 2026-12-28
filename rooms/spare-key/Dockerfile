# Spare Key: an access terminal with SSH. A weak staff password gets you in; a loose sudo rule gets you root.
FROM pwnlabs/room-base:latest
USER root

RUN apk add --no-cache openssh-server sudo bash shadow

# Host keys at build time, because a lab has a read-only root filesystem.
RUN ssh-keygen -A && mkdir -p /run/sshd \
    && printf 'UseDNS no\nMaxStartups 200\nPerSourcePenalties no\nLoginGraceTime 120\nPidFile /tmp/sshd.pid\nPrintMotd no\n' >> /etc/ssh/sshd_config

# The night clerk. Its sudo rule lets it run find as root, which is enough to become root (GTFOBins).
RUN adduser -D -h /home/nightclerk -s /bin/bash nightclerk \
    && echo 'nightclerk ALL=(root) NOPASSWD: /usr/bin/find' > /etc/sudoers.d/nightclerk \
    && chmod 440 /etc/sudoers.d/nightclerk

# Everything that changes at run time lives under /tmp, the only writable place in a lab: the shadow
# file (so the password can be set) and the two home folders (so the flags can be written).
RUN cp /etc/shadow /etc/shadow.tmpl && ln -sf /tmp/shadow /etc/shadow \
    && rm -rf /home/nightclerk /root \
    && ln -s /tmp/nightclerk /home/nightclerk \
    && ln -s /tmp/roothome /root

COPY app.py ./
COPY templates ./templates

EXPOSE 22 80
CMD ["python", "app.py"]
