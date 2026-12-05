"""ElevenLabs text to speech for the film and the deck, with a cache on disk. Used only to PRODUCE the film's and the
deck's voices; never part of the product (in the hotel, Hemy runs without any cloud service).

    python3 -I pitch/video/tools/eleven.py say ROLE "text" OUT.wav     # one line in the voice of ROLE (CHOSEN.json)
    python3 -I pitch/video/tools/eleven.py usage                       # characters used / left on the key's plan
    python3 -I pitch/video/tools/eleven.py samples                     # the voice samples in pitch/video/voices/

As a module: from eleven import Voices; v = Voices(); wav = v.say("hemy", "text") -> path of a 48 kHz mono wav.

- The key is read from hemy/state/elevenlabs.env (ELEVENLABS_API_KEY, ELEVENLABS_BASE_URL) and never printed or
  written anywhere. Without that file, available() is False and the callers fall back to Piper.
- Only the text to be spoken is sent (with the voice id, model and settings): no names of people, no e-mail.
- Cache: pitch/video/voices/cache/<sha256 of voice, model, settings, format and the text sent>.mp3 (+ .json with
  what was sent). A line that did not change is never rendered again, so a re-cut after 12:00 costs only the lines
  whose numbers changed.
- Pronunciation: CHOSEN.json "say_as" maps a word in the caption to what is sent (a respelling or IPA in slashes for
  eleven_v4). Captions and NARRATION.md keep the real spelling.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.dirname(HERE)
HEMY = os.path.dirname(os.path.dirname(VIDEO))
VOICES = os.path.join(VIDEO, "voices")
CACHE = os.path.join(VOICES, "cache")
CHOSEN = os.path.join(VOICES, "CHOSEN.json")
KEYFILE = os.environ.get("ELEVENLABS_ENV") or os.path.join(HEMY, "state", "elevenlabs.env")
FORMAT = "mp3_44100_192"
RATE = 48000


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


def available() -> bool:
    return bool(_env().get("ELEVENLABS_API_KEY"))


def _request(path: str, body: dict | None = None, timeout: int = 120) -> bytes:
    env = _env()
    key = env.get("ELEVENLABS_API_KEY")
    if not key:
        raise RuntimeError("no ElevenLabs key file (" + KEYFILE + ")")
    base = env.get("ELEVENLABS_BASE_URL") or "https://api.elevenlabs.io"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(base.rstrip("/") + path, data=data, method="POST" if data else "GET",
                                 headers={"xi-api-key": key, "content-type": "application/json", "accept": "*/*",
                                          "user-agent": "film-voice/1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:   # never echo the request (it carries the key in a header)
        msg = e.read()[:400].decode("utf-8", "replace")
        raise RuntimeError(f"ElevenLabs {path.split('?')[0]}: HTTP {e.code} {msg}") from None


def usage() -> dict:
    d = json.loads(_request("/v1/user/subscription"))
    return {"tier": d.get("tier"), "used": d.get("character_count"), "limit": d.get("character_limit")}


def _ledger(n: int, what: str) -> None:
    os.makedirs(VOICES, exist_ok=True)
    with open(os.path.join(VOICES, "ledger.tsv"), "a", encoding="utf-8") as fh:
        import datetime
        fh.write(f"{datetime.datetime.now().astimezone().isoformat(timespec='seconds')}\t{n}\t{what}\n")


def render(voice_id: str, model: str, settings: dict, sent: str, extra: dict | None = None,
           timestamps: bool = False) -> str:
    """The cached mp3 for exactly this request; renders it once. With timestamps, the character timings are kept
    next to it (<hash>.align.json, from the with-timestamps endpoint)."""
    os.makedirs(CACHE, exist_ok=True)
    body = {"text": sent, "model_id": model, "voice_settings": settings}
    body.update(extra or {})
    key = hashlib.sha256(json.dumps({"voice": voice_id, "body": body, "format": FORMAT, **({"ts": 1} if timestamps else {})},
                                    sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:24]
    mp3 = os.path.join(CACHE, key + ".mp3")
    if os.path.exists(mp3) and os.path.getsize(mp3) > 500:
        return mp3
    if timestamps:
        import base64
        d = json.loads(_request(f"/v1/text-to-speech/{voice_id}/with-timestamps?output_format={FORMAT}", body))
        audio = base64.b64decode(d.get("audio_base64") or "")
        json.dump({"alignment": d.get("alignment"), "normalized_alignment": d.get("normalized_alignment")},
                  open(os.path.join(CACHE, key + ".align.json"), "w"), ensure_ascii=False)
    else:
        audio = _request(f"/v1/text-to-speech/{voice_id}?output_format={FORMAT}", body)
    if len(audio) < 500:
        raise RuntimeError("ElevenLabs returned no audio for a line")
    tmp = mp3 + ".part"
    with open(tmp, "wb") as fh:
        fh.write(audio)
    os.replace(tmp, mp3)
    json.dump({"voice_id": voice_id, "body": body, "format": FORMAT, "timestamps": timestamps},
              open(os.path.join(CACHE, key + ".json"), "w"), ensure_ascii=False, indent=1)
    _ledger(len(sent), f"{voice_id} {model}")
    return mp3


def alignment(mp3: str) -> dict | None:
    f = mp3[:-4] + ".align.json"
    try:
        return json.load(open(f, encoding="utf-8")).get("alignment")
    except (OSError, ValueError):
        return None


def to_wav(src: str, out: str, rate: int = RATE, speed: float = 1.0) -> str:
    """mp3 -> mono wav, the silence at both ends trimmed (so lines can be placed exactly); optional tempo change."""
    af = ["silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.02",
          "areverse", "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05", "areverse"]
    if abs(speed - 1.0) > 0.005:
        af.append(f"atempo={speed:.3f}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", ",".join(af), "-ac", "1", "-ar", str(rate),
                    "-c:a", "pcm_s16le", out], check=True)
    return out


def wav_len(path: str) -> float:
    import wave
    with wave.open(path) as w:
        return w.getnframes() / float(w.getframerate())


class Voices:
    """The roles of CHOSEN.json (hemy, narrator, lena, stranger, manager): text -> wav, cached."""

    def __init__(self, chosen: str = CHOSEN, overrides: dict | None = None):
        self.cfg = json.load(open(chosen, encoding="utf-8"))
        for role, vid in (overrides or {}).items():
            if role in self.cfg["roles"] and vid:
                self.cfg["roles"][role]["voice_id"] = self._resolve(vid)

    def _resolve(self, v: str) -> str:
        # a voice may be given by name (as in the samples) or by id
        names = {c["name"].lower(): c["voice_id"] for c in self.cfg.get("candidates", [])}
        return names.get(v.lower(), v)

    def sent_text(self, role: str, text: str) -> str:
        r = self.cfg["roles"][role]
        say_as = dict(self.cfg.get("say_as", {}))
        say_as.update(r.get("say_as", {}))
        for a in sorted(say_as, key=len, reverse=True):
            text = text.replace(a, say_as[a])
        return text

    def say(self, role: str, text: str, out: str, speed: float = 1.0) -> dict:
        """Render one line; returns {wav, dur, words: [{start, end}] (seconds in the wav), sent, voice}.
        The wav starts 30 ms before the first word and ends 120 ms after the last (from the alignment), so lines can
        be placed exactly; speed > 1 shortens it with ffmpeg's atempo (pitch kept)."""
        r = self.cfg["roles"][role]
        sent = self.sent_text(role, text)
        model = r.get("model", self.cfg.get("model", "eleven_v4"))
        mp3 = render(r["voice_id"], model, r.get("settings", self.cfg.get("default_settings", {})), sent, r.get("extra"),
                     timestamps=True)
        al = alignment(mp3)
        t0, t1, words = 0.0, None, []
        if al and al.get("characters"):
            ch, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
            idx = [i for i, c in enumerate(ch) if c.strip()]
            if idx:
                t0 = max(0.0, st[idx[0]] - 0.03)
                t1 = en[idx[-1]] + 0.12
                w0 = None
                for i, c in enumerate(ch + [" "]):
                    if c.strip() and w0 is None:
                        w0 = i
                    elif not c.strip() and w0 is not None:
                        words.append({"start": st[w0] - t0, "end": en[i - 1] - t0, "w": "".join(ch[w0:i])})
                        w0 = None
        af = [f"atrim=start={t0:.3f}" + (f":end={t1:.3f}" if t1 else ""), "asetpts=PTS-STARTPTS"]
        if t1 is None:
            af = ["silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.02", "areverse",
                  "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05", "areverse"]
        if abs(speed - 1.0) > 0.005:
            af.append(f"atempo={speed:.3f}")
            words = [{"start": w["start"] / speed, "end": w["end"] / speed, "w": w["w"]} for w in words]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-af", ",".join(af), "-ac", "1", "-ar", str(RATE),
                        "-c:a", "pcm_s16le", out], check=True)
        return {"wav": out, "dur": round(wav_len(out), 3), "words": words, "sent": sent,
                "voice": r.get("name", r["voice_id"]), "model": model, "mp3": os.path.basename(mp3)}

    def describe(self, role: str) -> str:
        r = self.cfg["roles"][role]
        return f"{r.get('name', r['voice_id'])} ({r.get('model', self.cfg.get('model'))})"


def samples() -> None:
    """Short samples of the candidate voices (the same two lines for every Hemy candidate)."""
    cfg = json.load(open(CHOSEN, encoding="utf-8"))
    os.makedirs(os.path.join(VOICES, "samples"), exist_ok=True)
    for c in cfg["candidates"]:
        lines = cfg["sample_lines"][c["for"]]
        for i, line in enumerate(lines):
            sent = line
            for a in sorted(cfg.get("say_as", {}), key=len, reverse=True):
                sent = sent.replace(a, cfg["say_as"][a])
            mp3 = render(c["voice_id"], c.get("model", cfg.get("model", "eleven_v4")), c.get("settings", cfg["default_settings"]), sent)
            out = os.path.join(VOICES, "samples", f"{c['for']}-{c['name'].lower()}-{i + 1}.mp3")
            subprocess.run(["cp", mp3, out], check=True)
            print("sample", out)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "usage"
    if cmd == "usage":
        print(json.dumps(usage()))
    elif cmd == "say":
        print(json.dumps(Voices().say(sys.argv[2], sys.argv[3], sys.argv[4])))
    elif cmd == "samples":
        samples()
    else:
        print(__doc__)
        sys.exit(2)
