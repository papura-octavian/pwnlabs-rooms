"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import html
import re
import sys

import requests

url = sys.argv[1]
config = html.unescape(re.search(r'<textarea id="config"[^>]*>(.*?)</textarea>', requests.get(url, timeout=10).text, re.S)[1])
for old, new in (("directory_listing = on", "directory_listing = off"), ("error_details = full", "error_details = none"), ("upload_types = *", "upload_types = jpg, png"),
                 ("0.0.0.0:8443", "10.0.5.1:8443"), ("password = flour", "password = seven-warm-croissants"), ("0.0.0.0:5432", "127.0.0.1:5432"),
                 ("/var/www/backup", "/var/backup"), ("security_updates = off", "security_updates = on"), ("keep_log_days = 1", "keep_log_days = 90")):
    config = config.replace(old, new)
print(requests.post(url + "/api/night", json={"config": config}, timeout=10).json())
