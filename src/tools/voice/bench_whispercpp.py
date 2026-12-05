#!/usr/bin/env python3
"""Hemy voice benchmark, GPU variant: Whisper large-v3-turbo language ID with whisper.cpp on the Vulkan iGPU.

Same clips, same Silero VAD crops (1, 2, 3, 5 s of speech and the whole clip) as bench.py, but the model runs in
whisper.cpp (ggml, FP16 weights) on the Radeon 780M through Vulkan, leaving the CPU and the RX 7700S (Apertus) alone.
whisper.cpp pads the waveform with silence to 30 s (OpenAI-style) and reports only the top language and its
probability, so this gives open-set top-1 and the confidence gate, not the closed-set re-ranking.

The crops are written as temporary 16-bit WAV files for whisper-cli (one model load for all files) and deleted at
the end; they are public benchmark clips, never guest audio.

Run from hemy/:
  GGML_VK_VISIBLE_DEVICES=0 .venv/bin/python -I src/tools/voice/bench_whispercpp.py \
      --cli /path/to/whisper-cli --model ~/models/hemy-voice/whisper.cpp/ggml-large-v3-turbo.bin --per-lang 10 --spc-n 20
Writes per-clip JSONL (same record shape as bench.py, LID keys "<length>|wcpp") and the Markdown summary.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))  # our own tools folder (python -I leaves it out)
import bench  # noqa: E402

SR = bench.SR


def main() -> None:
    ap = argparse.ArgumentParser(description="whisper.cpp Vulkan language-ID benchmark")
    ap.add_argument("--cli", required=True,
                    help="path to whisper-cli built with GGML_VULKAN=ON (--mode pipe: path to lid_probs)")
    ap.add_argument("--model", default=str(bench.MODELS / "whisper.cpp" / "ggml-large-v3-turbo.bin"))
    ap.add_argument("--vad", default=str(bench.MODELS / "silero-vad-v6.3" / "silero_vad.onnx"))
    ap.add_argument("--manifest", default=str(bench.DATA / "manifest.jsonl"))
    ap.add_argument("--sets", default="fleurs,spc_r,css")
    ap.add_argument("--per-lang", type=int, default=10)
    ap.add_argument("--spc-n", type=int, default=20)
    ap.add_argument("--lengths", default="1,2,3,5,full")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--out-jsonl", default=str(bench.DATA / "bench_wcpp_clips.jsonl"))
    ap.add_argument("--out-json", default=str(bench.DATA / "bench_wcpp_summary.json"))
    ap.add_argument("--out-md", default="")
    ap.add_argument("--mode", default="lid", choices=["lid", "stt", "pipe"],
                    help="lid: language ID only (whisper-cli -dl); stt: language ID + transcript of 3 s / 5 s crops; "
                         "pipe: language ID with every probability from the resident lid_probs process "
                         "(src/tools/voice/lid_probs.cpp), one encoder pass per crop, timed per request")
    ap.add_argument("--summarise-only", action="store_true",
                    help="lid mode: rebuild the summary from --out-jsonl and the whisper-cli log in --log")
    ap.add_argument("--log", default=str(bench.DATA / "bench_wcpp_whisper-cli.log"),
                    help="where the whisper-cli stderr of the lid run is kept (timings)")
    ap.add_argument("--stt-n", type=int, default=1, help="stt mode: clips per group")
    ap.add_argument("--beam", type=int, default=5, help="stt mode: beam size (1 = greedy)")
    a = ap.parse_args()
    import soundfile as sf
    if a.mode == "stt":
        return run_stt(a, sf)
    if a.mode == "pipe":
        return run_pipe(a, sf)
    if a.summarise_only:
        done = [json.loads(x) for x in Path(a.out_jsonl).read_text().splitlines() if x.strip()]
        return report(env_from_log(Path(a.log).read_text(), {"date": "see log", "files": None}), done,
                      a.lengths.split(","), a)

    lengths = a.lengths.split(",")
    rows = [json.loads(x) for x in Path(a.manifest).read_text().splitlines() if x.strip()]
    by_group: dict[str, list] = defaultdict(list)
    for r in rows:
        if r["set"] not in a.sets.split(","):
            continue
        g = bench.group_key(r)
        lim = a.per_lang if r["set"] == "fleurs" else (a.spc_n if r["set"] == "spc_r" else 10 ** 9)
        if len(by_group[g]) < lim:
            by_group[g].append(r)
    clips = [r for v in by_group.values() for r in v]
    vad = bench.SileroVAD(Path(a.vad))
    tmp = Path(tempfile.mkdtemp(prefix="hemy_wcpp_"))
    files, meta, recs = [], {}, {}
    try:
        for r in clips:
            audio, sr = sf.read(str(bench.DATA / r["path"]), dtype="float32", always_2d=True)
            audio = audio.mean(axis=1)
            segs = vad.segments(audio)
            speech = np.concatenate([audio[s:e] for s, e in segs]) if segs else audio[:0]
            recs[r["id"]] = {"id": r["id"], "set": r["set"], "group": bench.group_key(r), "variety": r["variety"],
                             "lang": r["lang"], "clip_s": round(len(audio) / SR, 2),
                             "speech_s": round(len(speech) / SR, 2), "vad_ms": 0.0, "load": bench.loadavg(),
                             "lid": {}, "stt": {}}
            for L in lengths:
                n = len(speech) if L == "full" else int(float(L) * SR)
                if L != "full" and len(speech) < n:
                    continue
                crop = speech[:min(n, SR * 30)]
                if len(crop) < SR // 4:
                    continue
                f = tmp / f"c{len(files):05d}.wav"
                sf.write(str(f), crop, SR, subtype="PCM_16")
                files.append(f)
                meta[f.name] = (r["id"], L)
        env = {"date": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "engine": "whisper.cpp v1.9.6 Vulkan",
               "device": os.environ.get("GGML_VK_VISIBLE_DEVICES"), "model": a.model, "threads": a.threads,
               "files": len(files), "loadavg_start": bench.loadavg()}
        cmd = [a.cli, "-m", a.model, "-l", "auto", "-dl", "-t", str(a.threads)]
        for f in files:
            cmd += ["-f", str(f)]
        t0 = time.perf_counter()
        p = subprocess.run(cmd, capture_output=True, text=True)
        wall = time.perf_counter() - t0
        log = p.stderr
        Path(a.log).write_text(log)
        if p.returncode != 0:
            print(log[-3000:])
            raise SystemExit(f"whisper-cli failed with {p.returncode}")
        cur = None
        for line in log.splitlines():
            m = re.search(r"processing '([^']+)'", line)
            if m:
                cur = Path(m.group(1)).name
                continue
            m = re.search(r"auto-detected language: (\S+) \(p = ([0-9.]+)\)", line)
            if m and cur in meta:
                cid, L = meta[cur]
                lang, prob = m.group(1), float(m.group(2))
                recs[cid]["lid"][f"{L}|wcpp"] = {"top": lang, "p": prob, "top2": None, "p2": None,
                                                 "p_true": prob if lang == recs[cid]["lang"] else None,
                                                 "closed": lang, "closed_p": prob, "feat_ms": 0.0,
                                                 "enc_ms": 0.0, "det_ms": 0.0}
                cur = None
        env = env_from_log(log, env)
        env["wall_s"] = round(wall, 1)
        env["wall_ms_per_file"] = round(1000 * wall / max(len(files), 1), 1)
        env["loadavg_end"] = bench.loadavg()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    done = [r for r in recs.values() if r["lid"]]
    Path(a.out_jsonl).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in done))
    report(env, done, lengths, a)


def env_from_log(log: str, env: dict) -> dict:
    env = dict(env)
    for name in ("load", "mel", "encode", "decode", "total"):
        m = re.search(rf"{name} time =\s*([0-9.]+) ms(?: /\s*(\d+) runs \(\s*([0-9.]+) ms per run\))?", log)
        if m:
            env[f"{name}_ms"] = float(m.group(1))
            if m.group(2):
                env[f"{name}_runs"] = int(m.group(2))
                env[f"{name}_ms_per_run"] = float(m.group(3))
    env["encode_ms_per_run"] = env.get("encode_ms_per_run")
    env["model_load_ms"] = env.get("load_ms")
    env["vulkan_device_line"] = next((x for x in log.splitlines() if "ggml_vulkan: 0 =" in x), None)
    return env


def report(env: dict, done: list, lengths: list, a) -> None:

    s = bench.summarise(done, lengths)
    for g in s["lid"]:  # closed-set numbers are not available from whisper-cli
        for k in s["lid"][g]:
            s["lid"][g][k].pop("closed_ok", None)
    Path(a.out_json).write_text(json.dumps({"env": env, "summary": s}, ensure_ascii=False, indent=1))
    lines = [f"whisper.cpp run {env.get('date')}: {len(done)} clips, {env.get('encode_runs')} crops, device "
             f"{env.get('vulkan_device_line')}; per crop: mel {round(env.get('mel_ms', 0) / max(env.get('encode_runs') or 1, 1), 1)} ms, "
             f"encoder {env.get('encode_ms_per_run')} ms, language step {env.get('decode_ms_per_run')} ms; "
             f"total {env.get('total_ms')} ms incl. model load {env.get('model_load_ms')} ms; "
             f"load average {env.get('loadavg_start')} -> {env.get('loadavg_end')}.\n",
             "| group | " + " | ".join(f"{x} s" if x != "full" else "whole clip" for x in lengths) + " |",
             "|---|" + "---|" * len(lengths)]
    order = sorted(s["lid"], key=lambda g: (not g.startswith("FLEURS all"), not g.startswith("Swiss German all"),
                                            not g.startswith(("SPC_R", "CSS")), g))
    for g in order:
        cells = [bench.pct(c["open_ok"], c["n"]) if (c := s["lid"][g].get(f"{x}|wcpp")) else "n/a" for x in lengths]
        lines.append(f"| {g} | " + " | ".join(cells) + " |")
    lines.append("\nConfidence gate (whisper.cpp): accepted/n, right among accepted\n")
    lines.append("| group | speech | p >= 0.5 | p >= 0.7 | p >= 0.9 |")
    lines.append("|---|---|---|---|---|")
    for g in [x for x in order if x.startswith(("FLEURS all", "Swiss German all", "SPC_R", "CSS"))]:
        for x in lengths:
            c = s["gate"][g].get(f"{x}|wcpp")
            if c:
                n = s["lid"][g][f"{x}|wcpp"]["n"]
                cells = [f"{c[t]['accepted']}/{n}, {bench.pct(c[t]['right'], c[t]['accepted'])} right"
                         for t in ("0.5", "0.7", "0.9")]
                lines.append(f"| {g} | {x} | " + " | ".join(cells) + " |")
    lines.append("\nConfusions (true -> detected):")
    for g in order:
        for k, v in s["confusions"].get(g, {}).items():
            lines.append(f"- {g}, {k}: " + ", ".join(f"{x} x{n}" for x, n in v.items()))
    md = "\n".join(lines) + "\n"
    print(md)
    if a.out_md:
        Path(a.out_md).write_text(md)


def run_stt(a, sf) -> None:
    """One whisper-cli process, language auto + transcript (-oj JSON per file), for 3 s and 5 s speech crops."""
    import resource
    rows = [json.loads(x) for x in Path(a.manifest).read_text().splitlines() if x.strip()]
    by_group: dict[str, list] = defaultdict(list)
    for r in rows:
        if r["set"] in a.sets.split(",") and len(by_group[bench.group_key(r)]) < a.stt_n:
            by_group[bench.group_key(r)].append(r)
    vad = bench.SileroVAD(Path(a.vad))
    tmp = Path(tempfile.mkdtemp(prefix="hemy_wcpp_stt_"))
    files, meta = [], {}
    try:
        for g, rs in by_group.items():
            for r in rs:
                audio, _ = sf.read(str(bench.DATA / r["path"]), dtype="float32", always_2d=True)
                audio = audio.mean(axis=1)
                segs = vad.segments(audio)
                speech = np.concatenate([audio[s:e] for s, e in segs]) if segs else audio[:0]
                for L in (3, 5):
                    if len(speech) >= L * SR:
                        f = tmp / f"s{len(files):04d}.wav"
                        sf.write(str(f), speech[:L * SR], SR, subtype="PCM_16")
                        files.append(f)
                        meta[f.name] = (r["id"], g, r["lang"], L)
        cmd = [a.cli, "-m", a.model, "-l", "auto", "-t", str(a.threads), "-bs", str(a.beam), "-bo", str(max(a.beam, 1)),
               "-nt", "-oj", "-mc", "0"]
        for f in files:
            cmd += ["-f", str(f)]
        t0 = time.perf_counter()
        p = subprocess.run(cmd, capture_output=True, text=True)
        wall = time.perf_counter() - t0
        child = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
        if p.returncode != 0:
            print(p.stderr[-3000:])
            raise SystemExit(f"whisper-cli failed with {p.returncode}")
        log = p.stderr
        out = []
        for f in files:
            j = Path(str(f) + ".json")
            js = json.loads(j.read_text(errors="replace")) if j.exists() else {}
            cid, g, lang, L = meta[f.name]
            text = " ".join(x.get("text", "").strip() for x in js.get("transcription", []))
            out.append({"id": cid, "group": g, "lang": lang, "seconds": L,
                        "detected": js.get("result", {}).get("language"), "text": text})
        tim = {k: float(v) for k, v in re.findall(r"(\w+) time =\s*([0-9.]+) ms", log)}
        per_run = {k: float(v) for k, v in re.findall(r"(\w+) time =\s*[0-9.]+ ms /\s*\d+ runs \(\s*([0-9.]+) ms per run", log)}
        runs = {k: int(v) for k, v in re.findall(r"(\w+) time =\s*[0-9.]+ ms /\s*(\d+) runs", log)}
        res = {"date": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "beam": a.beam, "files": len(files),
               "wall_s": round(wall, 2), "timings_ms": tim, "per_run_ms": per_run, "runs": runs,
               "mean_ms_per_crop_excl_load": round((tim.get("total", wall * 1000) - tim.get("load", 0)) / max(len(files), 1), 1),
               "child_peak_rss_mib": round(child, 1), "loadavg": bench.loadavg(), "crops": out,
               "vulkan_device_line": next((x for x in log.splitlines() if "ggml_vulkan: 0 =" in x), None)}
        Path(a.out_json).write_text(json.dumps(res, ensure_ascii=False, indent=1))
        print(json.dumps({k: v for k, v in res.items() if k != "crops"}, indent=1))
        for o in out:
            print(f"{o['group']:<40} {o['seconds']} s  {o['lang']}->{o['detected']}  {o['text'][:90]}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)



def run_pipe(a, sf) -> None:
    """Language ID through lid_probs: model loaded once, each crop sent over a pipe (audio stays in RAM)."""
    import struct
    lengths = a.lengths.split(",")
    rows = [json.loads(x) for x in Path(a.manifest).read_text().splitlines() if x.strip()]
    by_group: dict[str, list] = defaultdict(list)
    for r in rows:
        if r["set"] not in a.sets.split(","):
            continue
        g = bench.group_key(r)
        lim = a.per_lang if r["set"] == "fleurs" else (a.spc_n if r["set"] == "spc_r" else 10 ** 9)
        if len(by_group[g]) < lim:
            by_group[g].append(r)
    clips = [r for v in by_group.values() for r in v]
    vad = bench.SileroVAD(Path(a.vad))
    proc = subprocess.Popen([a.cli, a.model, str(a.threads)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=open(a.log, "w"))
    ready = json.loads(proc.stdout.readline())
    env = {"date": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "engine": "whisper.cpp v1.9.6 Vulkan, lid_probs (resident)",
           "device": os.environ.get("GGML_VK_VISIBLE_DEVICES"), "model": a.model, "threads": a.threads,
           "model_load_ms": ready.get("load_ms"), "loadavg_start": bench.loadavg(), "clips": len(clips)}
    done, t_start, n_req = [], time.perf_counter(), 0
    try:
        for r in clips:
            audio, sr = sf.read(str(bench.DATA / r["path"]), dtype="float32", always_2d=True)
            audio = audio.mean(axis=1)
            if sr != SR:
                raise SystemExit(f"{r['path']}: sample rate {sr}, expected {SR}")
            t0 = time.perf_counter()
            segs = vad.segments(audio)
            vad_ms = (time.perf_counter() - t0) * 1000
            speech = np.concatenate([audio[s:e] for s, e in segs]) if segs else audio[:0]
            rec = {"id": r["id"], "set": r["set"], "group": bench.group_key(r), "variety": r["variety"],
                   "lang": r["lang"], "clip_s": round(len(audio) / SR, 2), "speech_s": round(len(speech) / SR, 2),
                   "vad_ms": round(vad_ms, 1), "load": bench.loadavg(), "lid": {}, "stt": {}}
            for L in lengths:
                n = len(speech) if L == "full" else int(float(L) * SR)
                if L != "full" and len(speech) < n:
                    continue
                crop = np.ascontiguousarray(speech[:min(n, SR * 30)], dtype=np.float32)
                if len(crop) < SR // 4:
                    continue
                t1 = time.perf_counter()
                proc.stdin.write(struct.pack("<I", len(crop)) + crop.tobytes())
                proc.stdin.flush()
                res = json.loads(proc.stdout.readline())
                wall = (time.perf_counter() - t1) * 1000
                n_req += 1
                if "error" in res:
                    raise SystemExit(f"lid_probs error on {r['id']} {L}: {res}")
                probs = [(k, float(p)) for k, p in res["probs"]]  # the 30 most likely languages
                d = dict(probs)
                ctop, cp = (bench.closed_top(probs, bench.CANDIDATES)
                            if any(k in bench.CANDIDATES for k, _ in probs) else (None, 0.0))
                rec["lid"][f"{L}|wcpp"] = {
                    "top": res["top"], "p": round(res["p"], 4), "top2": probs[1][0], "p2": round(probs[1][1], 4),
                    "p_true": round(d.get(r["lang"], 0.0), 4), "closed": ctop, "closed_p": round(cp, 4),
                    "top10": [[k, round(p, 5)] for k, p in probs[:10]],
                    "top30": [[k, round(p, 6)] for k, p in probs], "feat_ms": res["mel_ms"],
                    "enc_ms": res["lid_ms"], "det_ms": 0.0, "wall_ms": round(wall, 1)}
            done.append(rec)
            if len(done) % 10 == 0:
                print(f"  {len(done)}/{len(clips)} clips, {n_req} crops, {time.perf_counter() - t_start:.0f} s, "
                      f"load {bench.loadavg()}", flush=True)
    finally:
        proc.stdin.close()
        proc.wait(timeout=60)
    walls = [c["wall_ms"] for x in done for c in x["lid"].values()]
    lids = [c["enc_ms"] for x in done for c in x["lid"].values()]
    env.update({"crops": n_req, "bench_wall_s": round(time.perf_counter() - t_start, 1), "loadavg_end": bench.loadavg(),
                "per_crop_wall_ms": bench.stats(walls), "per_crop_lid_ms": bench.stats(lids),
                "vulkan_device_line": next((x for x in Path(a.log).read_text().splitlines()
                                            if "ggml_vulkan: 0 =" in x), None)})
    Path(a.out_jsonl).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in done))
    report(env, done, lengths, a)
    print(json.dumps({k: v for k, v in env.items() if k.startswith(("per_crop", "model_load", "crops", "bench"))}))


if __name__ == "__main__":
    main()
