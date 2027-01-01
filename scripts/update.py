"""Compile two static Shadowrocket modules from the reviewed rules and public host lists."""
import argparse
import youtube
import plus as extras
import json
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "general": "akiralereal/ifansclub-toolkit/main/dist/shadowrocket/adblock.module",
    "drama": "akiralereal/ifansclub-toolkit/main/dist/shadowrocket/hongguo-loading-experimental.module",
    "startup": "osuphi/shadowrocket-startup-ads/main/StartupAds.module",
    "music": "ddddsj1321918923/QuantumultX-QQMusic-AdBlock/main/QQMusicAds.conf",
    "catalog": "GMOogway/shadowrocket-rules/master/sr_reject_list.module",
    "bili": "Biliverse/ADBlock/main/src/process/Response.mjs",
    "reference": "blackmatrix7/ios_rule_script/master/script/startup/startup.sgmodule",
}
HOST = re.compile(r'(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}')
EXACT = re.compile(r'^DOMAIN,([a-z0-9.-]+),REJECT(?:,extended-matching)?$', re.M)
CATALOG = re.compile(r'^DOMAIN(?:-SUFFIX)?,([a-z0-9.-]+),REJECT$', re.M)
AD_LABEL = re.compile(r'^(?:ads?|adcdn|adimg|adsdk|adserver|adservice|adclick|adlaunch|tmead|adexpo|adstats|adapi|advideo|adsplash|adx|adslot)[0-9]*(?:-[a-z0-9-]+)?\.')
PROTECT = ("youtube.com", "googlevideo.com", "youtubei.googleapis.com", "github.com",
           "githubusercontent.com", "icloud.com", "appleid.apple.com", "qqmusic.qq.com")
