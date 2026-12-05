#!/usr/bin/env python3
"""Build the Markdown tables of docs/voice/bench.md from the benchmark result files.

Reads src/data/eval/voice/bench_clips.jsonl (CPU, faster-whisper int8) and bench_wcpp_clips.jsonl (iGPU, whisper.cpp
Vulkan) and prints the tables used in bench.md, so the document can be regenerated after a re-run:
  .venv/bin/python -I src/tools/voice/bench_tables.py > /tmp/tables.md
"""
from __future__ import annotations

import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data" / "eval" / "voice"
LENGTHS = ["1", "2", "3", "5", "full"]
LANG_NAMES = {"en_us": "English (US)", "de_de": "German (Germany)", "fr_fr": "French (France)",
              "it_it": "Italian", "es_419": "Spanish (Latin America)", "pt_br": "Portuguese (Brazil)",
              "nl_nl": "Dutch", "ru_ru": "Russian", "uk_ua": "Ukrainian", "ar_eg": "Arabic (Egypt)",
              "cmn_hans_cn": "Mandarin Chinese", "ja_jp": "Japanese", "tr_tr": "Turkish"}
CSS_DIALECT = {"01": "Basel", "02": "Basel", "05": "Bern", "06": "Bern", "07": "Valais", "08": "Valais",
               "09": "Central CH", "10": "Central CH"}


def load(name: str) -> list[dict]:
    p = DATA / name
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def cell(recs: list[dict], L: str, pad: str, closed: bool = False) -> tuple[int, int]:
    k = f"{L}|{pad}"
    cs = [(r["lang"], r["lid"][k]) for r in recs if k in r["lid"]]
    return sum((c["closed"] if closed else c["top"]) == t for t, c in cs), len(cs)


def fmt(k: int, n: int) -> str:
    return f"{k}/{n} ({100 * k / n:.0f}%)" if n else "n/a"


def per_language(recs: list[dict], pad: str, title: str) -> list[str]:
    out = [f"\n{title}\n", "| language | " + " | ".join("whole clip" if x == "full" else f"{x} s" for x in LENGTHS) + " |",
           "|---|" + "---|" * len(LENGTHS)]
    by = defaultdict(list)
    for r in recs:
        if r["set"] == "fleurs":
            by[r["variety"]].append(r)
    for v in LANG_NAMES:
        if by.get(v):
            out.append(f"| {LANG_NAMES[v]} `{v}` | " + " | ".join(fmt(*cell(by[v], L, pad)) for L in LENGTHS) + " |")
    allf = [r for r in recs if r["set"] == "fleurs"]
    out.append("| **all 13 FLEURS languages** | " + " | ".join(f"**{fmt(*cell(allf, L, pad))}**" for L in LENGTHS) + " |")
    sg = [r for r in recs if r["set"] in ("spc_r", "css") and r["lang"] == "de"]  # ASGDTS has its own section
    spc = [r for r in recs if r["set"] == "spc_r"]
    css = [r for r in recs if r["set"] == "css" and r["lang"] == "de"]
    cfr = [r for r in recs if r["set"] == "css" and r["lang"] == "fr"]
    out.append("| Swiss German, Bern parliament (SPC_R) | " + " | ".join(fmt(*cell(spc, L, pad)) for L in LENGTHS) + " |")
    out.append("| Swiss German, CSS voice messages (Basel, Bern, Valais, central) | "
               + " | ".join(fmt(*cell(css, L, pad)) for L in LENGTHS) + " |")
    out.append("| **Swiss German, all** | " + " | ".join(f"**{fmt(*cell(sg, L, pad))}**" for L in LENGTHS) + " |")
    out.append("| French, CSS voice messages | " + " | ".join(fmt(*cell(cfr, L, pad)) for L in LENGTHS) + " |")
    return out


