# Spot the Phish: It is your first morning at the front desk of the Fernhill Animal Clinic.
FROM pwnlabs/room-base:latest

COPY app.py mails.py ./
COPY templates ./templates

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
