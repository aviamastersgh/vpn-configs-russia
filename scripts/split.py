#!/usr/bin/env python3
"""Sorts the public list of vpn-free-russia by protocol.

    python3 scripts/split.py                 download the lists and write configs/*.txt
    python3 scripts/split.py all.txt ok.txt  take local files: the full list and the tested one

Servers from the tested list go first. When the source is unavailable, the previous files stay.
"""
import base64
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://raw.githubusercontent.com/aviamastersgh/vpn-free-russia/main/"
LIMIT = 300
FILES = {"vless-reality": "VLESS Reality", "vless-tls": "VLESS с TLS", "trojan": "Trojan", "shadowsocks": "Shadowsocks", "vmess": "VMess", "hysteria2": "Hysteria2"}


def read(where):
    if where.startswith("https://"):
        with urllib.request.urlopen(where, timeout=60) as r:
            return r.read(30_000_000).decode("utf-8", "replace")
    return Path(where).read_text(encoding="utf-8")


def kind(link):
    """-> name of the file, or None for what we do not publish."""
    scheme = link.split("://", 1)[0]
    if scheme == "vless":
        try:
            security = parse_qs(urlsplit(link).query).get("security", [""])[0]
        except ValueError:
            return None
        return {"reality": "vless-reality", "tls": "vless-tls"}.get(security)   # without protection – not published
    return {"trojan": "trojan", "ss": "shadowsocks", "vmess": "vmess", "hysteria2": "hysteria2", "hy2": "hysteria2"}.get(scheme)


def same(link):
    """The same server under another name is a repeat."""
    if link.startswith("vmess://"):
        try:
            body = link[8:].split("#")[0]
            v = json.loads(base64.b64decode(body + "=" * (-len(body) % 4)))
            return "vmess", v.get("add"), str(v.get("port")), v.get("id")
        except (ValueError, AttributeError):
            return link
    return link.split("#")[0]


def sort(lists):
    out, seen = {k: [] for k in FILES}, set()
    for text in lists:
        for link in (x.strip() for x in text.splitlines()):
            k = kind(link) if "://" in link and not link.startswith("#") else None
            if k and same(link) not in seen and len(out[k]) < LIMIT:
                seen.add(same(link))
                out[k].append(link)
    return out


def main():
    every, tested = sys.argv[1:3] if len(sys.argv) > 2 else (SOURCE + "all_configs.txt", SOURCE + "verified_configs.txt")
    try:
        got = sort([read(tested), read(every)])
        if sum(map(len, got.values())) < 50:
            raise ValueError("the list is too short")
    except (OSError, ValueError) as e:
        print(f"::warning::previous files are kept: {e}")
        return
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    (ROOT / "configs").mkdir(exist_ok=True)
    rows = []
    for k, name in FILES.items():
        f = ROOT / "configs" / f"{k}.txt"
        if got[k]:
            f.write_text(f"# {name} | github.com/aviamastersgh/vpn-configs-russia\n# Updated: {stamp}\n" + "\n".join(got[k]) + "\n", encoding="utf-8")
        elif f.exists():
            f.unlink()
        if got[k]:
            rows.append(f"| {name} | {len(got[k])} | [`configs/{k}.txt`](https://raw.githubusercontent.com/aviamastersgh/vpn-configs-russia/main/configs/{k}.txt) |")
    p = ROOT / "README.md"
    table = f"Обновлено: {stamp}\n\n| Протокол | Серверов | Адрес подписки |\n|---|---|---|\n" + "\n".join(rows)
    p.write_text(re.sub(r"(<!-- files:start -->\n).*?(<!-- files:end -->)", lambda m: m[1] + table + "\n" + m[2], p.read_text(encoding="utf-8"), flags=re.S), encoding="utf-8")
    print({k: len(v) for k, v in got.items()})


if __name__ == "__main__":
    main()
