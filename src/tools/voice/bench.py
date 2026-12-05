#!/usr/bin/env python3
"""Hemy voice laptop benchmark: spoken-language ID and speech-to-text with open models on the CPU.

What it measures (offline; audio stays in RAM; only result files are written):
  * Silero VAD v6.3 (ONNX) finds the speech in each clip and the speech parts are joined, so "3 s" means three
    seconds of actual speech, the way a push-to-talk turn arrives after voice-activity detection.
  * Whisper large-v3-turbo (CTranslate2, int8, CPU) language ID on the first 1, 2, 3, 5 s of speech and on the whole
    clip (Whisper sees at most 30 s). Top-1 over all 99 Whisper languages ("open") and over a fixed candidate list
    ("closed": probabilities renormalised over CANDIDATES). Confidence, and latency split into features, encoder,
    language step.
  * --pad-audio-lengths: the same language ID with OpenAI-style padding (waveform padded with silence to 30 s before
    the log-Mel features) instead of faster-whisper's zero-padding of the features.
  * Speech-to-text on the 3 s and 5 s crops (greedy and beam 5), reusing the encoder output of the language step:
    one encoder pass gives the language and the transcript ("one pass").
  * Whole-clip error rate (beam 5, detected language) for clips that fit in one 30 s window (--wer-langs).
  * Memory: resident set after loading and peak (VmHWM); load average per clip (the laptop is shared).

Run from hemy/ (python -I because the audio files are downloaded data; OMP_WAIT_POLICY=PASSIVE helps when the CPU is
shared with other jobs):
  OMP_WAIT_POLICY=PASSIVE .venv/bin/python -I src/tools/voice/bench.py --threads 8 --per-lang 10 --spc-n 20
Inputs: src/data/eval/voice/manifest.jsonl (fetch_eval_audio.py) and the models from fetch_models.sh.
Outputs: per-clip JSONL (--out-jsonl), summary JSON (--out-json) and Markdown tables (stdout and --out-md).
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import statistics
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

# onnxruntime 1.32 has a telemetry client (TMPDIR/.ses, ~/.cache/Microsoft/DeveloperTools/.onnxruntime/, uploads to
# Microsoft) unless this is set before it is imported. The benchmark runs offline.
os.environ["ORT_DISABLE_TELEMETRY"] = "1"

HERE = Path(__file__).resolve()
SRC = HERE.parents[2]
DATA = SRC / "data" / "eval" / "voice"
MODELS = Path(os.environ.get("HEMY_VOICE_MODELS", Path.home() / "models" / "hemy-voice"))
SR = 16000
CANDIDATES = ["en", "de", "fr", "it", "es", "pt", "nl", "ru", "uk", "ar", "zh", "ja", "tr"]


# ---------------------------------------------------------------- environment
def proc_status(key: str) -> float:
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith(key + ":"):
            return int(line.split()[1]) / 1024.0  # MiB
    return float("nan")


def loadavg() -> float:
    return float(Path("/proc/loadavg").read_text().split()[0])


# ---------------------------------------------------------------- Silero VAD (ONNX, run directly)
class SileroVAD:
    """Silero VAD v5/v6 ONNX: input [1, 64 context + 512 samples], state [2, 1, 128], sr int64 -> prob, state."""

    def __init__(self, path: Path):
        import onnxruntime as ort
        so = ort.SessionOptions()
        so.intra_op_num_threads = 1
        so.inter_op_num_threads = 1
        self.sess = ort.InferenceSession(str(path), sess_options=so, providers=["CPUExecutionProvider"])

    def probs(self, audio: np.ndarray) -> np.ndarray:
        state = np.zeros((2, 1, 128), dtype=np.float32)
        ctx = np.zeros((1, 64), dtype=np.float32)
        sr = np.array(SR, dtype=np.int64)
        n = len(audio) // 512
        out = np.empty(n, dtype=np.float32)
        for i in range(n):
            x = np.concatenate([ctx, audio[i * 512:(i + 1) * 512][None, :]], axis=1)
            p, state = self.sess.run(None, {"input": x, "state": state, "sr": sr})
            out[i] = p.reshape(-1)[0]
            ctx = x[:, -64:]
        return out

    def segments(self, audio: np.ndarray, threshold=0.5, min_speech_ms=250, min_silence_ms=100, pad_ms=30):
        """Simplified silero get_speech_timestamps: hysteresis (threshold, threshold - 0.15), pad 30 ms."""
        probs = self.probs(audio)
        neg = max(threshold - 0.15, 0.01)
        segs, start, last = [], None, 0
        for i, p in enumerate(probs):
            pos = i * 512
            if p >= threshold:
                if start is None:
                    start = pos
                last = pos + 512
            elif start is not None and p < neg and pos - last >= min_silence_ms * SR / 1000:
                segs.append([start, last])
                start = None
        if start is not None:
            segs.append([start, last])
        segs = [s for s in segs if s[1] - s[0] >= min_speech_ms * SR / 1000]
        pad = int(pad_ms * SR / 1000)
        return [[max(0, s - pad), min(len(audio), e + pad)] for s, e in segs]


# ---------------------------------------------------------------- error rate
def norm_text(s: str, lang: str) -> str:
    s = unicodedata.normalize("NFKC", s).lower()
    if lang == "de":
        s = s.replace("ß", "ss")  # Swiss spelling on both sides
    s = re.sub(r"[^\w\s]|_", " ", s)  # apostrophes too: FLEURS writes "qu on", Whisper "qu'on"
    return re.sub(r"\s+", " ", s).strip()


def edit_distance(a: list, b: list) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, y in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y))
        prev = cur
    return prev[-1]


def error_rate(ref: str, hyp: str, lang: str) -> tuple[int, int, str]:
    r, h = norm_text(ref, lang), norm_text(hyp, lang)
    if lang in ("zh", "ja"):
        r, h = r.replace(" ", ""), h.replace(" ", "")
        return edit_distance(list(r), list(h)), len(r), "CER"
    return edit_distance(r.split(), h.split()), len(r.split()), "WER"


# ---------------------------------------------------------------- Whisper (faster-whisper / CTranslate2)
class Whisper:
    def __init__(self, path: Path, threads: int, compute_type: str):
        from faster_whisper import WhisperModel
        from faster_whisper.audio import pad_or_trim
        from faster_whisper.tokenizer import Tokenizer
        self.pad_or_trim, self.Tokenizer = pad_or_trim, Tokenizer
        t0 = time.perf_counter()
        self.m = WhisperModel(str(path), device="cpu", compute_type=compute_type, cpu_threads=threads, num_workers=1)
        self.load_s = time.perf_counter() - t0
        self.fe = self.m.feature_extractor

    def features(self, audio: np.ndarray, pad: str) -> np.ndarray:
        if pad == "audio":  # OpenAI reference: pad the waveform with silence to 30 s, then log-Mel
            a = np.zeros(SR * 30, dtype=np.float32)
            a[:min(len(audio), SR * 30)] = audio[:SR * 30]
            return self.pad_or_trim(self.fe(a))
        return self.pad_or_trim(self.fe(audio[:SR * 30]))  # faster-whisper default: zero-pad the features

    def encode(self, feats: np.ndarray):
        return self.m.encode(feats)

    def detect(self, enc) -> list[tuple[str, float]]:
        return [(tok[2:-2], p) for tok, p in self.m.model.detect_language(enc)[0]]

    def generate(self, enc, lang: str, beam: int) -> str:
        tok = self.Tokenizer(self.m.hf_tokenizer, True, task="transcribe", language=lang)
        prompt = tok.sot_sequence + [tok.no_timestamps]
        res = self.m.model.generate(enc, [prompt], beam_size=beam, patience=1, length_penalty=1, max_length=224,
                                    suppress_blank=True, suppress_tokens=[-1] + list(tok.non_speech_tokens))
        return tok.decode([t for t in res[0].sequences_ids[0] if t < tok.eot]).strip()


def closed_top(probs: list[tuple[str, float]], cands: list[str]) -> tuple[str, float]:
    d = {k: p for k, p in probs if k in cands}
    tot = sum(d.values()) or 1.0
    k = max(d, key=d.get)
    return k, d[k] / tot


def group_key(r: dict) -> str:
    if r["set"] == "fleurs":
        return f"FLEURS {r['variety']}"
    if r["set"] == "spc_r":
        return "SPC_R Swiss German (Bern parliament)"
    if r["set"] == "asgdts":
        return "ASGDTS Swiss German (10 cantons, read sentences)"
    return "CSS Swiss German (4 dialects)" if r["lang"] == "de" else "CSS French"


# ---------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description="Hemy voice laptop benchmark")
    ap.add_argument("--manifest", default=str(DATA / "manifest.jsonl"))
    ap.add_argument("--sets", default="fleurs,spc_r,css")
    ap.add_argument("--per-lang", type=int, default=10, help="max FLEURS clips per language")
    ap.add_argument("--spc-n", type=int, default=20, help="max SPC_R clips")
    ap.add_argument("--lengths", default="1,2,3,5,full")
    ap.add_argument("--pad-audio-lengths", default="1,2", help="lengths also run with OpenAI-style padding ('' = none)")
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--compute-type", default="int8")
    ap.add_argument("--model", default=str(MODELS / "faster-whisper-large-v3-turbo"))
    ap.add_argument("--vad", default=str(MODELS / "silero-vad-v6.3" / "silero_vad.onnx"))
    ap.add_argument("--stt-n", type=int, default=2, help="clips per group with 3 s / 5 s transcripts (beam 1 and 5)")
    ap.add_argument("--wer-langs", default="en,de,fr,it", help="whole-clip error rate for clips of these languages")
    ap.add_argument("--max-minutes", type=float, default=0, help="stop after this many minutes (0 = no limit)")
    ap.add_argument("--resume", action="store_true", help="skip clips already in --out-jsonl")
    ap.add_argument("--summarise-only", action="store_true")
    ap.add_argument("--out-jsonl", default=str(DATA / "bench_clips.jsonl"))
    ap.add_argument("--out-json", default=str(DATA / "bench_summary.json"))
    ap.add_argument("--out-md", default="")
    a = ap.parse_args()
    lengths = a.lengths.split(",")
    pad_audio = [x for x in a.pad_audio_lengths.split(",") if x]
    out_jsonl = Path(a.out_jsonl)

    if a.summarise_only:
        recs = [json.loads(x) for x in out_jsonl.read_text().splitlines() if x.strip()]
        env = json.loads(Path(a.out_json).read_text())["env"] if Path(a.out_json).exists() else {}
        finish(env, recs, lengths, a)
        return

    import ctranslate2
    import faster_whisper
    import onnxruntime
    import soundfile as sf

    rows = [json.loads(x) for x in Path(a.manifest).read_text().splitlines() if x.strip()]
    sets = a.sets.split(",")
    by_group: dict[str, list] = defaultdict(list)
    for r in rows:
        if r["set"] not in sets:
            continue
        g = group_key(r)
        lim = a.per_lang if r["set"] == "fleurs" else (a.spc_n if r["set"] == "spc_r" else 10 ** 9)
        if len(by_group[g]) < lim:
            by_group[g].append(r)
    order = []  # round-robin over groups, so a partial run stays balanced
    for i in range(max(len(v) for v in by_group.values())):
        order += [v[i] for v in by_group.values() if i < len(v)]
    done = {}
    if a.resume and out_jsonl.exists():
        for x in out_jsonl.read_text().splitlines():
            if x.strip():
                rec = json.loads(x)
                done[rec["id"]] = rec
    elif out_jsonl.exists():
        out_jsonl.unlink()
    env = {
        "date": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "cpu_model": next((l.split(":", 1)[1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines()
                           if l.startswith("model name")), "?"),
        "python": platform.python_version(), "faster_whisper": faster_whisper.__version__,
        "ctranslate2": ctranslate2.__version__, "onnxruntime": onnxruntime.__version__, "numpy": np.__version__,
        "threads": a.threads, "compute_type": a.compute_type, "omp_wait_policy": os.environ.get("OMP_WAIT_POLICY"),
        "model": a.model, "vad": a.vad, "loadavg_start": loadavg(), "clips_planned": len(order),
        "per_lang": a.per_lang, "spc_n": a.spc_n, "lengths": lengths, "pad_audio_lengths": pad_audio,
    }
    print(f"# {len(order)} clips planned ({len(done)} already done), lengths {lengths}, audio-pad {pad_audio}, "
          f"threads {a.threads}, load {env['loadavg_start']}", flush=True)
    vad = SileroVAD(Path(a.vad))
    w = Whisper(Path(a.model), a.threads, a.compute_type)
    env["model_load_s"] = round(w.load_s, 2)
    env["rss_after_load_mib"] = round(proc_status("VmRSS"), 1)
    warm = np.random.default_rng(0).normal(0, 0.01, SR * 2).astype(np.float32)
    enc = w.encode(w.features(warm, "feature"))
    w.detect(enc)
    w.generate(enc, "en", 1)
    env["rss_after_warmup_mib"] = round(proc_status("VmRSS"), 1)

    t_start = time.perf_counter()
    stt_count: Counter = Counter(group_key(r) for r in done.values() if r.get("stt"))
    wer_langs = set(a.wer_langs.split(",")) if a.wer_langs else set()
    with out_jsonl.open("a") as fo:
        for ci, r in enumerate(order):
            if r["id"] in done:
                continue
            if a.max_minutes and time.perf_counter() - t_start > a.max_minutes * 60:
                print(f"# time budget reached after {ci} clips", flush=True)
                break
            g = group_key(r)
            audio, sr = sf.read(str(DATA / r["path"]), dtype="float32", always_2d=True)
            audio = audio.mean(axis=1)
            if sr != SR:
                raise SystemExit(f"{r['path']}: sample rate {sr}, expected {SR}")
            t0 = time.perf_counter()
            segs = vad.segments(audio)
            vad_ms = (time.perf_counter() - t0) * 1000
            speech = np.concatenate([audio[s:e] for s, e in segs]) if segs else audio[:0]
            rec = {"id": r["id"], "set": r["set"], "group": g, "variety": r["variety"], "lang": r["lang"],
                   "clip_s": round(len(audio) / SR, 2), "speech_s": round(len(speech) / SR, 2),
                   "vad_ms": round(vad_ms, 1), "load": loadavg(), "lid": {}, "stt": {}}
            do_stt = stt_count[g] < a.stt_n
            for L in lengths:
                n = len(speech) if L == "full" else int(float(L) * SR)
                if L != "full" and len(speech) < n:
                    continue  # not enough speech: the cell only counts clips that have it
                crop = speech[:min(n, SR * 30)]
                if len(crop) < SR // 4:
                    continue
                for pad in ["feature"] + (["audio"] if L in pad_audio else []):
                    t1 = time.perf_counter()
                    feats = w.features(crop, pad)
                    t2 = time.perf_counter()
                    enc = w.encode(feats)
                    t3 = time.perf_counter()
                    probs = w.detect(enc)
                    t4 = time.perf_counter()
                    top, p = probs[0]
                    ctop, cp = closed_top(probs, CANDIDATES)
                    rec["lid"][f"{L}|{pad}"] = {
                        "top": top, "p": round(p, 4), "top2": probs[1][0], "p2": round(probs[1][1], 4),
                        "p_true": round(next((pp for k, pp in probs if k == r["lang"]), 0.0), 4),
                        "closed": ctop, "closed_p": round(cp, 4),
                        "top10": [[k, round(pp, 5)] for k, pp in probs[:10]],
                        "feat_ms": round((t2 - t1) * 1000, 1),
                        "enc_ms": round((t3 - t2) * 1000, 1), "det_ms": round((t4 - t3) * 1000, 1)}
                    if pad != "feature":
                        continue
                    if do_stt and L in ("3", "5"):
                        for beam in (1, 5):
                            t5 = time.perf_counter()
                            txt = w.generate(enc, top, beam)
                            rec["stt"][f"{L}s|b{beam}"] = {"gen_ms": round((time.perf_counter() - t5) * 1000, 1),
                                                           "lang": top, "text": txt,
                                                           "onepass_ms": round((time.perf_counter() - t1) * 1000, 1)}
                    if L == "full" and r["lang"] in wer_langs and r.get("text") and len(speech) <= SR * 30 \
                            and rec["clip_s"] <= 30:
                        ref = r.get("text_norm") or r["text"]
                        t5 = time.perf_counter()
                        hyp = w.generate(enc, top, 5)
                        e, nref, kind = error_rate(ref, hyp, r["lang"])
                        rec["wer"] = {"kind": kind, "errors": e, "ref_len": nref, "hyp": hyp, "lang": top,
                                      "gen_ms": round((time.perf_counter() - t5) * 1000, 1)}
            if do_stt and rec["stt"]:
                stt_count[g] += 1
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fo.flush()
            done[r["id"]] = rec
            if len(done) % 10 == 0:
                print(f"  {len(done)}/{len(order)} clips, {time.perf_counter() - t_start:.0f} s, "
                      f"rss {proc_status('VmRSS'):.0f} MiB, load {loadavg()}", flush=True)
    env["bench_wall_s"] = round(time.perf_counter() - t_start, 1)
    env["rss_end_mib"] = round(proc_status("VmRSS"), 1)
    env["rss_peak_mib"] = round(proc_status("VmHWM"), 1)
    env["loadavg_end"] = loadavg()
    finish(env, list(done.values()), lengths, a)


# ---------------------------------------------------------------- summary
def pct(k: int, n: int) -> str:
    return f"{k}/{n} ({100.0 * k / n:.0f}%)" if n else "n/a"


def qtile(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, max(0, int(round(p * (len(xs) - 1)))))] if xs else float("nan")


def stats(xs: list[float]) -> dict:
    return {"n": len(xs), "median": round(statistics.median(xs), 1), "p90": round(qtile(xs, 0.9), 1),
            "min": round(min(xs), 1), "max": round(max(xs), 1)} if xs else {"n": 0}


def summarise(recs: list[dict], lengths: list[str]) -> dict:
    groups: dict[str, list] = defaultdict(list)
    for r in recs:
        groups[r["group"]].append(r)
        if r["set"] == "fleurs":
            groups["FLEURS all 13 languages"].append(r)
        elif r["set"] in ("spc_r", "css") and r["lang"] == "de":
            groups["Swiss German all (SPC_R + CSS)"].append(r)
    out: dict = {"lid": {}, "gate": {}, "confusions": {}, "latency": {}, "wer": {}, "load": {}}
    pads = sorted({k.split("|")[1] for r in recs for k in r["lid"]})
    for g, rs in groups.items():
        for L in lengths:
            for pad in pads:
                k = f"{L}|{pad}"
                cells = [(r["lang"], r["lid"][k]) for r in rs if k in r["lid"]]
                if not cells:
                    continue
                out["lid"].setdefault(g, {})[k] = {
                    "n": len(cells), "open_ok": sum(c["top"] == t for t, c in cells),
                    "closed_ok": sum(c["closed"] == t for t, c in cells),
                    "median_p_true": (round(statistics.median(pt), 3)
                                      if (pt := [c["p_true"] for _, c in cells if c["p_true"] is not None]) else None)}
                gate = {}
                for th in (0.5, 0.7, 0.9):
                    acc = [(t, c) for t, c in cells if c["p"] >= th]
                    accc = [(t, c) for t, c in cells if c["closed_p"] >= th]
                    gate[str(th)] = {"accepted": len(acc), "right": sum(c["top"] == t for t, c in acc)}
                    gate[f"closed_{th}"] = {"accepted": len(accc), "right": sum(c["closed"] == t for t, c in accc)}
                out["gate"].setdefault(g, {})[k] = gate
                conf = Counter(f"{t}->{c['top']}" for t, c in cells if c["top"] != t)
                if conf:
                    out["confusions"].setdefault(g, {})[k] = dict(conf.most_common())
    lat: dict[str, list] = defaultdict(list)
    for r in recs:
        lat["VAD per clip (whole clip)"].append(r["vad_ms"])
        lat["VAD per second of audio"].append(r["vad_ms"] / max(r["clip_s"], 0.1))
        for k, c in r["lid"].items():
            lat[f"language ID ({k.split('|')[1]} pad): features+encoder+language step"].append(
                c["feat_ms"] + c["enc_ms"] + c["det_ms"])
            lat["encoder pass alone"].append(c["enc_ms"])
            lat["language step alone (1 decoder step)"].append(c["det_ms"])
        for k, c in r["stt"].items():
            lat[f"transcript decode {k} (after the encoder)"].append(c["gen_ms"])
            lat[f"one pass LID + transcript {k}"].append(c["onepass_ms"])
        if "wer" in r:
            lat["whole-clip decode beam 5 (after the encoder)"].append(r["wer"]["gen_ms"])
    out["latency"] = {k: stats(v) for k, v in lat.items()}
    out["load"] = stats([r["load"] for r in recs])
    wer: dict[str, list] = defaultdict(lambda: [0, 0, 0, ""])
    for r in recs:
        if "wer" in r:
            v = wer[r["group"]]
            v[0] += r["wer"]["errors"]
            v[1] += r["wer"]["ref_len"]
            v[2] += 1
            v[3] = r["wer"]["kind"]
    out["wer"] = {g: {"kind": v[3], "rate": round(v[0] / max(v[1], 1), 3), "clips": v[2], "ref_units": v[1]}
                  for g, v in wer.items()}
    return out


def finish(env: dict, recs: list[dict], lengths: list[str], a) -> None:
    s = summarise(recs, lengths)
    env = dict(env, clips_done=len(recs))
    Path(a.out_json).write_text(json.dumps({"env": env, "summary": s}, ensure_ascii=False, indent=1))
    md = render_md(env, s, lengths)
    print(md)
    if a.out_md:
        Path(a.out_md).write_text(md)


def render_md(env: dict, s: dict, lengths: list[str]) -> str:
    L = [f"Run {env.get('date')}: {env.get('clips_done')} clips, {env.get('cpu_model')}, {env.get('threads')} threads, "
         f"{env.get('compute_type')}, OMP_WAIT_POLICY={env.get('omp_wait_policy')}, faster-whisper "
         f"{env.get('faster_whisper')}, CTranslate2 {env.get('ctranslate2')}, onnxruntime {env.get('onnxruntime')}. "
         f"Model load {env.get('model_load_s')} s; RSS after load {env.get('rss_after_load_mib')} MiB, "
         f"peak {env.get('rss_peak_mib')} MiB. Load average per clip: {s['load']}. Wall {env.get('bench_wall_s')} s."]
    order = sorted(s["lid"], key=lambda g: (not g.startswith("FLEURS all"), not g.startswith("Swiss German all"),
                                            not g.startswith(("SPC_R", "CSS")), g))
    pads = sorted({k.split("|")[1] for g in s["lid"] for k in s["lid"][g]}, key=lambda x: x != "feature")
    for pad in pads:
        for mode, key in (("open set (all 99 Whisper languages)", "open_ok"),
                          ("closed set (13 candidate languages)", "closed_ok")):
            cols = [x for x in lengths if any(f"{x}|{pad}" in s["lid"][g] for g in order)]
            L.append(f"\n**Language ID top-1, {mode}, padding = {pad}** (right/n; n = clips with that much speech)\n")
            L.append("| group | " + " | ".join(f"{x} s" if x != "full" else "whole clip" for x in cols) + " |")
            L.append("|---|" + "---|" * len(cols))
            for g in order:
                cells = [pct(c[key], c["n"]) if (c := s["lid"][g].get(f"{x}|{pad}")) else "n/a" for x in cols]
                L.append(f"| {g} | " + " | ".join(cells) + " |")
    L.append("\n**Confidence gate (open set, padding = feature)**: accepted/n and right among accepted\n")
    L.append("| group | speech | p >= 0.5 | p >= 0.7 | p >= 0.9 |")
    L.append("|---|---|---|---|---|")
    for g in [x for x in order if x.startswith(("FLEURS all", "Swiss German all", "SPC_R", "CSS"))]:
        for x in lengths:
            c = s["gate"][g].get(f"{x}|feature")
            if c:
                n = s["lid"][g][f"{x}|feature"]["n"]
                cells = [f"{c[t]['accepted']}/{n}, {pct(c[t]['right'], c[t]['accepted'])} right" for t in ("0.5", "0.7", "0.9")]
                L.append(f"| {g} | {x} | " + " | ".join(cells) + " |")
    L.append("\n**Latency, ms (wall clock on a shared laptop; see load average)**\n")
    L.append("| step | n | median | p90 | min | max |")
    L.append("|---|---|---|---|---|---|")
    for k, v in s["latency"].items():
        if v.get("n"):
            L.append(f"| {k} | {v['n']} | {v['median']} | {v['p90']} | {v['min']} | {v['max']} |")
    if s["wer"]:
        L.append("\n**Whole-clip error rate (one pass, detected language, beam 5; lower case, no punctuation, ß = ss)**\n")
        L.append("| group | metric | rate | clips | reference units |")
        L.append("|---|---|---|---|---|")
        for g, v in sorted(s["wer"].items()):
            L.append(f"| {g} | {v['kind']} | {100 * v['rate']:.1f}% | {v['clips']} | {v['ref_units']} |")
    L.append("\n**Confusions (true -> detected, open set)**\n")
    for g in order:
        for k, v in s["confusions"].get(g, {}).items():
            L.append(f"- {g}, {k}: " + ", ".join(f"{x} x{n}" for x, n in v.items()))
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
