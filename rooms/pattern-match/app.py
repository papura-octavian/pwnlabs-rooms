"""Pattern Match: write YARA rules that recognise two families of (harmless) infected files."""
import io
import os
import secrets
import zipfile

import yara
from flask import Flask, jsonify, render_template, request, send_file

from samples import Lab

FLAGS = {
    "magpie": os.environ.pop("PWNLABS_FLAG_MAGPIE", "pwnlabs{local_magpie}"),
    "cuckoo": os.environ.pop("PWNLABS_FLAG_CUCKOO", "pwnlabs{local_cuckoo}"),
}
MAX_RULE = 10_000

lab = Lab(secrets.token_hex(16))
found: dict[str, str] = {}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50_000


def matches(rules: yara.Rules, data: bytes) -> bool:
    return bool(rules.match(data=data, timeout=5))


@app.get("/")
def home():
    return render_template("index.html", found=found)


@app.get("/samples.zip")
def download():
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as file:
        file.write("kit/README.txt", "samples/README.txt")
        for family, samples in lab.visible.items():
            for number, data in enumerate(samples, 1):
                file.writestr(f"samples/{family}/{family}-{number}.prn", data)
    archive.seek(0)
    return send_file(archive, mimetype="application/zip", as_attachment=True, download_name="samples.zip")


@app.post("/api/test")
def test_rule():
    body = request.get_json(silent=True)
    family = body.get("family") if isinstance(body, dict) else None
    source = body.get("rule") if isinstance(body, dict) else None
    if family not in FLAGS or not isinstance(source, str) or not 0 < len(source) <= MAX_RULE:
        return jsonify(error="Send a family and a rule (at most 10 KB)."), 400
    try:
        # "include" could read files from this container, so it is switched off.
        rules = yara.compile(source=source, includes=False)
        visible = [
            {"file": f"{group}-{number}", "expected": group == family, "matched": matches(rules, data)}
            for group, samples in lab.visible.items() for number, data in enumerate(samples, 1)
        ]
        hidden = [
            (group == family, matches(rules, data)) for group, samples in lab.hidden.items() for data in samples
        ]
    except yara.TimeoutError:
        return jsonify(error="The rule takes too long on one of the files. Make its strings more specific."), 400
    except yara.Error as error:
        return jsonify(error=f"YARA does not accept the rule: {error}"), 400

    caught = sum(expected and matched for expected, matched in hidden)
    infected = sum(expected for expected, _ in hidden)
    false_alarms = sum(matched and not expected for expected, matched in hidden)
    passed = caught == infected and false_alarms == 0 and all(v["expected"] == v["matched"] for v in visible)
    if passed:
        found[family] = FLAGS[family]
    return jsonify(
        visible=visible, caught=caught, infected=infected, falseAlarms=false_alarms,
        others=len(hidden) - infected, flag=FLAGS[family] if passed else None,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8356, threaded=True)
