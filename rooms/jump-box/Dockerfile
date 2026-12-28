# Jump Box (relay): UnrealIRCd backdoor (Metasploit foothold) + SSH, with a note that opens the pivot.
FROM pwnlabs/room-base:latest
USER root

RUN apk add --no-cache openssh-server bash shadow

RUN ssh-keygen -A && mkdir -p /run/sshd \
    && sed -i '/^AllowTcpForwarding/d; /^GatewayPorts/d; /^PermitOpen/d' /etc/ssh/sshd_config \
    && printf 'UseDNS no\nMaxStartups 200\nPerSourcePenalties no\nAllowTcpForwarding yes\nGatewayPorts yes\nPermitOpen any\nPidFile /tmp/sshd.pid\nPrintMotd no\n' >> /etc/ssh/sshd_config

# relay: the SSH user the note reveals. ircd: the chat service the backdoor runs as.
RUN adduser -D -h /home/relay -s /bin/bash relay \
    && adduser -D -h /home/ircd ircd \
    && cp /etc/shadow /etc/shadow.tmpl && ln -sf /tmp/shadow /etc/shadow \
    && rm -rf /home/relay /home/ircd && ln -s /tmp/relay /home/relay && ln -s /tmp/ircd /home/ircd

COPY app.py ./
COPY templates ./templates

EXPOSE 80 22 6667
CMD ["python", "app.py"]