def pooled(cpu: list[dict], gpu: list[dict]) -> list[str]:
    out = ["\n| speech after VAD | FLEURS 13 languages, CPU open set | CPU closed set (13 candidates) | iGPU whisper.cpp | "
           "Swiss German, CPU open set | CPU closed set | iGPU whisper.cpp |", "|---|---|---|---|---|---|---|"]
    for L in LENGTHS:
        f_c = [r for r in cpu if r["set"] == "fleurs"]
        f_g = [r for r in gpu if r["set"] == "fleurs"]
        s_c = [r for r in cpu if r["set"] in ("spc_r", "css") and r["lang"] == "de"]
        s_g = [r for r in gpu if r["set"] in ("spc_r", "css") and r["lang"] == "de"]
        out.append(f"| {'whole clip' if L == 'full' else L + ' s'} | {fmt(*cell(f_c, L, 'feature'))} | "
                   f"{fmt(*cell(f_c, L, 'feature', True))} | {fmt(*cell(f_g, L, 'wcpp'))} | "
                   f"{fmt(*cell(s_c, L, 'feature'))} | {fmt(*cell(s_c, L, 'feature', True))} | {fmt(*cell(s_g, L, 'wcpp'))} |")
    return out


def gate(recs: list[dict], pad: str, title: str) -> list[str]:
    out = [f"\n{title}\n", "| group | speech | wrong, no gate | p >= 0.5: answered / wrong | p >= 0.7: answered / wrong | "
           "p >= 0.9: answered / wrong |", "|---|---|---|---|---|---|"]
    groups = {"FLEURS 13 languages": [r for r in recs if r["set"] == "fleurs"],
              "Swiss German (SPC_R + CSS)": [r for r in recs if r["set"] in ("spc_r", "css") and r["lang"] == "de"]}
    for g, rs in groups.items():
        for L in LENGTHS:
            k = f"{L}|{pad}"
            cs = [(r["lang"], r["lid"][k]) for r in rs if k in r["lid"]]
            if not cs:
                continue
            wrong = sum(c["top"] != t for t, c in cs)
            cells = []
            for th in (0.5, 0.7, 0.9):
                acc = [(t, c) for t, c in cs if c["p"] >= th]
                cells.append(f"{len(acc)}/{len(cs)} answered, {sum(c['top'] != t for t, c in acc)} wrong")
            out.append(f"| {g} | {'whole clip' if L == 'full' else L + ' s'} | {wrong}/{len(cs)} | " + " | ".join(cells) + " |")
    return out


def confusions(recs: list[dict], pad: str) -> list[str]:
    out = []
    for L in ("1", "2", "3"):
        k = f"{L}|{pad}"
        c = Counter(f"{r['lang']}->{r['lid'][k]['top']}" for r in recs if k in r["lid"] and r["lid"][k]["top"] != r["lang"])
        if c:
            out.append(f"- {L} s: " + ", ".join(f"{x} x{n}" for x, n in c.most_common()))
    return out


def swiss_detail(cpu: list[dict], gpu: list[dict]) -> list[str]:
    """Every Swiss German CSS clip and every Swiss German miss at 1 s: label and probability per run."""
    out = ["\n| clip | dialect | iGPU 1 s | iGPU 2 s | iGPU 3 s | CPU 1 s | CPU 2 s | CPU 3 s |", "|---|---|---|---|---|---|---|---|"]
    c_by = {r["id"]: r for r in cpu}

    def c(rec, L, pad):
        x = rec["lid"].get(f"{L}|{pad}") if rec else None
        return f"{x['top']} {x['p']:.2f}" if x else "not run"
    for g in gpu:
        if g["lang"] != "de" or g["set"] not in ("spc_r", "css"):
            continue
        c_rec = c_by.get(g["id"])
        miss = (g["lid"].get("1|wcpp", {}).get("top") not in (None, "de")
                or (c_rec is not None and c_rec["lid"].get("1|feature", {}).get("top") not in (None, "de")))
        if g["set"] != "css" and not miss:
            continue
        name = g["id"].split("/", 1)[1]
        dialect = CSS_DIALECT.get(name[:2], "?") if g["set"] == "css" else "Bern parliament (SPC_R)"
        out.append(f"| {name} | {dialect} | " + " | ".join(c(g, L, "wcpp") for L in ("1", "2", "3")) + " | "
                   + " | ".join(c(c_by.get(g["id"]), L, "feature") for L in ("1", "2", "3")) + " |")
    return out


