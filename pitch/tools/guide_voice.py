#!/usr/bin/env python3
"""Hemy's voice for the guided deck's tour (src/web/guide, ?tour=1): every tour line rendered with ElevenLabs in the
film's Hemy voice (pitch/video/voices/CHOSEN.json, role "hemy", when that file exists).

    python3 -I pitch/tools/guide_voice.py            # render what is missing or changed, write the manifest
    python3 -I pitch/tools/guide_voice.py --dry-run  # list the lines and the characters it would send; no request
    python3 -I pitch/tools/guide_voice.py --usage    # characters used / left on the key's plan

- The voice is only PRODUCED with ElevenLabs, for this presentation. The deck shows the note written into the
  manifest wherever the sound plays; in the hotel, Hemy runs without any cloud service.
- The lines are taken from the deck itself (index.html?print=1&lines=1, read with headless chromium), so the numbers
  in them are exactly the ones the tour shows, read from the results. Nothing else is sent: the line, the voice id,
  the model and its settings. No names of people, no e-mail, nothing a person typed or said.
- The key is read from hemy/state/elevenlabs.env (ELEVENLABS_API_KEY, ELEVENLABS_BASE_URL) inside this process and is
  never printed, logged or written anywhere.
- Cache: src/web/guide/assets/voice/<sha256 of voice, model, settings, format and the text sent>.mp3. A line that did
  not change is never rendered again. The manifest (assets/voice/manifest.json) maps each step ("<slide key>-<step>")
  to its file and the exact text shown; the deck plays a file only when the text still matches.
- Run it again after pitch/tools/guide_sync.sh when numbers change: only the changed lines cost characters.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PITCH = os.path.dirname(HERE)
HEMY = os.path.dirname(PITCH)
WEB = os.path.join(HEMY, "src", "web")
VOICE_DIR = os.path.join(WEB, "guide", "assets", "voice")
MANIFEST = os.path.join(VOICE_DIR, "manifest.json")
CHOSEN = os.path.join(PITCH, "video", "voices", "CHOSEN.json")
KEYFILE = os.path.join(HEMY, "state", "elevenlabs.env")
FORMAT = "mp3_44100_128"
NOTE = ("Hemy's voice in this tour is synthetic, made with a cloud voice service for this presentation. "
        "In the hotel, Hemy runs without any cloud service.")


def _env() -> dict:
    out = {}
    try:
        with open(KEYFILE, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, _, v = line.partition("=")
                    out[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


def _request(path: str, body: dict | None = None, timeout: int = 120) -> bytes:
    env = _env()
    key = env.get("ELEVENLABS_API_KEY")
    if not key:
        raise SystemExit("no ElevenLabs key in " + KEYFILE)
    base = (env.get("ELEVENLABS_BASE_URL") or "https://api.elevenlabs.io").rstrip("/")
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(base + path, data=data, method="POST" if data else "GET",
                                 headers={"xi-api-key": key, "content-type": "application/json", "accept": "*/*",
                                          "user-agent": "deck-voice/1"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:   # never echo the request: it carries the key in a header
            msg = e.read()[:300].decode("utf-8", "replace")
            if e.code in (429, 500, 502, 503) and attempt < 3:
                time.sleep(4 * (attempt + 1))
                continue
            raise RuntimeError(f"ElevenLabs {path.split('?')[0]}: HTTP {e.code} {msg}") from None
        except urllib.error.URLError as e:
            if attempt < 3:
                time.sleep(4 * (attempt + 1))
                continue
            raise RuntimeError(f"ElevenLabs {path.split('?')[0]}: {e.reason}") from None
    raise RuntimeError("ElevenLabs: no answer")


def voice_config() -> dict:
    if not os.path.exists(CHOSEN):
        raise SystemExit("no " + CHOSEN + ": the film's voice is not chosen yet, so there is nothing to match")
    cfg = json.load(open(CHOSEN, encoding="utf-8"))
    r = (cfg.get("roles") or {}).get("hemy")
    if not r or not r.get("voice_id"):
        raise SystemExit("CHOSEN.json has no voice for the role hemy")
    say_as = dict(cfg.get("say_as") or {})
    say_as.update(r.get("say_as") or {})
    return {"name": r.get("name", ""), "voice_id": r["voice_id"], "model": r.get("model", cfg.get("model", "eleven_v4")),
            "settings": r.get("settings", cfg.get("default_settings", {})), "say_as": say_as}


def spoken(text: str, say_as: dict) -> str:
    """What is sent for a line: the film's pronunciations, and the screen's shorthand said as words."""
    t = text.replace(" = ", ", that is ").replace("·", ",").replace("…", "...")
    for a, b in (("1:07", "seven past one"), ("07:00", "seven"), ("70B", "seventy-B"), ("8B", "eight-B")):
        t = t.replace(a, b)
    t = re.sub(r"\s+", " ", t).strip()
    for a in sorted(say_as, key=len, reverse=True):
        t = t.replace(a, say_as[a])
    return t


def free_port(pref: int = 8049) -> int:
    for p in (pref, 0):
        s = socket.socket()
        try:
            s.bind(("127.0.0.1", p))
            port = s.getsockname()[1]
            s.close()
            return port
        except OSError:
            s.close()
    raise SystemExit("no free port")


def wait_memory() -> None:
    for _ in range(30):
        try:
            avail = int(next(l.split()[1] for l in open("/proc/meminfo") if l.startswith("MemAvailable:")))
        except Exception:
            return
        if avail >= 4 * 1024 * 1024:
            return
        print(f"MemAvailable {avail // 1024} MiB, under 4 GiB: waiting 10 s", file=sys.stderr)
        time.sleep(10)


def read_lines(url: str | None) -> list:
    """The tour's lines, from the deck (index.html?print=1&lines=1, headless chromium --dump-dom)."""
    chrome = os.environ.get("CHROME") or next((shutil.which(c) for c in ("chromium", "chromium-browser", "google-chrome-stable", "google-chrome") if shutil.which(c)), None)
    if not chrome:
        raise SystemExit("no chromium found (set CHROME=...)")
    srv = root = None
    try:
        if not url:
            port = free_port()
            root = tempfile.mkdtemp(prefix="hemy-guide-voice.")
            os.symlink(WEB, os.path.join(root, "static"))
            srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", root],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            url = f"http://127.0.0.1:{port}/static/guide/"
            for _ in range(60):
                try:
                    urllib.request.urlopen(url + "index.html", timeout=1).read(10)
                    break
                except Exception:
                    time.sleep(0.1)
        page = url if url.endswith(".html") else url.rstrip("/") + "/index.html"
        wait_memory()
        out = subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                              "--run-all-compositor-stages-before-draw", "--virtual-time-budget=25000", "--dump-dom",
                              page + "?print=1&lines=1"], capture_output=True, text=True, timeout=150)
        m = re.search(r'<script type="application/json" id="g-lines">(.*?)</script>', out.stdout, re.S)
        if not m:
            raise SystemExit("the deck gave no lines (is ?lines=1 in deck.js? did the page load?)")
        return json.loads(html.unescape(m.group(1)) if "&quot;" in m.group(1) else m.group(1))
    finally:
        if srv:
            srv.terminate()
        if root:
            try:
                os.unlink(os.path.join(root, "static"))
                os.rmdir(root)
            except OSError:
                pass


