# Paper Passport: The Union of the Lower Valleys issues passports as one long line of signed text.
FROM pwnlabs/room-base:latest

COPY app.py ./
COPY templates ./templates
# This room signs and checks JWTs.
RUN pip install --no-cache-dir pycryptodome==3.21.0

# Not root, on a port above 1024: a lab runs without any special rights.
RUN adduser -D player
USER player

EXPOSE 8080
CMD ["python", "app.py"]
