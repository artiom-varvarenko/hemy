#!/usr/bin/env python3
"""Fetch the public evaluation audio for the Hemy voice benchmark.

Audio lands in src/data/eval/voice/audio/ (git-ignored, never committed); one manifest line per clip goes to
src/data/eval/voice/manifest.jsonl (paths relative to src/data/eval/voice/). Every clip carries its SHA-256.

Sources (public, pinned to a revision; licences checked 4 Dec 2026):
  fleurs  google/fleurs @70bb2e84 (CC-BY-4.0). The first N test clips per language, one recording per sentence,
          streamed from data/<lang>/audio/test.tar.gz: only the start of each 0.3-0.6 GB archive is downloaded.
  spc_r   i4ds/spc_r @3904c565 (CC-BY-4.0). Swiss Parliaments Corpus Re-Imagined: Bern cantonal parliament,
          Swiss German speech with Standard German text. N test rows spread evenly over the 679-row test split,
          via the Hugging Face datasets-server rows API (MP3, converted to 16 kHz mono WAV with ffmpeg).
  css     github.com/HackApertus/basel-css @e1cdcaea (repo licence Apache-2.0). The CSS challenge's 10 voice
          messages: Basel, Bern, Valais and central Swiss German, and French. 16 kHz mono WAV.
  asgdts  All Swiss German Dialects Test Set v1 (FHNW, README: "License: MIT"): Common Voice sentences read aloud
          in dialect, labelled with the speaker's canton. One 1.6 GB zip on Dropbox (no revision pin: the archive
          size is checked instead); HTTP range requests read the metadata and stream the stored clips.tar from its
          start until a quota per canton is met (a few MB). FLAC 44.1 kHz -> 16 kHz mono WAV with ffmpeg.
          The same quota as the research role's probe (docs/voice/research-swiss.md 2.3) gives the same 74 clips.

Run (from hemy/, with -I because the downloaded files are untrusted data):
  .venv/bin/python -I src/tools/voice/fetch_eval_audio.py --sets fleurs,spc_r,css --per-lang 20 --spc-n 50
  .venv/bin/python -I src/tools/voice/fetch_eval_audio.py --sets asgdts     # adds ASGDTS, keeps the other lines
Held-out test blocks of docs/voice/VOICE.md 8.1 (added by the voice-evaluation role; they go to their own manifest,
so the DEV lines of manifest.jsonl are never replaced):
  # T-C: ASGDTS speakers that are not among the DEV speakers, at most 4 clips per speaker
  .venv/bin/python -I src/tools/voice/fetch_eval_audio.py --sets asgdts --manifest-out manifest_test.jsonl \
      --exclude-speakers-from manifest.jsonl --max-per-speaker 4 \
      --asgdts-quota BL=25,BE=15,ZH=15,SG=10,AG=10,TG=10,SO=10,LU=10,ZG=5,GR=5,VS=4
  # T-D: FLEURS lb_lu and pl_pl, 10 each (the 12 lb_lu clips of the research probe are skipped)
  .venv/bin/python -I src/tools/voice/fetch_eval_audio.py --sets fleurs --langs lb_lu,pl_pl --per-lang 10 \
      --manifest-out manifest_test.jsonl
Needs: Python 3.10+ standard library, curl-free (urllib), ffmpeg on PATH (spc_r and asgdts).
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import csv
import hashlib
import io
import json
import os
import re
import shutil
import struct
import subprocess
import tarfile
import tempfile
import time
import urllib.parse
import urllib.request
import wave
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve()
SRC = HERE.parents[2]                       # hemy/src
DATA = SRC / "data" / "eval" / "voice"
UA = "hemy-voice-eval/1.0"

FLEURS_REV = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"
FLEURS = {  # FLEURS config -> Whisper language code expected
    "en_us": "en", "de_de": "de", "fr_fr": "fr", "it_it": "it", "es_419": "es", "pt_br": "pt", "nl_nl": "nl",
    "ru_ru": "ru", "uk_ua": "uk", "ar_eg": "ar", "cmn_hans_cn": "zh", "ja_jp": "ja", "tr_tr": "tr",
}
# T-D (VOICE.md 8.1): the de/lb boundary and one more "other" language. Not in the default --langs.
FLEURS_EXTRA = {"lb_lu": "lb", "pl_pl": "pl"}
FLEURS_ALL = {**FLEURS, **FLEURS_EXTRA}
# The research role's Luxembourgish probe (research-swiss.md 2.3) listened to these 12 lb_lu test clips; they informed
# the "lb -> Deutsch" rule, so the held-out block skips them.
FLEURS_SKIP = {"lb_lu": {
    "10000913250618525216", "10008890357914122973", "10016671514410824902", "10033413767130530404",
    "10076577964555127432", "10086690857287099407", "10109464021155858342", "10125838451729436894",
    "10164417489955253085", "10166638436019770083", "10168514833818665255", "10211933757893971072"}}
SPC_REV = "3904c5654ffdfaa4475fcc3d00aed643c2fc976c"
SPC_ROWS = 679
CSS_REV = "e1cdcaea533198d7b47ff3116fff620ac8f510e7"
CSS = {  # file -> (expected Whisper code, variety, sha256)
    "01_basel_frage01.wav": ("de", "gsw-BS Basel German", "7b58feaeb58197c1f910dd88018bc4d2cf8de293c083592d83d9caf912ddc814"),
    "02_basel_frage02.wav": ("de", "gsw-BS Basel German", "04307c41053115b28415295cda943e9a0d985d462ea2957559f6e286602a0f67"),
    "03_french_frage03.wav": ("fr", "fr French (CSS speaker L.)", "df8194e04379f04fa030b0aa4a82c6c011fa6b9d8b66d90526679ab568edfc96"),
    "04_french_frage04.wav": ("fr", "fr French (CSS speaker L.)", "6978ecd7ca0a47ecbecf1ec387101b4dc4b62e1320da6cbc2f3ec8c4d9e8a35b"),
    "05_bern_frage05.wav": ("de", "gsw-BE Bern German", "0c26032507b06b8c0dca4086ab0f94e7e14e4b2d779cbbb89cbd4d67a48755e1"),
    "06_bern_frage06.wav": ("de", "gsw-BE Bern German", "3ff072b9426d9d257c4f6cc95f0581db9da6094bd2f14a784a9c5624bb52abdc"),
    "07_wallis_frage07.wav": ("de", "gsw-VS Valais German", "5770fc0954917e335cdc89e48d0b72fcdac69948302e440dbe7dc6c3608974c3"),
    "08_wallis_frage08.wav": ("de", "gsw-VS Valais German", "03143bc1a0d3eb644f9c22352a83544b5d0a3db51c8895c344b5cccab09ab4f1"),
    "09_innerschweiz_frage09.wav": ("de", "gsw central Swiss German", "abfc902d6f7a248e3d5981256b60c718a9fd9a72a2b5a2edf91d76d20352efa2"),
    "10_innerschweiz_frage10.wav": ("de", "gsw central Swiss German", "da0a6761c3dc2b93d714bd21b67d4893acfe69845566980901b372ad7540c411"),
}
SAFE_NAME = re.compile(r"[0-9A-Za-z_.-]{1,120}\.wav")
ASGDTS_URL = "https://www.dropbox.com/s/rfmjqkdjox7xstq/clickworker_collection_1.zip?dl=1"
ASGDTS_SIZE = 1_603_017_371  # archive size on 4 Dec 2026; Dropbox has no revision pin, so the size is checked
ASGDTS_DIR = "Clickworker_Test_Set/"
ASGDTS_QUOTA = "BL=12,BE=10,ZH=10,VS=10,SG=6,AG=6,LU=6,GR=6,FR=4,UR=4"  # = the research role's probe
CANTONS = {"AG": "Aargau", "AI": "Appenzell Innerrhoden", "AR": "Appenzell Ausserrhoden", "BE": "Bern",
           "BL": "Basel (BS and BL)", "FR": "Fribourg", "GL": "Glarus", "GR": "Grisons", "LU": "Lucerne",
           "NW": "Nidwalden", "OW": "Obwalden", "SG": "St. Gallen", "SH": "Schaffhausen", "SO": "Solothurn",
           "SZ": "Schwyz", "TG": "Thurgau", "UR": "Uri", "VS": "Valais", "ZG": "Zug", "ZH": "Zurich"}
SAFE_FLAC = re.compile(r"[0-9a-f-]{36}\.flac")


def http_get(url: str, timeout: float = 60.0, tries: int = 4) -> bytes:
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001 - retry on any network error
            if i == tries - 1:
                raise
            print(f"  retry {i + 1} {url[:90]}: {e}")
            time.sleep(2 + 2 * i)
    raise RuntimeError("unreachable")


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def wav_seconds(path: Path) -> float | None:
    try:
        with wave.open(str(path), "rb") as w:
            return round(w.getnframes() / w.getframerate(), 3)
    except Exception:  # noqa: BLE001 - FLEURS ships float32 WAV, which the wave module refuses: read the RIFF header
        b = path.read_bytes()
        if b[:4] != b"RIFF" or b[8:12] != b"WAVE":
            return None
        i, rate, block, size = 12, None, None, None
        while i + 8 <= len(b):
            cid, n = b[i:i + 4], int.from_bytes(b[i + 4:i + 8], "little")
            if cid == b"fmt ":
                rate = int.from_bytes(b[i + 12:i + 16], "little")
                block = int.from_bytes(b[i + 20:i + 22], "little")
            elif cid == b"data":
                size = n
                break
            i += 8 + n + (n & 1)
        return round(size / block / rate, 3) if rate and block and size else None


def fetch_fleurs_lang(cfg: str, n: int) -> list[dict]:
    base = f"https://huggingface.co/datasets/google/fleurs/resolve/{FLEURS_REV}/data/{cfg}"
    rows = {}
    for line in http_get(f"{base}/test.tsv").decode("utf-8").splitlines():
        p = line.split("\t")
        if len(p) >= 4:
            rows[p[1]] = {"sid": p[0], "raw": p[2], "norm": p[3],
                          "gender": p[6] if len(p) > 6 else None}
    outdir = DATA / "audio" / "fleurs" / cfg
    outdir.mkdir(parents=True, exist_ok=True)
    got, seen = [], set()
    req = urllib.request.Request(f"{base}/audio/test.tar.gz", headers={"User-Agent": UA})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=120) as resp, tarfile.open(fileobj=resp, mode="r|gz") as tar:
        for m in tar:
            if not m.isfile():
                continue
            name = os.path.basename(m.name)
            if not SAFE_NAME.fullmatch(name) or name not in rows or rows[name]["sid"] in seen:
                continue
            if name[:-4] in FLEURS_SKIP.get(cfg, ()):
                continue
            f = tar.extractfile(m)
            if f is None:
                continue
            data = f.read()
            dst = outdir / name
            dst.write_bytes(data)
            seen.add(rows[name]["sid"])
            got.append({
                "set": "fleurs", "id": f"fleurs/{cfg}/{name[:-4]}", "path": str(dst.relative_to(DATA)),
                "lang": FLEURS_ALL[cfg], "variety": cfg, "text": rows[name]["raw"], "text_norm": rows[name]["norm"],
                "gender": rows[name]["gender"], "seconds": wav_seconds(dst), "sha256": sha256(data),
                "license": "CC-BY-4.0", "source": f"hf://datasets/google/fleurs@{FLEURS_REV}/data/{cfg}/audio/test.tar.gz",
            })
            if len(got) >= n:
                break
    print(f"  fleurs {cfg}: {len(got)} clips in {time.time() - t0:.1f} s")
    return got


def fetch_spc_r(n: int) -> list[dict]:
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is needed for spc_r (MP3 -> WAV)")
    want = sorted({round(i * SPC_ROWS / n) for i in range(n)})
    outdir = DATA / "audio" / "spc_r"
    outdir.mkdir(parents=True, exist_ok=True)
    got = []
    tmp = Path(tempfile.mkdtemp(prefix="spc_r_"))  # own new, empty folder for the untrusted MP3s
    try:
        for off in range(0, SPC_ROWS, 100):
            batch = [w for w in want if off <= w < off + 100]
            if not batch:
                continue
            q = urllib.parse.urlencode({"dataset": "i4ds/spc_r", "config": "default", "split": "test",
                                        "offset": off, "length": 100})
            js = json.loads(http_get(f"https://datasets-server.huggingface.co/rows?{q}", timeout=120))
            for r in js["rows"]:
                idx = r["row_idx"]
                if idx not in batch:
                    continue
                row = r["row"]
                src = row["audio"][0]["src"] if isinstance(row["audio"], list) else row["audio"]["src"]
                if f"/{SPC_REV}/" not in src:
                    raise SystemExit(f"datasets-server serves another revision than {SPC_REV}: {src[:140]}")
                mp3 = http_get(src, timeout=120)
                mp3_path = tmp / f"row{idx}.mp3"
                mp3_path.write_bytes(mp3)
                dst = outdir / f"spc_r_test_{idx:04d}.wav"
                subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(mp3_path), "-ac", "1",
                                "-ar", "16000", "-c:a", "pcm_s16le", "-map_metadata", "-1", str(dst)], check=True)
                got.append({
                    "set": "spc_r", "id": f"spc_r/test/{idx}", "path": str(dst.relative_to(DATA)), "lang": "de",
                    "variety": "gsw-BE parliament (Bern cantonal parliament; mostly Bernese German, not verified per clip)",
                    "text": row["text"], "num_segments": row.get("num_segments"), "seconds": wav_seconds(dst),
                    "sha256": sha256(dst.read_bytes()), "sha256_mp3": sha256(mp3), "license": "CC-BY-4.0",
                    "source": f"hf://datasets/i4ds/spc_r@{SPC_REV} test row {idx} (datasets-server rows API)",
                })
            print(f"  spc_r rows {off}-{off + 99}: {len(got)} clips so far")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return got


def css_refs() -> dict[str, str]:
    md = http_get(f"https://raw.githubusercontent.com/HackApertus/basel-css/{CSS_REV}/data/data_description.md").decode()
    refs, cur = {}, None
    for line in md.splitlines():
        m = re.search(r"\*\*Datei:\*\*\s*(\d\d)_", line)
        if m:
            cur = m.group(1)
            continue
        m = re.search(r"\*\*Kundenfrage(?: \((FR|DE)\))?:\*\*\s*„(.*)“", line)
        if m and cur and (m.group(1) in (None, "FR")) and cur not in refs:
            refs[cur] = m.group(2)
    return refs


def fetch_css() -> list[dict]:
    outdir = DATA / "audio" / "css"
    outdir.mkdir(parents=True, exist_ok=True)
    refs = css_refs()
    got = []
    for name, (lang, variety, want) in CSS.items():
        dst = outdir / name
        if not (dst.exists() and sha256(dst.read_bytes()) == want):
            data = http_get(f"https://raw.githubusercontent.com/HackApertus/basel-css/{CSS_REV}/data/{name}")
            if sha256(data) != want:
                raise SystemExit(f"checksum mismatch for {name}")
            dst.write_bytes(data)
        got.append({
            "set": "css", "id": f"css/{name[:-4]}", "path": str(dst.relative_to(DATA)), "lang": lang,
            "variety": variety, "text": refs.get(name[:2]), "seconds": wav_seconds(dst), "sha256": want,
            "license": "Apache-2.0 (challenge repo licence; read-aloud script, speakers spoke it in dialect)",
            "source": f"github.com/HackApertus/basel-css@{CSS_REV}/data/{name}",
        })
    print(f"  css: {len(got)} clips")
    return got


class HttpRangeFile(io.RawIOBase):
    """Read-only, seekable file over HTTP Range requests (only the bytes asked for are downloaded).

    Adapted from the research role's rangezip.py. The URL is re-requested every time because Dropbox answers
    ?dl=1 with a redirect to a short-lived link."""

    def __init__(self, url: str):
        self.url = url
        req = urllib.request.Request(url, headers={"Range": "bytes=0-0", "User-Agent": "Mozilla/5.0 " + UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            self.size = int(r.headers["Content-Range"].split("/")[1])
        self.pos = 0
        self.fetched = 0

    def seekable(self) -> bool:
        return True

    def readable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, off: int, whence: int = 0) -> int:
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.size + off
        return self.pos

    def read(self, n: int = -1) -> bytes:
        if n is None or n < 0:
            n = self.size - self.pos
        if n == 0 or self.pos >= self.size:
            return b""
        end = min(self.size, self.pos + n) - 1
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{end}",
                                                        "User-Agent": "Mozilla/5.0 " + UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        self.pos += len(data)
        self.fetched += len(data)
        return data

    def readinto(self, b) -> int:  # noqa: ANN001
        d = self.read(len(b))
        b[:len(d)] = d
        return len(d)


def fetch_asgdts(quota_spec: str, exclude_speakers: frozenset = frozenset(), max_per_speaker: int = 0) -> list[dict]:
    """exclude_speakers / max_per_speaker: the held-out block T-C (VOICE.md 8.1) takes only speakers that are not in
    DEV and at most N clips per speaker. A quota the metadata says cannot be met is lowered first (and printed), so the
    stream stops as soon as every reachable quota is full instead of reading the whole 1.6 GB tar."""
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is needed for asgdts (FLAC 44.1 kHz -> 16 kHz WAV)")
    quota = {k: int(v) for k, v in (x.split("=") for x in quota_spec.split(","))}
    f = HttpRangeFile(ASGDTS_URL)
    if f.size != ASGDTS_SIZE:
        raise SystemExit(f"ASGDTS archive is {f.size} bytes, expected {ASGDTS_SIZE}: the file changed, check it first")
    z = zipfile.ZipFile(io.BufferedReader(f, buffer_size=1 << 16))
    readme = z.read(ASGDTS_DIR + "README.txt").decode("utf-8", "replace")
    if not re.search(r"License:\s*MIT", readme):
        raise SystemExit("ASGDTS README no longer says 'License: MIT'")
    meta = z.read(ASGDTS_DIR + "all.tsv").decode("utf-8")
    rows = {r["path"]: r for r in csv.DictReader(io.StringIO(meta), delimiter="\t")}
    if exclude_speakers or max_per_speaker:
        per_spk = collections.Counter((r["accent"], r["client_id"]) for r in rows.values()
                                      if r["client_id"] not in exclude_speakers)
        reach: collections.Counter = collections.Counter()
        for (acc, _spk), n in per_spk.items():
            reach[acc] += min(n, max_per_speaker) if max_per_speaker else n
        for acc in list(quota):
            if reach[acc] < quota[acc]:
                print(f"  asgdts {acc}: quota {quota[acc]} lowered to {reach[acc]} (new speakers "
                      f"{sum(1 for (a, _s) in per_spk if a == acc)}, cap {max_per_speaker or '-'} per speaker)")
                quota[acc] = reach[acc]
        quota = {k: v for k, v in quota.items() if v > 0}
    per_speaker: collections.Counter = collections.Counter()
    info = z.getinfo(ASGDTS_DIR + "clips.tar")
    if info.compress_type != zipfile.ZIP_STORED:
        raise SystemExit("clips.tar is compressed inside the zip; streaming it needs another approach")
    f.seek(info.header_offset)
    hdr = f.read(30)
    n_name, n_extra = struct.unpack("<HH", hdr[26:30])
    start = info.header_offset + 30 + n_name + n_extra
    outdir = DATA / "audio" / "asgdts"
    outdir.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="asgdts_"))  # own new, empty folder for the untrusted FLAC files
    got: collections.Counter = collections.Counter()
    out, seen, t0 = [], 0, time.time()
    req = urllib.request.Request(ASGDTS_URL, headers={"Range": f"bytes={start}-{start + info.file_size - 1}",
                                                      "User-Agent": "Mozilla/5.0 " + UA})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp, tarfile.open(fileobj=resp, mode="r|") as tf:
            for m in tf:
                if not m.isfile():
                    continue
                seen += 1
                name = os.path.basename(m.name)
                r = rows.get(name)
                if r is None or not SAFE_FLAC.fullmatch(name) or got[r["accent"]] >= quota.get(r["accent"], 0):
                    continue
                if r["client_id"] in exclude_speakers:
                    continue
                if max_per_speaker and per_speaker[r["client_id"]] >= max_per_speaker:
                    continue
                src = tf.extractfile(m)
                if src is None:
                    continue
                data = src.read()
                flac = tmp / name
                flac.write_bytes(data)
                dst = outdir / (name[:-5] + ".wav")
                subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(flac), "-ac", "1", "-ar", "16000",
                                "-c:a", "pcm_s16le", "-map_metadata", "-1", str(dst)], check=True)
                flac.unlink()
                acc = r["accent"]
                got[acc] += 1
                per_speaker[r["client_id"]] += 1
                if seen % 500 == 0 or len(out) % 20 == 19:
                    print(f"  asgdts: {len(out) + 1} clips, {seen} members scanned, {dict(got)}", flush=True)
                out.append({
                    "set": "asgdts", "id": f"asgdts/{name[:-5]}", "path": str(dst.relative_to(DATA)), "lang": "de",
                    "variety": f"gsw-{acc} {CANTONS.get(acc, acc)} (read Common Voice sentence)", "canton": acc,
                    "speaker": r["client_id"], "text": r["sentence"], "seconds": wav_seconds(dst),
                    "sha256": sha256(dst.read_bytes()), "sha256_flac": sha256(data),
                    "license": "MIT (ASGDTS v1 README)",
                    "source": f"ASGDTS v1, {ASGDTS_DIR}clips.tar/{name} in {ASGDTS_URL} ({ASGDTS_SIZE} bytes)",
                })
                if all(got[k] >= v for k, v in quota.items()):
                    break
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"  asgdts: {len(out)} clips, {len({x['speaker'] for x in out})} speakers, {dict(got)}; "
          f"{seen} tar members scanned in {time.time() - t0:.1f} s")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sets", default="fleurs,spc_r,css")
    ap.add_argument("--per-lang", type=int, default=20, help="FLEURS clips per language")
    ap.add_argument("--langs", default=",".join(FLEURS), help="FLEURS configs")
    ap.add_argument("--spc-n", type=int, default=50, help="SPC_R test clips")
    ap.add_argument("--asgdts-quota", default=ASGDTS_QUOTA, help="ASGDTS clips per canton label")
    ap.add_argument("--exclude-speakers-from", default="",
                    help="manifest (relative to src/data/eval/voice/) whose ASGDTS speakers are skipped (held-out T-C)")
    ap.add_argument("--max-per-speaker", type=int, default=0, help="ASGDTS: at most N clips per speaker (0 = no cap)")
    ap.add_argument("--manifest-out", default="manifest.jsonl",
                    help="manifest file in src/data/eval/voice/ to write (other sets' lines in it are kept)")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    sets = a.sets.split(",")
    bad = [c for c in a.langs.split(",") if c not in FLEURS_ALL]
    if "fleurs" in sets and bad:
        raise SystemExit(f"unknown FLEURS configs {bad}; known: {sorted(FLEURS_ALL)}")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+\.jsonl", a.manifest_out):
        raise SystemExit("--manifest-out must be a plain .jsonl file name inside src/data/eval/voice/")
    manifest = DATA / a.manifest_out
    exclude: frozenset = frozenset()
    if a.exclude_speakers_from:
        src_m = DATA / a.exclude_speakers_from
        exclude = frozenset(json.loads(x).get("speaker") for x in src_m.read_text().splitlines()
                            if x.strip() and json.loads(x)["set"] == "asgdts")
        print(f"  asgdts: excluding {len(exclude)} speakers listed in {src_m.name}")
    old = []
    if manifest.exists():  # keep other sets' lines when only some sets are re-fetched
        old = [json.loads(x) for x in manifest.read_text().splitlines() if x.strip()]
        old = [x for x in old if x["set"] not in sets]
    new: list[dict] = []
    if "fleurs" in sets:
        with cf.ThreadPoolExecutor(a.workers) as ex:
            for res in ex.map(lambda c: fetch_fleurs_lang(c, a.per_lang), a.langs.split(",")):
                new += res
    if "spc_r" in sets:
        new += fetch_spc_r(a.spc_n)
    if "css" in sets:
        new += fetch_css()
    if "asgdts" in sets:
        new += fetch_asgdts(a.asgdts_quota, exclude, a.max_per_speaker)
    rows = old + new
    manifest.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print(f"manifest: {manifest} ({len(rows)} clips)")


if __name__ == "__main__":
    main()
