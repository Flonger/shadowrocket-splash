"""Reviewed iFansClub YouTube subset for Plus. Upstream changes require review."""
import hashlib
import re

REPO = "akiralereal/ifansclub-toolkit"
REV = "0936bba72921a671409a162895147aba320c5c02"
SCRIPT = f"{REPO}/{REV}/scripts/youtube-response.js"
SCRIPT_URL = "https://raw.githubusercontent.com/" + SCRIPT
SCRIPT_SHA256 = "0c3678c018065d1ba8400db3927de265bd40248bb1bcd1864c15168f44a83381"
MODULE_SHA256 = "b1326097ec35fae26403a940a7d2943aa2c37ee2b389190e5a77d5f5299d5594"
SOURCES = {"yt-module": REPO + "/main/dist/shadowrocket/youtube.module", "yt-script": SCRIPT}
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
# Do not invoke the guide or account settings handlers.
PATTERN = (r"^https://youtubei\.googleapis\.com/youtubei/v1/"
           r"(?:browse|next|player|search|reel/reel_watch_sequence|get_watch)/?(?:[?#]|$)")
HANDLER = ("flonger_yt_response=type=http-response,pattern=" + PATTERN
           + ",requires-body=1,max-size=-1,binary-body-mode=1,script-path="
           + SCRIPT_URL + ',argument="{}"')


def verify(folder):
    """Do not execute any remote content or publish unseen remote rules."""
    digest = hashlib.sha256((folder / "yt-script").read_bytes()).hexdigest()
    if digest != SCRIPT_SHA256:
        raise ValueError("YouTube response script differs from the reviewed version")
    latest = hashlib.sha256((folder / "yt-module").read_bytes()).hexdigest()
    if latest != MODULE_SHA256:
        print("::warning::YouTube source changed. Review required. Keeping pinned rules.")
    return {"script_commit": REV, "module_sha256": latest, "review_needed": latest != MODULE_SHA256}


def validate(sections):
    """Ensure Plus has precisely the allowed script, hosts and URL actions."""
    assert sections["[Script]"] == [HANDLER]
    assert sections["[Rule]"][:len(UDP)] == UDP
    assert sections["[URL Rewrite]"][:len(REWRITES)] == REWRITES
    assert re.fullmatch(r"https://raw\.githubusercontent\.com/akiralereal/ifansclub-toolkit/"
                        r"[0-9a-f]{40}/scripts/youtube-response\.js", SCRIPT_URL)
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