def file_for(v: dict, sent: str) -> str:
    h = hashlib.sha256(json.dumps({"voice": v["voice_id"], "model": v["model"], "settings": v["settings"],
                                   "format": FORMAT, "text": sent}, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:24]
    return h + ".mp3"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="list the lines and characters; send nothing")
    ap.add_argument("--usage", action="store_true", help="characters used and left on the key's plan")
    ap.add_argument("--url", help="the guide's URL (default: a static server started here on port 8049)")
    ap.add_argument("--only", help="comma-separated step ids (e.g. meter-0,close-4)")
    args = ap.parse_args()
    if args.usage:
        d = json.loads(_request("/v1/user/subscription"))
        print(json.dumps({"tier": d.get("tier"), "used": d.get("character_count"), "limit": d.get("character_limit")}))
        return 0
    v = voice_config()
    lines = [l for l in read_lines(args.url) if l.get("text")]
    if args.only:
        keep = set(args.only.split(","))
        lines = [l for l in lines if l["id"] in keep]
    os.makedirs(VOICE_DIR, exist_ok=True)
    try:
        man = json.load(open(MANIFEST, encoding="utf-8"))
    except (OSError, ValueError):
        man = {}
    entries = dict(man.get("lines") or {}) if args.only else {}
    todo, chars = [], 0
    for l in lines:
        sent = spoken(l["text"], v["say_as"])
        f = file_for(v, sent)
        path = os.path.join(VOICE_DIR, f)
        if not (os.path.exists(path) and os.path.getsize(path) > 500):
            todo.append((l, sent, f, path))
            chars += len(sent)
        entries[l["id"]] = {"file": f, "text": l["text"]}
    print(f"{len(lines)} lines, {len(todo)} to render, {chars} characters to send (voice: {v['name'] or v['voice_id']}, {v['model']})")
    if args.dry_run:
        for l, sent, f, _ in todo:
            print(f"  {l['id']:>12}  {len(sent):4d}  {sent[:110]}")
        return 0
    sent_total = 0
    for i, (l, sent, f, path) in enumerate(todo, 1):
        body = {"text": sent, "model_id": v["model"], "voice_settings": v["settings"]}
        audio = _request(f"/v1/text-to-speech/{v['voice_id']}?output_format={FORMAT}", body)
        if len(audio) < 500:
            raise RuntimeError("ElevenLabs returned no audio for " + l["id"])
        tmp = path + ".part"
        with open(tmp, "wb") as fh:
            fh.write(audio)
        os.replace(tmp, path)
        sent_total += len(sent)
        print(f"  [{i}/{len(todo)}] {l['id']} ({len(sent)} characters)")
    ledger = list(man.get("ledger") or [])
    if sent_total:
        ledger.append({"at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "characters": sent_total, "lines": len(todo)})
    man = {
        "note": NOTE,
        "about": "Written by pitch/tools/guide_voice.py. Each step id maps to an mp3 and the exact text the tour shows; "
                 "the deck plays a file only when the text still matches. The voice is synthetic (a cloud voice service), made for "
                 "this presentation only; the product uses no cloud service.",
        "voice": {"role": "hemy", "name": v["name"], "voice_id": v["voice_id"], "model": v["model"], "format": FORMAT},
        "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "ledger": ledger,
        "lines": entries,
    }
    tmp = MANIFEST + ".part"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(man, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, MANIFEST)
    print(f"manifest: {len(entries)} lines, {sent_total} characters sent this run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