def wer_table(cpu: list[dict]) -> list[str]:
    """Word (CER for zh/ja) error rate of the whole-clip transcripts, re-scored from the stored text with bench.py's
    current normalisation (lower case, punctuation and apostrophes removed, ß = ss; numbers are not normalised)."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import bench  # noqa: E402
    man = manifest()
    agg = defaultdict(lambda: [0, 0, 0, ""])
    for r in cpu:
        if "wer" not in r or r["id"] not in man:
            continue
        m = man[r["id"]]
        e, n, kind = bench.error_rate(m.get("text_norm") or m["text"], r["wer"]["hyp"], r["lang"])
        a = agg[r["group"]]
        a[0] += e
        a[1] += n
        a[2] += 1
        a[3] = kind
    out = ["\n| clips | metric | error rate | clips | reference words |", "|---|---|---|---|---|"]
    for k in sorted(agg):
        e, n, c, kind = agg[k]
        out.append(f"| {k} | {kind} | {100 * e / max(n, 1):.1f}% | {c} | {n} |")
    return out

def agreement(cpu: list[dict], gpu: list[dict]) -> list[str]:
    g_by = {r["id"]: r for r in gpu}
    same, n = Counter(), Counter()
    for r in cpu:
        g = g_by.get(r["id"])
        if not g:
            continue
        for L in LENGTHS:
            a, b = r["lid"].get(f"{L}|feature"), g["lid"].get(f"{L}|wcpp")
            if a and b:
                n[L] += 1
                same[L] += a["top"] == b["top"]
    return ["\n| speech | same top-1 label, CPU int8 vs iGPU FP16 |", "|---|---|"] + \
        [f"| {'whole clip' if L == 'full' else L + ' s'} | {fmt(same[L], n[L])} |" for L in LENGTHS]


def q(xs: list[float], f: float) -> float:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(f * (len(xs) - 1))))]


def row(name: str, xs: list[float]) -> str:
    if not xs:
        return f"| {name} | 0 | | | | |"
    return (f"| {name} | {len(xs)} | {statistics.median(xs):.0f} | {q(xs, 0.9):.0f} | {min(xs):.0f} | {max(xs):.0f} |")


def cpu_latency(cpu: list[dict]) -> list[str]:
    out = ["\n| step (CPU, int8, 8 threads) | n | median ms | p90 ms | min ms | max ms |", "|---|---|---|---|---|---|"]
    vad = [r["vad_ms"] for r in cpu]
    vad_s = [r["vad_ms"] / r["clip_s"] for r in cpu if r.get("clip_s")]
    cells = [c for r in cpu for c in r["lid"].values()]
    secs = [r["clip_s"] for r in cpu if r.get("clip_s")]
    out.append(row(f"VAD, whole clip ({min(secs):.0f}–{max(secs):.0f} s of audio)" if secs else "VAD, whole clip", vad))
    out.append(row("VAD per second of audio", vad_s).replace(" ms |", " |"))
    out.append(row("log-Mel features of the crop", [c["feat_ms"] for c in cells]))
    out.append(row("encoder pass (30 s window)", [c["enc_ms"] for c in cells]))
    out.append(row("language step (one decoder step)", [c["det_ms"] for c in cells]))
    for key, name in (("3s|b1", "3 s"), ("3s|b5", "3 s"), ("5s|b1", "5 s"), ("5s|b5", "5 s")):
        beam = "greedy" if key.endswith("b1") else "beam 5"
        xs = [r["stt"][key]["gen_ms"] for r in cpu if r.get("stt") and key in r["stt"]]
        out.append(row(f"transcript of the first {name} of speech, {beam}, after the encoder", xs))
        ys = [r["stt"][key]["onepass_ms"] for r in cpu if r.get("stt") and key in r["stt"] and r["stt"][key].get("onepass_ms")]
        out.append(row(f"one pass: features + encoder + language + transcript ({name}, {beam})", ys))
    out.append(row("transcript of the whole clip (≤ 30 s), beam 5, after the encoder",
                   [r["wer"]["gen_ms"] for r in cpu if "wer" in r]))
    out.append("\n| load average (1 min) when the clip ran | clips | encoder median ms | min | max |")
    out.append("|---|---|---|---|---|")
    for lo, hi in ((0, 12), (12, 20), (20, 30), (30, 99)):
        rs = [r for r in cpu if lo <= r["load"] < hi]
        xs = [c["enc_ms"] for r in rs for c in r["lid"].values()]
        if xs:
            out.append(f"| {lo}–{hi if hi < 99 else 'max'} | {len(rs)} | {statistics.median(xs):.0f} | {min(xs):.0f} | {max(xs):.0f} |")
    return out


def gpu_latency() -> list[str]:
    out = ["\n| run (iGPU, whisper.cpp FP16, Vulkan on the 780M) | crops | encoder runs | ms per encoder run | other per-run ms | ms per crop, model load excluded | load average |",
           "|---|---|---|---|---|---|---|"]
    sp = DATA / "bench_wcpp_summary.json"
    if sp.exists():
        e = json.loads(sp.read_text())["env"]
        out.append(f"| language ID sweep (`-dl`), 160 clips × up to 5 lengths | {e['encode_runs']} | {e['encode_runs']} | "
                   f"{e['encode_ms_per_run']:.0f} | language step {e['decode_ms_per_run']:.1f}, log-Mel {e['mel_ms'] / e['encode_runs']:.0f} | "
                   f"{(e['total_ms'] - e['load_ms']) / e['encode_runs']:.0f} | see log |")
    for b in (1, 5):
        f = DATA / f"bench_wcpp_stt_b{b}.json"
        if f.exists():
            d = json.loads(f.read_text())
            pr = d["per_run_ms"]
            other = (f"decode {pr['decode']:.1f} × {d['runs']['decode']}" if b == 1 else
                     f"batch decode {pr['batchd']:.1f} × {d['runs']['batchd']}")
            out.append(f"| language + transcript of 3 s and 5 s crops, {'greedy' if b == 1 else 'beam 5'} | {d['files']} | "
                       f"{d['runs']['encode']} | {pr['encode']:.0f} | {other} | {d['mean_ms_per_crop_excl_load']:.0f} | {d['loadavg']} |")
    return out


# ---------------------------------------------------------------- ASGDTS (10 cantons, read sentences)
FOUR = ("de", "fr", "it", "en")
THIRTEEN = ("en", "de", "fr", "it", "es", "pt", "nl", "ru", "uk", "ar", "zh", "ja", "tr")


def closed_label(c: dict, cands: tuple) -> tuple[str | None, float]:
    """Top label and renormalised probability among `cands`, from the stored top-30 (iGPU pipe) or top-10 (CPU)."""
    d = {k: p for k, p in (c.get("top30") or c.get("top10") or []) if k in cands}
    if not d:
        return None, 0.0
    k = max(d, key=d.get)
    return k, d[k] / sum(d.values())


def decide(c: dict, cands, th) -> tuple[str | None, bool]:
    """Label and whether Hemy acts on it. cands None: open set; a tuple: that closed set; "hybrid": the open set at
    p >= 0.7, else the closed set of four at p >= 0.8 (th is ignored)."""
    if cands == "hybrid":
        if c["p"] >= 0.7:
            return c["top"], True
        lab, p = closed_label(c, FOUR)
        return lab, p >= 0.8
    lab, p = (c["top"], c["p"]) if cands is None else closed_label(c, cands)
    return lab, th is None or p >= th


def manifest() -> dict:
    p = DATA / "manifest.jsonl"
    return {r["id"]: r for r in (json.loads(x) for x in p.read_text().splitlines() if x.strip())} if p.exists() else {}


def asgdts_section(cli: list[dict], pipe: list[dict], cpu: list[dict]) -> list[str]:
    """ASGDTS: per canton, decision rules (open set, closed sets, gates), wrong labels; whisper-cli vs pipe check."""
    man = manifest()
    out = []
    runs = [(n, recs, pad) for n, recs, pad in (("iGPU, whisper.cpp FP16 (resident lid_probs)", pipe, "wcpp"),
                                                ("iGPU, whisper-cli", cli, "wcpp"), ("CPU int8", cpu, "feature")) if recs]
    if not runs:
        return ["(no ASGDTS run yet)"]
    name, recs, pad = runs[0]
    spk = {man.get(r["id"], {}).get("speaker") for r in recs}
    out.append(f"\n{name}, open set (right/n), {len(recs)} clips from {len(spk)} speakers\n")
    out.append("| canton | clips (speakers) | " + " | ".join("whole clip" if x == "full" else f"{x} s" for x in LENGTHS) + " |")
    out.append("|---|---|" + "---|" * len(LENGTHS))
    by = defaultdict(list)
    for r in recs:
        by[man.get(r["id"], {}).get("canton", "?")].append(r)
    for k in sorted(by, key=lambda x: (-len(by[x]), x)):
        rs = by[k]
        ns = len({man.get(r["id"], {}).get("speaker") for r in rs})
        out.append(f"| {k} | {len(rs)} ({ns}) | " + " | ".join(fmt(*cell(rs, L, pad)) for L in LENGTHS) + " |")
    out.append(f"| **all** | **{len(recs)} ({len(spk)})** | "
               + " | ".join(f"**{fmt(*cell(recs, L, pad))}**" for L in LENGTHS) + " |")
    for name, recs, pad in runs:
        has_p = any(("top30" in c or "top10" in c) for r in recs for c in r["lid"].values())
        if not has_p and name != runs[0][0]:
            continue
        rules = [("open set, no gate", None, None), ("open set, p >= 0.7", None, 0.7), ("open set, p >= 0.9", None, 0.9)]
        if has_p:
            rules += [("closed 13, no gate", THIRTEEN, None), ("closed 13, p >= 0.8", THIRTEEN, 0.8),
                      ("closed 4 (de/fr/it/en), no gate", FOUR, None), ("closed 4, p >= 0.8", FOUR, 0.8),
                      ("closed 4, p >= 0.9", FOUR, 0.9),
                      ("open set p >= 0.7, else closed 4 p >= 0.8", "hybrid", None)]
        out.append(f"\n{name}: answered/n (wrong among answered) per rule; the rest keep the current language or ask\n")
        out.append("| rule | " + " | ".join("whole clip" if x == "full" else f"{x} s" for x in LENGTHS) + " |")
        out.append("|---|" + "---|" * len(LENGTHS))
        for title, cands, th in rules:
            cells = []
            for L in LENGTHS:
                k = f"{L}|{pad}"
                cs = [(r["lang"], r["lid"][k]) for r in recs if k in r["lid"]]
                if not cs:
                    cells.append("n/a")
                    continue
                ans = wrong = 0
                for t, c in cs:
                    lab, act = decide(c, cands, th)
                    if act:
                        ans += 1
                        wrong += lab != t
                cells.append(f"{ans}/{len(cs)} ({wrong})")
            out.append(f"| {title} | " + " | ".join(cells) + " |")
    name, recs, pad = runs[0]
    out.append(f"\nWrong open-set labels, {name} (detected language and its p, highest first):\n")
    for L in ("1", "2", "3", "5", "full"):
        k = f"{L}|{pad}"
        wrong = sorted(((r["lid"][k]["top"], r["lid"][k]["p"]) for r in recs
                        if k in r["lid"] and r["lid"][k]["top"] != r["lang"]), key=lambda x: -x[1])
        if wrong:
            out.append(f"- {'whole clip' if L == 'full' else L + ' s'}: " + ", ".join(f"{t} {p:.2f}" for t, p in wrong))
    if cli and pipe:
        c_by = {r["id"]: r for r in cli}
        same = n = 0
        for r in pipe:
            for k, c in r["lid"].items():
                o = c_by.get(r["id"], {}).get("lid", {}).get(k)
                if o:
                    n += 1
                    same += o["top"] == c["top"]
        out.append(f"\nSame top-1 label in the whisper-cli run and the lid_probs run (same model and padding): {same}/{n} crops.")
    return out


# ---------------------------------------------------------------- encoder micro-benchmark, resident iGPU pipe, memory
def encoder_table() -> list[str]:
    files = sorted(DATA.glob("bench_encoder*.jsonl"))
    if not files:
        return ["(no bench_encoder*.jsonl: run src/tools/voice/bench_encoder_runs.sh)"]
    out = ["\n| file | setting (8 threads, int8) | started | encoder pass, median s | all timed passes s | language step s "
           "| unpadded 3 s features, one pass s | load average when it ended (1/5/15 min) | peak RSS MiB |",
           "|---|---|---|---|---|---|---|---|---|"]
    for f in files:
        for x in (json.loads(l) for l in f.read_text().splitlines() if l.strip()):
            r = x.get("result")
            if not r:
                out.append(f"| {f.name} | {x['label']} | {x['started']} | failed | | | | | |")
                continue
            u = r.get("unpadded_short_features", {})
            out.append(f"| {f.name} | {x['label']} | {x['started']} | {r['encoder_median_s']} | "
                       f"{', '.join(map(str, r['encoder_all_s']))} | {r['language_step_median_s']} | {u.get('seconds', '')} | "
                       f"{' / '.join(r['loadavg'])} | {r.get('rss_mib', '')} |")
    return out


def pipe_latency() -> list[str]:
    out = ["\n| run (iGPU, model resident, one request per crop) | crops | language ID per crop: median / p90 / max ms "
           "| round trip incl. pipe: median / p90 / max ms | model load ms | load average start / end |",
           "|---|---|---|---|---|---|"]
    for name in ("bench_lidpipe_asgdts_summary.json", "bench_lidpipe_summary.json"):
        f = DATA / name
        if not f.exists():
            continue
        e = json.loads(f.read_text())["env"]
        a, b = e["per_crop_lid_ms"], e["per_crop_wall_ms"]
        what = "ASGDTS 74 clips" if "asgdts" in name else "FLEURS + SPC_R + CSS, 160 clips"
        out.append(f"| {what}, 1 / 2 / 3 / 5 s and whole clip | {e['crops']} | {a['median']:.0f} / {a['p90']:.0f} / {a['max']:.0f} | "
                   f"{b['median']:.0f} / {b['p90']:.0f} / {b['max']:.0f} | {e['model_load_ms']:.0f} | "
                   f"{e['loadavg_start']} / {e['loadavg_end']} |")
    return out


def memory_table() -> list[str]:
    out = ["\n| process | what | size |", "|---|---|---|"]
    f = DATA / "bench_summary.json"
    if f.exists():
        e = json.loads(f.read_text())["env"]
        out.append(f"| CPU, faster-whisper int8 + Silero VAD (bench.py) | resident after loading the model | {e.get('rss_after_load_mib')} MiB |")
        out.append(f"| | resident after the warm-up pass | {e.get('rss_after_warmup_mib')} MiB |")
        out.append(f"| | peak resident (VmHWM) over the whole run | {e.get('rss_peak_mib')} MiB |")
    log = DATA / "bench_wcpp_whisper-cli.log"
    if log.exists():
        import re
        t = log.read_text()
        model = re.search(r"Vulkan0 total size =\s*([0-9.]+) MB", t)
        kv = sum(float(x) for x in re.findall(r"kv \w+\s+size\s*=\s*([0-9.]+) MB", t))
        cb = sum(float(x) for x in re.findall(r"compute buffer \(\w+\)\s*=\s*([0-9.]+) MB", t))
        if model:
            out.append(f"| iGPU, whisper.cpp (whisper-cli log) | model weights in GPU memory (shared system RAM on the 780M) | {model.group(1)} MB |")
            out.append(f"| | KV caches + compute buffers | {kv + cb:.0f} MB |")
    for b in (1, 5):
        g = DATA / f"bench_wcpp_stt_b{b}.json"
        if g.exists():
            out.append(f"| | whisper-cli process, peak resident, transcript run beam {b} | {json.loads(g.read_text())['child_peak_rss_mib']} MiB |")
    return out


def closed_sets_all() -> list[str]:
    """FLEURS + SPC_R + CSS through lid_probs (iGPU, all probabilities): what the hotel's closed set of four does to
    guests who speak one of the four and to guests who speak another language."""
    recs = load("bench_lidpipe_clips.jsonl")
    if not recs:
        return ["(bench_lidpipe_clips.jsonl missing: run bench_whispercpp.py --mode pipe on fleurs,spc_r,css)"]
    groups = {"hotel languages (FLEURS en, de, fr, it + Swiss German SPC_R/CSS + CSS French)":
              [r for r in recs if r["lang"] in FOUR],
              "other languages (FLEURS es, pt, nl, ru, uk, ar, zh, ja, tr)": [r for r in recs if r["lang"] not in FOUR]}
    out = [f"\nlid_probs on the iGPU, {len(recs)} clips. \"right\" = the guest's language; for the other languages a label "
           "among the four is never right (Hemy would switch a Spanish guest to, say, Italian instead of saying it heard Spanish "
           "and offering the four).\n",
           "| guests | speech | n | open set p >= 0.7: answered (wrong) | closed 4 p >= 0.8: answered (wrong) "
           "| open p >= 0.7, else closed 4 p >= 0.8: answered (wrong) | mass on the four: median (min, max) |",
           "|---|---|---|---|---|---|---|"]
    for g, rs in groups.items():
        for L in LENGTHS:
            k = f"{L}|wcpp"
            cs = [(r["lang"], r["lid"][k]) for r in rs if k in r["lid"]]
            if not cs:
                continue
            o = [(t, c["top"]) for t, c in cs if c["p"] >= 0.7]
            c4 = [(t, closed_label(c, FOUR)) for t, c in cs]
            c4a = [(t, lab) for t, (lab, p) in c4 if p >= 0.8]
            hy = [(t, lab) for t, c in cs for lab, act in [decide(c, "hybrid", None)] if act]
            mass = sorted(sum(p for kk, p in c["top30"] if kk in FOUR) for _, c in cs)
            out.append(f"| {g} | {'whole clip' if L == 'full' else L + ' s'} | {len(cs)} | {len(o)} ({sum(t != lab for t, lab in o)}) | "
                       f"{len(c4a)} ({sum(t != lab for t, lab in c4a)}) | {len(hy)} ({sum(t != lab for t, lab in hy)}) | "
                       f"{statistics.median(mass):.3f} ({mass[0]:.3f}, {mass[-1]:.3f}) |")
    return out


def unpadded_table() -> list[str]:
    """bench_unpadded.py: the language step on features of only the speech (no 30 s window) vs the padded sweep."""
    recs = load("bench_unpadded_clips.jsonl")
    if not recs:
        return ["(bench_unpadded_clips.jsonl missing: run src/tools/voice/bench_unpadded.py)"]
    out = ["\n| speech | unpadded: right | padded, same crops: right | same label | unpadded pass ms: median (min, max) |",
           "|---|---|---|---|---|"]
    for L in ("1", "2", "3"):
        cs = [(r["lang"], r["lid"][f"{L}|none"]) for r in recs if f"{L}|none" in r["lid"]]
        if not cs:
            continue
        ms = sorted(c["ms"] for _, c in cs)
        out.append(f"| {L} s | {fmt(sum(c['top'] == t for t, c in cs), len(cs))} | "
                   f"{fmt(sum(c['padded_top'] == t for t, c in cs), len(cs))} | "
                   f"{fmt(sum(c['top'] == c['padded_top'] for _, c in cs), len(cs))} | "
                   f"{statistics.median(ms):.0f} ({ms[0]:.0f}, {ms[-1]:.0f}) |")
    wrong = Counter(c["top"] for r in recs for c in r["lid"].values() if c["top"] != r["lang"])
    out.append("\nWrong unpadded labels by detected language: " + ", ".join(f"{k} x{v}" for k, v in wrong.most_common()))
    return out


def main() -> None:
    cpu, gpu = load("bench_clips.jsonl"), load("bench_wcpp_clips.jsonl")
    L = ["<!-- generated by src/tools/voice/bench_tables.py -->",
         f"CPU records: {len(cpu)} clips; iGPU records: {len(gpu)} clips."]
    L += ["\n### Pooled"] + pooled(cpu, gpu)
    L += ["\n### Per language, CPU"] + per_language(cpu, "feature", "CPU, faster-whisper int8, open set (right/n)")
    L += ["\n### Per language, iGPU"] + per_language(gpu, "wcpp", "iGPU, whisper.cpp Vulkan FP16, open set (right/n)")
    L += ["\n### Gate, CPU"] + gate(cpu, "feature", "CPU")
    L += ["\n### Gate, iGPU"] + gate(gpu, "wcpp", "iGPU")
    L += ["\n### Confusions, CPU"] + confusions(cpu, "feature")
    L += ["\n### Confusions, iGPU"] + confusions(gpu, "wcpp")
    L += ["\n### Swiss German detail"] + swiss_detail(cpu, gpu)
    L += ["\n### Agreement"] + agreement(cpu, gpu)
    L += ["\n### WER"] + wer_table(cpu)
    L += ["\n### Latency, CPU"] + cpu_latency(cpu)
    L += ["\n### Latency, iGPU"] + gpu_latency()
    L += ["\n### Encoder"] + encoder_table()
    L += ["\n### Unpadded"] + unpadded_table()
    L += ["\n### Pipe latency"] + pipe_latency()
    L += ["\n### Memory"] + memory_table()
    L += ["\n### Closed sets"] + closed_sets_all()
    L += ["\n### ASGDTS"] + asgdts_section(load("bench_wcpp_asgdts_clips.jsonl"), load("bench_lidpipe_asgdts_clips.jsonl"),
                                            load("bench_asgdts_clips.jsonl"))
    lat = defaultdict(list)
    for r in cpu:
        for k, c in r["lid"].items():
            lat["enc"].append(c["enc_ms"])
            lat["det"].append(c["det_ms"])
            lat["feat"].append(c["feat_ms"])
        lat["load"].append(r["load"])
    if lat["enc"]:
        L.append("\n### CPU summary")
        L.append(f"\nCPU encoder ms: median {statistics.median(lat['enc']):.0f}, min {min(lat['enc']):.0f}, "
                 f"max {max(lat['enc']):.0f}; language step median {statistics.median(lat['det']):.0f}; "
                 f"features median {statistics.median(lat['feat']):.0f}; load average median {statistics.median(lat['load']):.1f}")
    print("\n".join(L))


if __name__ == "__main__":
    main()
