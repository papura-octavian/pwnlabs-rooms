# The vault: the second server, reachable only from the relay. SSH with a weak admin password (hydra bait)
# and a root password reused from the relay (su).
FROM pwnlabs/room-base:latest
USER root

RUN apk add --no-cache openssh-server bash shadow

RUN ssh-keygen -A && mkdir -p /run/sshd \
    && sed -i '/^PermitRootLogin/d' /etc/ssh/sshd_config \
    && printf 'UseDNS no\nMaxStartups 200\nPerSourcePenalties no\nPermitRootLogin yes\nPidFile /tmp/sshd.pid\nPrintMotd no\n' >> /etc/ssh/sshd_config

RUN adduser -D -h /home/admin -s /bin/bash admin \
    && cp /etc/shadow /etc/shadow.tmpl && ln -sf /tmp/shadow /etc/shadow \
    && rm -rf /home/admin /root && ln -s /tmp/admin /home/admin && ln -s /tmp/roothome /root

COPY vault.py /app/vault.py
CMD ["python", "/app/vault.py"]
