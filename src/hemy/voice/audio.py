"""Audio in memory: one upload in, 16 kHz mono float32 out (docs/voice/VOICE.md 4.2 gate G0, section 7 P1).

- WAV PCM16 mono 16 kHz (what voice.js sends: a 44-byte RIFF header plus samples) is parsed from the bytes here,
  with no subprocess and no file.
- The service accepts only that (VOICE.md 5.7: anything else is 400 bad_audio; P1: no ffmpeg in the request path).
- For standalone testing, HEMY_VOICE_FFMPEG=1 also accepts anything else (WebM/Opus, Ogg, other WAV rates, channels
  or sample formats), decoded by ffmpeg through pipes: the bytes go to its stdin, raw 16 kHz mono PCM comes back on
  its stdout. ffmpeg may open no file and no URL (protocol whitelist "pipe"), and it stops after `max_s` + 0.5 s.
Audio is never written to disk and never logged.
"""
from __future__ import annotations

import os
import shutil
import struct
import subprocess

import numpy as np

SR = 16000
_PCM = 1
_EXTENSIBLE = 0xFFFE
_PCM_GUID_TAIL = b"\x00\x00\x00\x00\x10\x00\x80\x00\x00\xaa\x00\x38\x9b\x71"


class AudioError(Exception):
    """code: bad_audio (400) | too_long (413)."""

    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def wav_info(data: bytes) -> dict | None:
    """Parse a RIFF/WAVE header from bytes. -> {"format", "channels", "rate", "bits", "data": (start, end)} or None
    if the bytes are not a WAV file. Accepts a data chunk whose size field is 0 or 0xFFFFFFFF (streaming writers)."""
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return None
    pos, fmt, span = 12, None, None
    while pos + 8 <= len(data):
        cid, size = data[pos:pos + 4], struct.unpack("<I", data[pos + 4:pos + 8])[0]
        body = pos + 8
        if cid == b"fmt " and size >= 16:
            tag, ch, rate, _brate, _align, bits = struct.unpack("<HHIIHH", data[body:body + 16])
            if tag == _EXTENSIBLE and size >= 40 and data[body + 26:body + 40] == _PCM_GUID_TAIL:
                tag = struct.unpack("<H", data[body + 24:body + 26])[0]
            fmt = {"format": tag, "channels": ch, "rate": rate, "bits": bits}
        elif cid == b"data":
            end = len(data) if size in (0, 0xFFFFFFFF) or body + size > len(data) else body + size
            span = (body, end)
            break
        pos = body + size + (size & 1)
    if fmt is None or span is None:
        return None
    return {**fmt, "data": span}


def parse_wav_pcm16(data: bytes) -> np.ndarray | None:
    """WAV PCM16 mono 16 kHz -> float32 in [-1, 1]; None if the bytes are another format."""
    info = wav_info(data)
    if not info or info["format"] != _PCM or info["bits"] != 16 or info["channels"] != 1 or info["rate"] != SR:
        return None
    a, b = info["data"]
    raw = data[a:a + ((b - a) // 2) * 2]
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0


def ffmpeg_decode(data: bytes, max_s: float = 12.0, timeout: float = 10.0) -> np.ndarray:
    """Any container ffmpeg knows -> 16 kHz mono float32, through stdin/stdout pipes only."""
    exe = shutil.which("ffmpeg")
    if not exe:
        raise AudioError("bad_audio", "Send WAV PCM16 mono 16 kHz (no decoder for other formats here).")
    cmd = [exe, "-hide_banner", "-nostats", "-loglevel", "error", "-protocol_whitelist", "pipe",
           "-i", "pipe:0", "-map", "0:a:0", "-vn", "-sn", "-dn", "-t", f"{max_s + 0.5:.2f}",
           "-f", "s16le", "-acodec", "pcm_s16le", "-ac", "1", "-ar", str(SR), "pipe:1"]
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LC_ALL": "C"}
    try:
        p = subprocess.run(cmd, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout,
                           env=env, cwd="/", check=False)
    except subprocess.TimeoutExpired as e:
        raise AudioError("bad_audio", "The audio could not be decoded in time.") from e
    if p.returncode != 0 or len(p.stdout) < 2:
        raise AudioError("bad_audio", "The audio could not be decoded.")
    raw = p.stdout[:(len(p.stdout) // 2) * 2]
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0


def decode(data: bytes, *, allow_ffmpeg: bool = True, max_s: float = 12.0) -> np.ndarray:
    """G0: an upload -> 16 kHz mono float32. Raises AudioError bad_audio (400) or too_long (413)."""
    if not data:
        raise AudioError("bad_audio", "No audio was sent.")
    audio = parse_wav_pcm16(data)
    if audio is None:
        if not allow_ffmpeg:
            raise AudioError("bad_audio", "Send WAV PCM16 mono 16 kHz.")
        audio = ffmpeg_decode(data, max_s=max_s)
    if audio.size == 0:
        raise AudioError("bad_audio", "The audio has no samples.")
    if audio.size > int((max_s + 0.05) * SR):
        raise AudioError("too_long", f"At most {max_s:g} s of audio per turn.", 413)
    return audio


def to_wav_pcm16(audio: np.ndarray, sr: int = SR) -> bytes:
    """float32 -> WAV PCM16 mono bytes (tests and tools)."""
    pcm = np.clip(np.round(np.asarray(audio, dtype=np.float64) * 32768.0), -32768, 32767).astype("<i2").tobytes()
    hdr = b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVE" + b"fmt " + struct.pack(
        "<IHHIIHH", 16, 1, 1, sr, sr * 2, 2, 16) + b"data" + struct.pack("<I", len(pcm))
    return hdr + pcm
