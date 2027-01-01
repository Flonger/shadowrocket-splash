"""Fixed YouTube routing policy and immutable, automatically tested script pins."""
import hashlib
import json
import re
from pathlib import Path

REPO = "akiralereal/ifansclub-toolkit"
MODULE = REPO + "/main/dist/shadowrocket/youtube.module"
SHA = re.compile(r"[0-9a-f]{40}")
HASH = re.compile(r"[0-9a-f]{64}")
PIN = re.compile(r"https://(?:toolkit\.ifansclub\.com/pinned/|raw\.githubusercontent\.com/"
                 + re.escape(REPO) + r"/)([0-9a-f]{40})/scripts/youtube-response\.js")


def revision(module):
    # Only accept a single pinned response handler. Never import a remote URL or rule.
    text = module.decode("utf-8-sig")
    rows = [x.strip() for x in text.splitlines() if x.strip() and not x.lstrip().startswith(("#", ";"))]
    paths = [x for x in rows if "script-path" in x.lower()]
    if len(paths) != 1 or "type=http-response," not in paths[0]:
        raise ValueError("Ambiguous upstream response handler")
    refs = re.findall(r"(?:^|,)\s*script-path\s*=\s*([^,\s]+)", paths[0])
    match = PIN.fullmatch(refs[0]) if len(refs) == 1 else None
    if not match:
        raise ValueError("Expected an immutable iFansClub YouTube release")
    return match[1]


def resource(rev):
    if not SHA.fullmatch(rev):
        raise ValueError("Bad YouTube commit")
    return f"{REPO}/{rev}/scripts/youtube-response.js"


def checked(record):
    keys = ("script_commit", "script_sha256", "module_sha256")
    if not all(check.fullmatch(record[key]) for key, check in zip(keys, (SHA, HASH, HASH))):
        raise ValueError("Malformed release record")
    return {key: record[key] for key in keys}


def previous():
    rec = json.loads((Path(__file__).resolve().parents[1] / "status.json").read_text())["youtube"]
    return checked(rec)


def metadata(module, script):
    rec = checked(dict(script_commit=revision(module),
                       script_sha256=hashlib.sha256(script).hexdigest(),
                       module_sha256=hashlib.sha256(module).hexdigest()))
    old = previous()
    if rec["script_commit"] == old["script_commit"] and rec["script_sha256"] != old["script_sha256"]:
        raise ValueError("Content changed at an existing immutable URL")
    return rec


# Exclude redirectors before the wildcard, matching the upstream exclusion.
HOSTS = ["-redirector*.googlevideo.com", "*.googlevideo.com", "s.youtube.com",
         "www.youtube.com", "youtubei.googleapis.com"]
UDP = [
    "AND,((DOMAIN-SUFFIX,googlevideo.com),(PROTOCOL,UDP)),REJECT",
    "AND,((DOMAIN,youtubei.googleapis.com),(PROTOCOL,UDP)),REJECT",
]
REWRITES = [
    r"(^https?://[\w-]+\.googlevideo\.com/(?!dclk_video_ads).+?)&ctier=L(&.+?),ctier,(.+) $1$2$3 302",
    r"^https?://[\w-]+\.googlevideo\.com/(?!(?:dclk_video_ads|videoplayback\?)).+&oad _ reject-200",
    r"^https?://(?:www|s)\.youtube\.com/api/stats/ads _ reject-200",
    r"^https?://(?:www|s)\.youtube\.com/(?:pagead|ptracking) _ reject-200",
    r"^https?://s\.youtube\.com/api/stats/qoe\?adcontext _ reject-200",
]
# Navigation has a separate optional handler. Do not match account settings.
PATTERN = (r"^https://youtubei\.googleapis\.com/youtubei/v1/"
           r"(?:browse|next|player|search|reel/reel_watch_sequence|get_watch)/?(?:[?#]|$)")


def handler_line(rev):
    return ("flonger_yt_response=type=http-response,pattern=" + PATTERN
            + ",requires-body=1,max-size=-1,binary-body-mode=1,script-path="
            + "https://raw.githubusercontent.com/" + resource(rev) + ',argument={"captionLang":"{{{字幕语言}}}"}')


def validate(sections, rev):
    """Ensure Plus has precisely the allowed script, hosts and URL actions."""
    assert sections["[Script]"] == [handler_line(rev)]
    assert sections["[Rule]"][:len(UDP)] == UDP
    assert sections["[URL Rewrite]"][:len(REWRITES)] == REWRITES
    handler = re.compile(PATTERN)
    base = "https://youtubei.googleapis.com/youtubei/v1/"
    for path in ("browse", "next", "player", "search", "reel/reel_watch_sequence", "get_watch"):
        assert handler.match(base + path) and handler.match(base + path + "/?v=1")
    for path in ("guide", "account/get_setting", "player_exp", "player/login", "log_event"):
        assert not handler.match(base + path)
    assert not handler.match(base.replace(".com/", ".com.example.org/") + "player")
    patterns = [re.compile(row.split()[0]) for row in REWRITES]
    examples = [
        "https://r1.googlevideo.com/videoplayback?a=x&ctier=L&b=y,ctier,z",
        "https://r2.googlevideo.com/test?q=1&oad",
        "https://www.youtube.com/api/stats/ads?s=1",
        "https://s.youtube.com/pagead/a",
        "https://s.youtube.com/api/stats/qoe?adcontext=1",
    ]
    for index, url in enumerate(examples):
        assert [i for i, p in enumerate(patterns) if p.search(url)] == [index]
    assert patterns[0].match(examples[0]).expand(r"\1\2\3") == "https://r1.googlevideo.com/videoplayback?a=x&b=yz"
    for url in ("https://www.youtube.com/watch?v=1", "https://www.youtube.com/login",
                "https://r2.googlevideo.com/videoplayback?a=b&oad",
                "https://r2.googlevideo.com/dclk_video_ads?q=a&oad",
                "https://s.youtube.com/api/stats/qoe?video=1"):
        assert all(not p.search(url) for p in patterns)
