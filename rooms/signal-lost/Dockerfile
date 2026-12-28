# Signal Lost: an old chat relay (UnrealIRCd 3.2.8.1) with the classic backdoor, then a SUID privesc to root.
FROM pwnlabs/room-base:latest
USER root

# gawk, made SUID root below, is the way up. findutils gives the real 'find -perm' for the hunt.
RUN apk add --no-cache gawk findutils

# The chat service runs as its own unprivileged user; the backdoor's shell lands here first.
RUN adduser -D -h /home/ircd ircd \
    && rm -rf /home/ircd /root && ln -s /tmp/ircd /home/ircd && ln -s /tmp/roothome /root

# The admin left gawk able to run as root "for log scripts". GTFOBins turns that into a root shell.
RUN chmod u+s /usr/bin/gawk

COPY app.py ./
COPY templates ./templates

EXPOSE 80 6667
CMD ["python", "app.py"]
