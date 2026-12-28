# Night Deposit: an open SMB share leaks a hash -> crack -> SSH; a root cron runs a writable script -> root.
FROM pwnlabs/room-base:latest
USER root

RUN apk add --no-cache openssh-server sudo bash shadow \
    && pip install --no-cache-dir impacket==0.12.0

# Host keys and sshd hardening at build (read-only root at run time). PerSourcePenalties off so password
# guessing from Kali is not throttled; the attack here is cracking, but tools still probe SSH.
RUN ssh-keygen -A && mkdir -p /run/sshd \
    && printf 'UseDNS no\nMaxStartups 200\nPerSourcePenalties no\nPidFile /tmp/sshd.pid\nPrintMotd no\n' >> /etc/ssh/sshd_config

# The office user. Everything that changes at run time lives under /tmp (the only writable place in a lab):
# the shadow file (so the password can be set) and the home folders.
RUN adduser -D -h /home/deploy -s /bin/bash deploy \
    && cp /etc/shadow /etc/shadow.tmpl && ln -sf /tmp/shadow /etc/shadow \
    && rm -rf /home/deploy /root && ln -s /tmp/deploy /home/deploy && ln -s /tmp/roothome /root

# The night-time "collector" job: root runs this script every minute. The script is writable by the office
# user, which is the whole problem.
RUN mkdir -p /etc/cron.d \
    && printf '# Vale & Finch nightly collector\n* * * * * root /tmp/collector/run.sh\n' > /etc/cron.d/collector \
    && chmod 644 /etc/cron.d/collector

COPY app.py ./
COPY templates ./templates

EXPOSE 80 22 445
CMD ["python", "app.py"]
