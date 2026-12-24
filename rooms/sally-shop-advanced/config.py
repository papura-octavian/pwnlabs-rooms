import os
import secrets

# App configuration. In a real app this file would also hold the database
# credentials; here the database is a local SQLite file, so only its path and
# the Flask secret live here. An attacker who lands a shell reads this file to
# learn where the database is.

# Signs the session cookie (who is logged in, the cart). Without SECRET_KEY set,
# a random key is generated per container, so a guessable default can't be used
# to forge an admin session and skip the intended chain.
SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

# The platform runs the room with a read-only root filesystem; /tmp is the only
# writable path, so the database is created there at startup.
DB_PATH = "/tmp/shop.db"
