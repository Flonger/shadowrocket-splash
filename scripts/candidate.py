"""Read-only CI step. Never pass the downloaded JS to the publishing job."""
import json
import os
import re
import subprocess
from pathlib import Path

import youtube


def fetch(path):
    return subprocess.run(
        ["curl", "-q", "-fsS", "--proto", "=https", "--retry", "2",
         "--connect-timeout", "10", "--max-time", "45", "--max-filesize", "1500000",
         "https://raw.githubusercontent.com/" + path],
        check=True, stdout=subprocess.PIPE
    ).stdout


def screen(script):
    code = script.decode("utf-8")
    if not 20000 <= len(script) <= 1500000 or not all(
        word in code for word in ("$done", "adSlots", "adPlacements", "reel_watch_sequence")
    ):
        raise ValueError("Unexpected YouTube script format")
    # Conservative indicators only. This is not a security audit.
    if re.search(r'\b(?:eval|Function|import|require|WebSocket|XMLHttpRequest)\s*\(', code):
        raise ValueError("Unexpected dynamic code or transport")
    if code.count("$httpClient") > 1 or code.count("$task.fetch") > 1:
        raise ValueError("New network primitives")
    for url in re.findall(r'https?://[^\s\x22\x27`]+', code):
        if not url.startswith("https://github.com/timostamm/protobuf-ts/"):
            raise ValueError("New URL in candidate script")


def exercise(script):
    test = Path(__file__).with_name("test-yt.cjs").resolve()
    result = subprocess.run(
        ["docker", "run", "--rm", "-i", "--network=none", "--read-only",
         "--user=65534:65534", "--cap-drop=ALL", "--security-opt=no-new-privileges",
         "--memory=256m", "--cpus=1", "--pids-limit=48",
         "--mount", f"type=bind,src={test},dst=/test.cjs,readonly",
         "node:22-alpine", "node", "--max-old-space-size=128", "/test.cjs"],
        input=script, timeout=90, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
    )
    if result.returncode or result.stdout.strip() != b"PASS":
        raise RuntimeError("Isolated YouTube response test failed")


def candidate(read, verify):
    module = read(youtube.MODULE)
    script = read(youtube.resource(youtube.revision(module)))
    record = youtube.metadata(module, script)
    screen(script)
    verify(script)
    return record


if __name__ == "__main__":
    pin = candidate(fetch, exercise)
    print("Validated script revision:", pin["script_commit"])
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print("pin=" + json.dumps(pin, separators=(",", ":")), file=output)