RULES = json.loads((ROOT / "rules.json").read_text(encoding="utf-8"))
MITM = {h for rule in RULES for h in rule["hosts"]}
DRAMA = set(RULES[0]["hosts"])
REQUIRED = {"tmead.y.qq.com", "tmeadcomm.y.qq.com", "tmeadbak.y.qq.com",
            "tmeadquic.y.qq.com", "ads3-normal.zijieapi.com", "ads5-normal.zijieapi.com"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def download(folder):
    for key, path in extras.SOURCES.items():
        try:
            data = subprocess.check_output(["curl", "-q", "-fsS", "--proto", "=https",
                "--max-time", "25", "--max-filesize", "100000", "--retry", "1",
                "https://raw.githubusercontent.com/" + path])
            (folder / key).write_bytes(data)
        except subprocess.CalledProcessError:
            print("::warning::Optional source unavailable:", key)
    for key, path in SOURCES.items():
        print("Fetching", key, flush=True)
        subprocess.run(["curl", "-q", "--proto", "=https", "--fail", "--silent",
                        "--show-error", "--connect-timeout", "10", "--max-time", "50",
                        "--retry", "2", "--max-filesize", "24000000",
                        "--output", str(folder / key),
                        "https://raw.githubusercontent.com/" + path], check=True)


def select(inputs):
    # Treat upstream content as untrusted data. Never import code, rewrites or certificates.
    groups = {k: set(EXACT.findall(inputs[k])) for k in ("general", "drama", "startup")}
    match = re.search(r'^hostname\s*=\s*([^\n]+)', inputs['music'], re.M)
    require(match, "Missing QQ Music hostname list")
    groups["music"] = {h.strip() for h in match[1].split(",") if HOST.fullmatch(h.strip())}
    groups['music'] -= {'u.y.qq.com', 'mc.tencentmusic.com', 'monitor.music.qq.com',
                        'us.l.qq.com', 'p.l.qq.com'}
    catalog = set(CATALOG.findall(inputs['catalog']))
    for key, minimum in {"general": 200, "drama": 10, "startup": 12, "music": 8}.items():
        require(minimum <= len(groups[key]) <= 2500, "Unexpected domain count for " + key)
    require(len(catalog) >= 50000, "Incomplete cross-check list")
    require("splash" in inputs["reference"] and "t_splash_info" in inputs["startup"],
            "Missing reference markers")
    require(all(h in inputs["drama"] for h in DRAMA), "Review the drama service hosts")
    approved = set((ROOT / "approved.txt").read_text().splitlines())
    candidates = set.union(*groups.values())
    # Keep the approved catalog subset. A new advertising host must also be
    # independently listed by the catalog and share an approved parent zone.
    parents = {h.partition('.')[2] for h in approved if h.count('.') >= 2}
    added = {h for h in (candidates & catalog) - approved if AD_LABEL.match(h)
             and h.partition('.')[2] in parents and h.count('.') >= 2}
    selected = ((candidates | catalog) & approved | added) - MITM - extras.ALLOWED - extras.HOSTS
    require(all(HOST.fullmatch(h) for h in selected), "Invalid hostname")
    require(not any(h == p or h.endswith('.' + p) for h in selected for p in PROTECT),
            "Protected host conflict")
    require(REQUIRED <= selected and 260 <= len(selected) <= 400, "Review coverage change")
    pending = sorted(h for h in candidates - selected - MITM if HOST.fullmatch(h))
    return selected, pending


def render(name, hosts, rules, rev, active=None):
    plus = name == "Plus"
    title = "Plus + YouTube" if plus else "三款重点版"
    note = f"YouTube 脚本自动更新 · {rev[:8]}，请停用独立 YouTube 模块。" if plus else "不含 YouTube，不加载远程脚本。"
    decrypt = sorted({h for r in rules for h in r["hosts"]})
    require(all(HOST.fullmatch(h) for h in decrypt), "No wildcard HTTPS hosts")
    require(not hosts.intersection(decrypt), "A rewrite would be shadowed")
    lines = [
        "#!name=开屏整合 · " + title,
        f"#!desc={len(hosts)} 个精确拦截域名，{len(decrypt)} 个开屏 HTTPS 主机。{note}",
        "#!homepage=https://github.com/Flonger/shadowrocket-splash",
        "#!raw-url=https://raw.githubusercontent.com/Flonger/shadowrocket-splash/main/Splash-" + name + ".module",
        "# SPDX-License-Identifier: GPL-3.0-only",
        "# Sources and changes: https://github.com/Flonger/shadowrocket-splash/blob/main/README.md",
        "", "[Rule]",
    ]
    if plus:
        lines += ["# YouTube · iFansClub (GPL v3), reviewed subset", *youtube.UDP]
    lines += [f"AND,((DOMAIN,{h}),(PROTOCOL,UDP)),REJECT" for h in sorted(DRAMA)]
    lines += [f"DOMAIN,{h},REJECT" for h in sorted(hosts)]
    for body in (False, True):
        lines += ["", "[Body Rewrite]" if body else "[URL Rewrite]"]
        if plus and not body:
            lines += youtube.REWRITES
        for r in rules:
            if ("jq" in r) != body:
                continue
            alternatives = "|".join(h.replace(".", r"\.") for h in r["hosts"])
            pattern = r"^https?://(?:" + alternatives + ")(?::443)?" + r["path"]
            re.compile(pattern)
            lines.append("# " + r["name"])
            if body:
                lines.append("http-response-jq " + pattern + " '" + r["jq"] + "'")
            else:
                require(r["action"] in ("reject", "reject-dict"), "Invalid rewrite")
                lines.append(pattern + " - " + r["action"])
    if plus:
        lines += ["", "[Script]", youtube.handler_line(rev)]
        extras.build(lines,hosts,decrypt,rev,active)
        decrypt += youtube.HOSTS
    lines += ["", "[MITM]", "hostname = %APPEND% " + ",".join(decrypt),
              "# END Splash-" + name]
    return "\n".join(lines) + "\n"


def compile_modules(folder, yt_status):
    yt_status = youtube.checked(yt_status)
    inputs = {key: (folder / key).read_text(encoding="utf-8-sig")
              for key in SOURCES}
    selected, pending = select(inputs)
    previous = ROOT / "Splash-Plus.module"
    if previous.exists():
        old = set(EXACT.findall(previous.read_text()))
        require(len(old ^ selected) <= 24, "Unusually large update, manual review required")
    # A new upstream path is a review candidate, never executable configuration.
    paths = set(re.findall(r'case "/x/v2/splash/([a-z0-9/]{1,50})"', inputs["bili"]))
    require(paths, "Bilibili reference changed format")
    known = {"show","list","event/list2","brand/list"}
    prior = json.loads((ROOT / "status.json").read_text()).get("plus_domains", extras.ALLOWED)
    active = extras.refresh(folder, prior)
    status = {
        "plus_domains": active,
        "checked_month_utc": datetime.now(timezone.utc).strftime("%Y-%m"),
        "domains": len(selected),
        "youtube": yt_status,
        "review_domains": pending,
        "review_bili_paths": sorted(paths ^ known),
    }
    for name, rules in [("Duo", RULES[:3]), ("Plus", RULES)]:
        data = render(name, selected, rules, yt_status["script_commit"], active)
        (ROOT / f"Splash-{name}.module").write_text(data, encoding="utf-8")
    (ROOT / "status.json").write_text(json.dumps(status, indent=2) + "\n")
    print("Selected", len(selected), "domains. Pending review:", len(pending))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", type=Path, help="Use a directory of cached inputs")
    parser.add_argument("--tested", help="Release metadata from the isolated test job")
    opts = parser.parse_args()
    pin = youtube.checked(json.loads(opts.tested)) if opts.tested else youtube.previous()
    if opts.offline:
        compile_modules(opts.offline, pin)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            download(Path(tmp))
            compile_modules(Path(tmp), pin)
