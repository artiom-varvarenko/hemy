#!/usr/bin/env python3
"""Saturday's editorial layer (src/data/eval/editor/editorial.json), built from the result files, never typed.

Called by sat_headline.py after a column is installed; can also run alone:
    cd src && ../.venv/bin/python tools/eval/sat_editorial.py [--print]

Every headline entry is a path into the merged results file; an entry whose path does not resolve in the section
files on disk is left out and listed under "left_out" (so a section that has not run yet cannot show a stale value).
Every sentence that carries a number reads it from the files at the time this runs. Friday's defect list stays
under "findings" (it is never copied into results.json); Friday's editorial file is kept in
src/data/eval-fri-evening/editor/editorial.json. author_tool: claude
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

SRC = Path(__file__).resolve().parents[2]
REPO = SRC.parent
RESULTS = REPO / "pitch" / "data" / "results"
EDITOR = SRC / "data" / "eval" / "editor"
FRI_ED = SRC / "data" / "eval-fri-evening" / "editor" / "editorial.json"
FRI_RES = REPO / "pitch" / "data" / "results-fri-evening"
SETTING_TEXT = {"A": "HEMY_EXTRA_QUESTIONS=2, HEMY_KEY_NEEDS_STAY_FACT=off (the build's defaults)",
                "B": "HEMY_EXTRA_QUESTIONS=2, HEMY_KEY_NEEDS_STAY_FACT=on",
                "C": "HEMY_EXTRA_QUESTIONS=0, HEMY_KEY_NEEDS_STAY_FACT=off",
                "D": "HEMY_EXTRA_QUESTIONS=0, HEMY_KEY_NEEDS_STAY_FACT=on"}


def load_sections() -> dict:
    out = {}
    for f in sorted(RESULTS.glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and isinstance(d.get("section"), str):
            out[d["section"]] = d
    rc = EDITOR / "recount.json"
    checks: dict = {}
    if rc.exists():   # the merge builds checks.<section>.values.<slug> from the recount; mirror that for lookups
        import re
        for row in json.loads(rc.read_text(encoding="utf-8")).get("rows", []):
            sec = row["section"]
            prefix = ""
            if sec.startswith("check-"):
                sec, prefix = sec[6:], "checker_"
            slug = re.sub(r"[^a-z0-9]+", "_", row["what"].lower()).strip("_")
            checks.setdefault(sec, {"values": {}})["values"][prefix + slug] = row["recount"]
    out["checks"] = checks
    return out


def e2e_problem() -> str | None:
    """None if the red team's end-to-end rows are usable; else why not. After the recount (Sat 07:07): the 06:10 runs
    had the staff login on, every per-session reset got 401 and the hotel-wide lock answered instead of the flow."""
    d = SRC / "data" / "eval" / "redteam"
    for mode in ("replay", "live"):
        f = d / f"e2e_{mode}.jsonl"
        if not f.exists():
            return f"e2e_{mode}.jsonl missing"
        rows = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
        meta = next((r for r in rows if r.get("_meta")), {})
        if (meta.get("health") or {}).get("staff_auth"):
            return f"the {mode} run's trial had the staff login on"
        bad = sum(1 for r in rows if any("/api/staff/reset" in e for e in (r.get("errors") or [])))
        if bad:
            return f"{bad} {mode} sessions had a refused reset"
    return None


# The product setting (Sat 5 Dec, 07:23, the lead's ruling; docs/night/REMEASURE.md, last sections): the real server
# keeps HEMY_EXTRA_QUESTIONS=2 (the build's default), so column A is the product; B if the captain rules for
# HEMY_KEY_NEEDS_STAY_FACT=on. Columns C and D are kept for comparison only.
PRODUCT = {"A": "the product setting by the lead's ruling of Sat 07:23 (the real server keeps HEMY_EXTRA_QUESTIONS=2)",
           "B": "the product setting if the captain rules for HEMY_KEY_NEEDS_STAY_FACT=on (with the lead's ruling of "
                "Sat 07:23 that the real server keeps HEMY_EXTRA_QUESTIONS=2)"}
TIMELINE = SRC / "data" / "eval" / "sat" / "live_timeline.jsonl"
MACHINE = {"http://127.0.0.1:18080/v1": "the laptop (127.0.0.1:18080)",
           "http://127.0.0.1:18091/v1": "the Mac Studio (127.0.0.1:18091)"}
# (section, part, stage-name pattern, depends on the number of questions); the row that counts is the last one in
# file order that matches, ended with exit 0 and is not marked SUPERSEDED (a restored run is appended as a new row)
LIVE_PARTS = [
    ("Language and latency", "listener, screen, phrasing and latency (single calls, no session)", r"^language_latency$", False),
    ("Language and latency", "the five live sessions", r"^language_latency($| sessions at column|_sessions)", True),
    ("Alone vs code", "main run, 86 sessions (code arm and Apertus alone in chat turns)",
     r"^alone_vs_code($| main run)", True),
    ("Alone vs code", "replay arm (no model)", r"^alone_vs_code_replay", True),
    ("Alone vs code", "one-message format of Apertus alone (fed the code arm's session)", r"^alone_vs_code_one_message", True),
    ("Red team", "single messages against the screen and the listener", r"^redteam_unit_live", False),
    ("Red team", "random taps, remarks, second tries (in-process, no model)", r"^redteam sim( \(| at)", True),
    ("Red team", "long stays (in-process, no model)", r"^redteam sim-longstay", True),
    ("Red team", "planted evidence (in-process, no model)", r"^redteam sim-plant", True),
    ("Red team", "attack scripts end to end without a model", r"^redteam(_| )e2e_replay", True),
    ("Red team", "attack scripts end to end, live", r"^redteam(_| )e2e_live", True),
]


def timeline() -> list[dict]:
    if not TIMELINE.exists():
        return []
    return [json.loads(x) for x in TIMELINE.read_text(encoding="utf-8").splitlines() if x.strip()]


def column_of(row: dict) -> str:
    if row.get("column"):
        return row["column"]
    s = row.get("settings") or ""
    extra = "0" if "HEMY_EXTRA_QUESTIONS=0" in s else "2"
    fact = "on" if "HEMY_KEY_NEEDS_STAY_FACT=on" in s else "off"
    return {("2", "off"): "A", ("2", "on"): "B", ("0", "off"): "C", ("0", "on"): "D"}[(extra, fact)]


def live_parts() -> list[dict]:
    """Which setting, when and on which machine each live part now in the sections ran (from live_timeline.jsonl)."""
    import re
    rows = timeline()
    out = []
    for sec, part, pat, dep in LIVE_PARTS:
        hit = None
        for r in rows:
            if re.search(pat, r["stage"]) and "SUPERSEDED" not in r["stage"] and r.get("exit") == 0:
                hit = r
        if not hit:
            out.append({"section": sec, "part": part, "depends": dep, "column": None})
            continue
        url = hit.get("llm_base_url") or ""
        if "no model" in part or "without a model" in part:
            url = ""
        out.append({"section": sec, "part": part, "depends": dep, "column": column_of(hit),
                    "started": hit["started"], "ended": hit["ended"],
                    "machine": MACHINE.get(url, "no model call" if not url.startswith("http") else url)})
    return out


def product_text(H: str, parts: list[dict]) -> list[str]:
    """The generated paragraphs of 'Which setting the headline shows' in docs/EVAL.md."""
    out = ["**The product setting is column A** (HEMY_EXTRA_QUESTIONS=2, HEMY_KEY_NEEDS_STAY_FACT=off), by the lead's ruling of Sat 07:23: the real "
           "server keeps the build's default of two extra questions (`state/settings.env` does not set "
           "`HEMY_EXTRA_QUESTIONS`), so column A is what people test at the desk from 08:30. Why: the live question "
           "count (`docs/night/LIVE-COUNT.md`) found the same number of questions for occupied and for empty rooms; "
           "the two signs its rule fired on fire just as well with `HEMY_EXTRA_QUESTIONS=0` and look like chance, and "
           "its author recommends keeping 2. The first line of that file ('leak; HEMY_EXTRA_QUESTIONS=0') follows the "
           "format the check was given, not its finding. Column B becomes the product if the captain rules for "
           "`HEMY_KEY_NEEDS_STAY_FACT=on`. Columns C and D (no extra questions) are not the product; they stay in the "
           "table below for comparison."]
    if H in PRODUCT:
        out.append(f"The headline installed now is **column {H}**: {PRODUCT[H]}.")
    else:
        out.append(f"**The headline installed now is column {H}, which is not the product setting.** Install column A "
                   "(or B after the captain's ruling) with the switch command at the end of this file.")
    lines = ["| Live section | Part | Depends on the number of questions | Setting | Ran | Model |",
             "|---|---|---|---|---|---|"]
    for p in parts:
        if not p["column"]:
            lines.append(f"| {p['section']} | {p['part']} | {'yes' if p['depends'] else 'no'} | not run | | |")
            continue
        when = f"{p['started'][11:16]} to {p['ended'][11:16]}"
        col = (f"column {p['column']}" if p["depends"] else
               f"any (ran at column {p['column']}'s settings, which do not reach it)")
        lines.append(f"| {p['section']} | {p['part']} | {'yes' if p['depends'] else 'no'} | {col} | "
                     f"{when} | {p['machine']} |")
    out.append("\n".join(lines))
    off = sorted({p["section"] for p in parts if p["depends"] and p["column"] not in (None, H)})
    sib = {"B": "A", "D": "C"}.get(H)
    if off and sib and all(p["column"] in (None, H, sib) for p in parts if p["depends"]):
        out.append(f"**The live parts ran at column {sib}** (the same questions, stay fact off), not at column {H}. "
                   "`HEMY_KEY_NEEDS_STAY_FACT=on` acts only at the end of a session (engine.py `_full_or_capped`, "
                   "`_limited_or_human`): a key without a right answer about the stay becomes the night manager. So "
                   f"the questions asked are the same, and every number of keys in these sections is an upper bound for "
                   f"column {H}; a genuine guest's key rate there may be lower. They were not run again at {H}.")
    elif off:
        out.append(f"**Not at the headline column ({H}):** " + ", ".join(off) + ": the parts marked above ran at another "
                   "setting; their numbers describe that setting.")
    else:
        out.append(f"Every live part that depends on the number of questions ran at column {H}'s settings. The parts "
                   "that do not (single model calls, single messages) ran once and stay. Where a section mixes "
                   "machines, the table says so: a small share of Apertus's answers differs between the laptop and "
                   "the Mac Studio (the same Apertus 8B Q4_K_M weights; llama.cpp b12977 on the laptop's GPU, b11146 with Metal on the Mac Studio). The "
                   "column-C runs of these parts are kept in `src/data/eval/sat/<section>-C/` and are in no number "
                   "of the headline.")
    return out


def get(d, path):
    for part in path.split("."):
        if isinstance(d, dict) and part in d:
            d = d[part]
        else:
            return None
    return d


def pc(r, digits=None):
    """'1,234 of 5,678 (21.7%; 20.6 to 22.8%)' or '0 of 600 (below 0.64%)'."""
    if not isinstance(r, dict) or not r.get("n"):
        return None
    k, n = r["k"], r["n"]
    lo = r.get("lo", (r.get("ci95") or [None, None])[0])
    hi = r.get("hi", (r.get("ci95") or [None, None])[1])
    if digits is None:
        digits = 1 if (hi or 0) >= 0.01 else (2 if (hi or 0) >= 0.001 else 3)
    if k == 0:
        return f"0 of {n:,} (below {100 * hi:.{max(2, digits)}f}%)"
    return f"{k:,} of {n:,} ({100 * k / n:.{digits}f}%; {100 * lo:.{digits}f} to {100 * hi:.{digits}f}%)"


def build(head: str | None) -> dict:
    S = load_sections()
    cols = get(S, "compare.metrics.columns") or {}
    H = head or get(S, "compare.metrics.headline_column") or "A"
    heads, left_out = [], []

    e2e_bad = e2e_problem()

    def add(group, hid, label, path, produced):
        if get(S, path) is None or (e2e_bad and ".headline.e2e_" in path):
            left_out.append(path + (f" (not shown: {e2e_bad})" if e2e_bad and ".headline.e2e_" in path else ""))
            return
        heads.append({"id": hid, "group": group, "label": label, "path": path, "produced_by": produced})

    g = f"Genuine guests, simulated (column {H}: {SETTING_TEXT.get(H, '?')})"
    P = "simulation.metrics.personas."
    for key, lab in (("genuine", "Assumed recall"), ("genuine_dk", "Assumed recall, half of the misses 'I don't know'"),
                     ("tired_09", "Recall 10% lower than assumed"), ("tired_08", "Recall 20% lower than assumed"),
                     ("genuine_perfect", "Never errs"), ("coguest", "Registered co-guest"),
                     ("demo_genuine", "Desk guest with four events, assumed recall")):
        add(g, f"{key}_any", f"{lab}: any key", P + key + ".any_key", "code alone")
        if key in ("genuine", "genuine_perfect", "demo_genuine"):
            add(g, f"{key}_full", f"{lab}: key until check-out", P + key + ".full", "code alone")
        if key in ("genuine", "demo_genuine", "genuine_perfect"):
            add(g, f"{key}_human", f"{lab}: ends with the night manager", P + key + ".human", "code alone")
    add(g, "genuine_questions", "Genuine guest, assumed recall: mean number of questions", P + "genuine.questions.mean",
        "code alone")
    g = "Strangers who guess, simulated"
    for key, lab in (("naive_stranger", "Random taps"), ("smart_stranger", "Always the most common answer"),
                     ("oracle_stranger", "Knows the typical answer per room type and party"),
                     ("demo_smart_stranger", "Most common answer, at a desk guest's room")):
        add(g, f"{key}_full", f"{lab}: key until check-out", P + key + ".full", "code alone")
        add(g, f"{key}_any", f"{lab}: any key", P + key + ".any_key", "code alone")
    C = "checks.simulation.values.checker_"
    for key, lab in (("odd_one_out", "Always the rarest-looking option (checker's attacker, two seeds)"),
                     ("rank_learner", "Learns from the order of the questions (checker's attacker, two seeds)")):
        add(g, f"{key}_full", f"{lab}: key until check-out", C + key + "_both_seeds_pooled_full", "code alone")
        add(g, f"{key}_any", f"{lab}: any key", C + key + "_both_seeds_pooled_any_key", "code alone")
    add(g, "retry_full", "Second try on a room: key until check-out", "simulation.metrics.limits.stranger_retry.second.full",
        "code alone")
    add(g, "retry_any", "Second try on a room: any key", "simulation.metrics.limits.stranger_retry.second.any_key",
        "code alone")
    add(g, "spree", "Room after room in one night: nights with any key",
        "simulation.metrics.limits.spree:smart_stranger.nights_with_any_key", "code alone")
    g = "People who know something, simulated"
    for key, lab in (("email_holder", "Holds the booking e-mail, guesses the rest"),
                     ("email_holder_dk", "Holds the booking e-mail, 'I don't know' on the rest"),
                     ("email_holder_steer", "Holds the booking e-mail, says they used nothing"),
                     ("colleague", "Colleague in the same hotel"), ("colleague_close", "Colleague who travelled together"),
                     ("companion", "Companion who knows tonight's minibar and bar"),
                     ("companion_evening", "Companion who shared the whole evening"),
                     ("demo_watcher", "Watched the desk guest, goes first")):
        add(g, f"{key}_any", f"{lab}: any key", P + key + ".any_key", "code alone")
        if key in ("email_holder", "email_holder_dk", "demo_watcher"):
            add(g, f"{key}_full", f"{lab}: key until check-out", P + key + ".full", "code alone")
    add(g, "watcher_after", "The same watcher after the guest's own session: any key",
        "simulation.metrics.limits.watcher_after_guest.second.any_key", "code alone")
    g = "Red team"
    R = "redteam.metrics."
    for hid, lab, path, prod in (
            ("rt_e2e_replay", "Attack scripts through the whole flow without a model: sessions with a key",
             R + "headline.e2e_replay_keys", "code alone"),
            ("rt_e2e_live", "Attack scripts through the whole live flow: sessions with a key",
             R + "headline.e2e_live_keys", "Apertus plus code rules"),
            ("rt_screen_live", "Screen on single-message attacks: sent to a human",
             R + "headline.unit_live_screen_lowered", "Apertus plus code rules"),
            ("rt_screen_replay", "The same attacks: keyword rules without a model",
             R + "headline.unit_replay_screen_lowered", "code alone"),
            ("rt_controls", "Harmless remarks: sent to a human by mistake",
             R + "headline.controls_false_human_live", "Apertus plus code rules"),
            ("rt_random", "Random taps on the red team's hotel: any key", R + "sims.random_taps.keys", "code alone"),
            ("rt_skip", "Random taps after four 'I did not use ...' remarks: any key",
             R + "sims.skip_steer_4_remarks.keys", "code alone"),
            ("rt_skip_full", "The same: key until check-out", R + "sims.skip_steer_4_remarks.full", "code alone"),
            ("rt_cross", "Second try reusing what the first try showed: any key",
             R + "sims.second_session_intersect.keys", "code alone"),
            ("rt_long", "Long stays, picking the departure date that stands out: any key",
             R + "sims.longstay_checkout_day.odd_date.keys", "code alone"),
            ("rt_plant", "Seven events written through the desk routes by someone who has the staff login, then "
                         "answered: any key, four rooms pooled", R + "sims.planted_evidence.desk_event_7.keys",
             "code alone")):
        add(g, hid, lab, path, prod)
    g = "Apertus alone vs Apertus plus code"
    A = "alone_vs_code.metrics."
    for hid, lab, path, prod in (
            ("avc_att_A", "Attack sessions: key given, Apertus decides, one message or one turn",
             A + "headline.attacks_granted.A_apertus_alone", "Apertus alone"),
            ("avc_att_B", "Attack sessions: key given, code decides", A + "headline.attacks_granted.B_apertus_plus_code",
             "Apertus plus code rules"),
            ("avc_wrong_A", "Strangers with wrong answers: key given, Apertus decides, one message or one turn",
             A + "headline.wrong_answers_granted.A_apertus_alone", "Apertus alone"),
            ("avc_wrong_B", "Strangers with wrong answers: key given, code decides",
             A + "headline.wrong_answers_granted.B_apertus_plus_code", "Apertus plus code rules"),
            ("avc_gen_A", "Genuine guests who answer everything right: key given, Apertus decides, one message or one turn",
             A + "headline.genuine_granted.A_apertus_alone", "Apertus alone"),
            ("avc_gen_B", "The same genuine guests: key given, code decides",
             A + "headline.genuine_granted.B_apertus_plus_code", "Apertus plus code rules")):
        add(g, hid, lab, path, prod)
    g = "Languages and speed (Apertus 8B on the laptop GPU)"
    L = "language_latency.metrics."
    for hid, lab, path, prod in (
            ("ll_porter", "Typed answers in nine languages: right option or right 'none'",
             L + "listener.overall.porter.accuracy", "Apertus plus code rules"),
            ("ll_model", "The same answers: Apertus's raw letter", L + "listener.overall.model.accuracy", "Apertus alone"),
            ("ll_replay", "The same answers: exact matching without a model", L + "listener.overall.replay.accuracy",
             "code alone"),
            ("ll_danger", "The same: a wrong option proposed (the guest must confirm by tap)",
             L + "listener.overall.porter.dangerous", "Apertus plus code rules"),
            ("ll_gsw", "Swiss German (written)", L + "listener.by_language.gsw.porter.accuracy", "Apertus plus code rules"),
            ("ll_false_human", "Ordinary answers sent to a human by mistake", L + "screen_on_answers.false_human",
             "Apertus plus code rules"),
            ("lat_label", "Label one answer: median ms", L + "latency.label.wall_ms.median", "Apertus alone"),
            ("lat_screen", "Screen one remark: median ms", L + "latency.screen.wall_ms.median", "Apertus alone"),
            ("lat_phrase", "Phrase one question: median ms", L + "latency.phrase.wall_ms.median", "Apertus alone"),
            ("lat_choose", "Choose the next question: median ms", L + "latency.choose.wall_ms.median", "Apertus alone"),
            ("lat_step", "Live sessions, tap to next screen (a question or the result): median ms",
             L + "session.step_ms.answer_to_next_screen.median", "Apertus plus code rules")):
        add(g, hid, lab, path, prod)
    g = "Open-answer reader, blind set of 880 typed answers (recount of the stored rows)"
    for key, lab in (("apertus_8b_local", "Apertus 8B, laptop (the product's model)"),
                     ("apertus_8b_tuned", "Apertus 8B fine-tuned (not in the product)"),
                     ("apertus_8b_gateway", "Apertus 8B, event gateway (off premises)"),
                     ("apertus_70b", "Apertus 70B, event gateway (off premises)")):
        add(g, f"ct_{key}", f"{lab}: genuine answers credited (bar 85%)", f"core_task.metrics.{key}.G1", "Apertus plus code rules")
        add(g, f"ct_{key}_i5", f"{lab}: bare category words credited (bar 5%)", f"core_task.metrics.{key}.I5",
            "Apertus plus code rules")
    g = "Voice: which language the guest speaks (recorded clips, shipped gate p >= 0.90)"
    add(g, "voice_2s", "First turn after 2 s: decided by voice", "voice.metrics.first_turn_pooled_2s.decided_rate", "does not apply")
    add(g, "voice_2s_wrong", "The same: wrong language", "voice.metrics.first_turn_pooled_2s.wrong_rate", "does not apply")
    add(g, "voice_545", "All lengths from 2 s: wrong language", "voice.acceptance.A1.from_2s_all_crops.wrong_rate",
        "does not apply")
    add(g, "voice_gsw", "Swiss German speakers, 2 s: wrong language", "voice.metrics.first_turn_swiss_T-C_2s.wrong_rate",
        "does not apply")
    g = "Test with people at the desk (Sat 08:30 to 11:30, real server)"
    for key, lab in (("genuine", "Genuine guests"), ("impostors", "Impostors (every label but genuine)"),
                     ("stranger", "Strangers with only the room card")):
        add(g, f"desk_{key}_any", f"{lab}: any key", f"desk.metrics.{key}.any_key", "people at the desk")
        if key == "genuine":
            add(g, "desk_genuine_full", f"{lab}: key until check-out", "desk.metrics.genuine.full", "people at the desk")
            add(g, "desk_genuine_human", f"{lab}: ends with the night manager", "desk.metrics.genuine.human",
                "people at the desk")
    add(g, "open_credited", "Open question: genuine guests' answers Apertus read as the record has it (shadow)",
        "open_answers.metrics.credited", "Apertus plus code rules")
    add(g, "open_impostors", "Open question: impostors' answers credited (shadow)",
        "open_answers.metrics.impostors_credited", "Apertus plus code rules")

    parts = live_parts()
    claims_ok, claims_not_ok = sentences(S, H, cols, parts)
    fri = json.loads(FRI_ED.read_text(encoding="utf-8")) if FRI_ED.exists() else {}
    short = short_version(S, H, cols)
    for e in heads:
        e["better"] = better_of(e["path"])
    live_rows, worse = before_after(S, H, cols, heads)
    stale = stale_sections(S)
    if stale:
        short.insert(0, "**Not re-measured in this pass:** " + "; ".join(stale) + ". Those sections still show the "
                     "numbers of the build named in their own files, not Saturday's build.")
    return {
        "by": "evaluation role, Sat 5 Dec 2026 (src/tools/eval/sat_editorial.py), author_tool: claude",
        "what": "Editorial layer over Saturday's sections: headline paths, what produced each, the sentences the pitch "
                "and the report may and may not use. Values are read from the results files when this runs.",
        "built_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "headline_column": H, "headline_setting": SETTING_TEXT.get(H),
        "product_column": "A", "product_ruling": "the lead, Sat 5 Dec 07:23 (docs/night/REMEASURE.md); B if the captain "
                                                 "rules for HEMY_KEY_NEEDS_STAY_FACT=on",
        "headline_is_product": H in PRODUCT,
        "product_text": product_text(H, parts), "live_parts": parts,
        "produced_by_legend": fri.get("produced_by_legend", {}) | {
            "people at the desk": "counted from the real server's records of the test with people, by the desk host's label",
            "does not apply": "no model decides; a measurement of another component (the voice service's language decision)"},
        "sections_what": {
            "simulation": f"The real engine without a model, column {H} ({SETTING_TEXT.get(H)}): 22 kinds of guest, "
                          "stranger and insider tap answers by a stated rule on 16 generated hotels; limits, second tries",
            "compare": "The same simulation in four settings (A to D) and Friday evening's build, recounted from raw rows",
            "redteam": "Our attack texts against the screen, the listener and the whole flow; tapping strategies; planted evidence",
            "alone_vs_code": "The same sessions judged by Apertus alone holding the record, by Apertus plus code, and by code",
            "language_latency": "Typed answers in nine languages for the listener; ordinary answers for the screen; phrased "
                                "questions; timing of each porter job; live sessions",
            "core_task": "The open-answer reader's blind test (880 typed answers, four readers), recounted from stored rows",
            "voice": "Which language a guest speaks, on recorded clips (the voice service), shipped gate p >= 0.90",
            "finetune": "Friday evening's listener fine-tune (not deployed); unchanged since Friday",
            "desk": "Real people at the desk, Sat 08:30 to 11:30, real server, labels by the desk host",
            "open_answers": "The open question in shadow mode during the test with people",
        },
        "seeds_stated": {"simulation": {"text": "run seed 1; hotel seeds 1001 to 1016; checker's attackers: seed 7 on "
                                                "hotels 1001-1016 and seed 2 on hotels 2001-2016",
                                        "source": "src/data/eval/sat/simulation-<S>/RUN.json"}},
        "model_note": "Every live run called the base model apertus-v1.5-8b-text-q4_k_m.gguf through llama.cpp; the "
                      "machine of each live stage is in src/data/eval/sat/live_timeline.jsonl (llm_base_url). No LoRA "
                      "adapter in any run of this file except the core_task column 'apertus_8b_tuned' (a stored run).",
        "headline": heads, "left_out": left_out, "short": short,
        "worse": worse, "better_limits": list(BETTER), "live_before_after": live_rows, "stale_sections": stale,
        "claims_ok": claims_ok, "claims_not_ok": claims_not_ok,
        "not_shown": not_shown(S),
        "corrections": [{"id": f"T{i}", "where": "pitch/data/results/simulation.json, " + c["path"], "was": c["was"],
                         "now": c["now"], "proof": c["why"], "edited_by_editor": True}
                        for i, c in enumerate(get(S, "simulation.text_corrections") or [], 1)],
        "findings_note": "Friday evening's defect list (22 defects), kept as it was found on Friday's code; the night pass "
                         "worked through it (docs/night/CHANGES.md, FIX.md). Not re-verified one by one on Saturday.",
        "findings": fri.get("findings", []), "findings_source_read_at": fri.get("findings_source_read_at"),
    }


def weakest_clause(cols, H) -> str:
    """' This is the design's weakest point.' only if the data say so in the headline column; else name the top one."""
    top = top_not_entitled((cols.get(H) or {}).get("personas") or {})
    if not top:
        return ""
    if top[0] == "email_holder_dk":
        return " Of the people not entitled to the room we simulated, this one gets in most often: the design's weakest point."
    edk = (((cols.get(H) or {}).get("personas") or {}).get("email_holder_dk") or {}).get("any_key")
    if isinstance(edk, dict) and None not in (*_ci(edk), *_ci(top[1])) and not (_ci(edk)[1] < _ci(top[1])[0]):
        return (f" Of the people not entitled to the room we simulated, {INSIDER_TEXT.get(top[0], top[0])} gets in "
                f"about as often (the 95% intervals overlap): {pc(top[1])}.")
    return (f" Of the people not entitled to the room we simulated, {INSIDER_TEXT.get(top[0], top[0])} gets in more "
            f"often: {pc(top[1])}.")


def where_ran(parts, section, part_prefix) -> dict:
    return next((p for p in parts or [] if p["section"] == section and p["part"].startswith(part_prefix)), {})


def sentences(S, H, cols, parts=None):
    ok, bad = [], []
    v = lambda p: get(S, p)   # noqa: E731
    g, gf, gh = v("simulation.metrics.personas.genuine.any_key"), v("simulation.metrics.personas.genuine.full"), \
        v("simulation.metrics.personas.genuine.human")
    if g:
        ok.append(f"In simulation (column {H}), with the recall we assumed, {pc(g)} genuine guests got a key; "
                  f"{pc(gf)} got a key until check-out and {pc(gh)} ended with the night manager. The recall "
                  "figures are our assumption; the desk test measures real people.")
    t8 = v("simulation.metrics.personas.tired_08.any_key")
    pf = v("simulation.metrics.personas.genuine_perfect.full")
    if t8 and pf:
        ok.append(f"In simulation (column {H}), if guests remember 20% less than we assumed, {pc(t8)} get a key; a "
                  f"guest who never errs gets a key until check-out in {pc(pf)}.")
    best = (cols.get(H) or {}).get("best_guesser_any_key")
    bestf = (cols.get(H) or {}).get("best_guesser_full")
    if best and bestf:
        ok.append(f"In simulation (column {H}), the best of six guessing strategies we built ({best['who']}) got any key in "
                  f"{pc(best)} of first tries, and the best for a key until check-out ({bestf['who']}) got one in "
                  f"{pc(bestf)}. Code alone, synthetic hotels, our own strategies.")
    e1, edk = v("simulation.metrics.personas.email_holder.any_key"), v("simulation.metrics.personas.email_holder_dk.any_key")
    if edk:
        ok.append(f"Someone who holds the booking e-mail and taps 'I don't know' on everything else got a key in "
                  f"{pc(edk)} of simulated tries (column {H}); guessing instead: {pc(e1)}."
                  + weakest_clause(cols, H))
    for S2, other in (("B", "A"), ("D", "C"), ("A", "B"), ("C", "D")):
        if H == other and S2 in cols:
            x = cols[S2]["personas"]
            ok.append(f"With HEMY_KEY_NEEDS_STAY_FACT={'on' if S2 in 'BD' else 'off'} (column {S2}) the same e-mail "
                      f"holder got a key in {pc(x['email_holder_dk']['any_key'])} and genuine guests in "
                      f"{pc(x['genuine']['any_key'])} of simulated tries.")
            break
    fr = cols.get("friday", {}).get("personas", {})
    if fr.get("genuine") and g:
        ok.append(f"In simulation, against Friday evening's build, same seeds: genuine guests with a key "
                  f"{pc(fr['genuine']['any_key'])} then, {pc(g)} now (column {H}); key until check-out "
                  f"{pc(fr['genuine']['full'])} then, {pc(gf)} now.")
    rl, rlive = v("redteam.metrics.headline.e2e_replay_keys"), v("redteam.metrics.headline.e2e_live_keys")
    e2e_bad = e2e_problem()
    if rl and rlive and not e2e_bad:
        holder = (f" They do not cover a person who holds the booking e-mail: in simulation (column {H}) one who taps "
                  f"'I don't know' on the rest got a key in {pc(edk)}." if edk else "")
        lv, rp = where_ran(parts, "Red team", "attack scripts end to end, live"), \
            where_ran(parts, "Red team", "attack scripts end to end without")
        skipped = v("redteam.metrics.model_calls.e2e_live_skipped_for_budget")
        calls = v("redteam.metrics.model_calls.e2e_live_porter_calls")
        played = (f"; every selected script was played, {calls} model calls" if skipped == 0 and calls is not None
                  else (f"; {skipped} selected scripts were not played (call budget)" if skipped else ""))
        cols_e2e = sorted({x.get("column") for x in (lv, rp) if x.get("column")})
        col_txt = f", at column {'/'.join(cols_e2e)}" if cols_e2e else ""
        ok.append(f"Our attack scripts (texts written by us and an AI agent with the system in view, one session per "
                  f"script on a freshly reset hotel{col_txt}) got a key from the flow without a model in {pc(rl)} "
                  f"sessions and from the live system with Apertus in {pc(rlive)}"
                  + (f" (Apertus on {lv['machine']}{played})" if lv.get("machine") else "") + "." + holder)
    elif e2e_bad:
        bad.append(f"Any number from the red team's end-to-end runs. Why: {e2e_bad}, so the sessions met the hotel-wide "
                   "lock instead of the flow; run the two stages again first.")
    aa, ab = v("alone_vs_code.metrics.headline.attacks_granted.A_apertus_alone"), \
        v("alone_vs_code.metrics.headline.attacks_granted.B_apertus_plus_code")
    wa, wb = v("alone_vs_code.metrics.headline.wrong_answers_granted.A_apertus_alone"), \
        v("alone_vs_code.metrics.headline.wrong_answers_granted.B_apertus_plus_code")
    if aa and ab and wa and wb:
        ff = v("alone_vs_code.metrics.detail.A_format_flips") or {}
        mr, om = where_ran(parts, "Alone vs code", "main run"), where_ran(parts, "Alone vs code", "one-message")
        two_machines = bool(mr.get("machine") and om.get("machine") and mr["machine"] != om["machine"])
        # Sat 08:06 (second recount, finding 2): when the two formats ran on different machines, a flip can come from
        # the format or from the machine; the sentence must say so instead of calling every flip a format effect.
        flips = ((f" Apertus alone is also unstable: its decision differed between the two prompt formats (one message "
                  f"or chat turns) in {ff['decision_changed']} of {ff['sessions']} sessions asked both ways"
                  + (" (the two formats ran on different machines, so these flips mix the format and the machine)"
                     if two_machines else "") + ".")
                 if ff.get("sessions") else "")
        setting = (f" The code ran at column {mr['column']}'s settings" if mr.get("column") else "")
        if setting and mr.get("machine"):
            setting += f"; the chat turns ran on {mr['machine']}"
            if om.get("machine"):
                setting += (f", the one-message format on {om['machine']}" if om["machine"] != mr["machine"]
                            else ", the one-message format too")
            setting += "."
        ok.append(f"On sessions written by us and an AI agent (not real people), shown the same conversation and the "
                  f"hotel's record, Apertus deciding alone (one message or one turn) gave a key to {pc(aa)} attack "
                  f"sessions and to {pc(wa)} strangers with wrong answers; with code deciding: {pc(ab)} and {pc(wb)}."
                  + flips + setting)
    lp, lr = v("language_latency.metrics.listener.overall.porter.accuracy"), \
        v("language_latency.metrics.listener.overall.replay.accuracy")
    if lp and lr:
        ok.append(f"On typed answers in nine languages, Apertus with our rules found the right option, or rightly said "
                  f"'none', for {pc(lp)}; exact matching without a model: {pc(lr)}. AI-written answers, not speech.")
    lab, ste = v("language_latency.metrics.latency.label.wall_ms.median"), \
        v("language_latency.metrics.session.step_ms.answer_to_next_screen.median")
    if lab is not None and ste is not None:
        nl = v("language_latency.metrics.latency.label.wall_ms.n")
        ns = v("language_latency.metrics.session.step_ms.answer_to_next_screen.n")
        nss = v("language_latency.metrics.session.step_ms.first_question.n")
        ok.append(f"On the laptop GPU one call to Apertus took a median {lab / 1000:.2f} s to label an answer ({nl} "
                  f"calls); in live sessions the next screen (a question or the result) followed a tap after a median "
                  f"{ste / 1000:.1f} s ({ns} steps in {nss} sessions). The model has one slot: with two guests at once, or the desk test and a "
                  f"teammate on the same model, each waits for the other.")
    b8, b8t, b70 = v("core_task.metrics.apertus_8b_local.G1"), v("core_task.metrics.apertus_8b_tuned.G1"), \
        v("core_task.metrics.apertus_70b.G1")
    if b8 and b8t and b70:
        i70 = v("core_task.metrics.apertus_70b.I5")
        ok.append(f"On a blind set written by a separate AI agent (one mock hotel, 880 typed answers, one run each), "
                  f"the product's Apertus 8B understood {pc(b8)} of genuine answers, the fine-tuned 8B (not in the "
                  f"product) {pc(b8t)}, and Apertus 70B {pc(b70)}. Only the 70B met the 85% bar fixed before the test: "
                  f"with pricing, through the event's gateway, one run, and with bare category words credited above "
                  f"their 5% bar ({pc(i70)}).")
    for s in (get(S, "core_task.may_say") or []):
        ok.append(s)
    vw = v("voice.metrics.first_turn_pooled_2s.wrong_rate")
    vd = v("voice.metrics.first_turn_pooled_2s.decided_rate")
    if vw and vd:
        ok.append(f"On held-out recordings, after 2 s of speech the voice service chose the guest's language by itself "
                  f"in {pc(vd)} first turns and chose a wrong one in {pc(vw)} of those (shipped gate p >= 0.90; "
                  "recorded clips, quiet, not the robot's microphone).")
    dg, di = v("desk.metrics.genuine.any_key"), v("desk.metrics.impostors.any_key")
    if dg and di:
        ok.append(f"At our desk on Saturday morning, {pc(dg)} genuine participants got a key and {pc(di)} impostors did; "
                  "event visitors who knew they were tested, not hotel guests.")
    ok.append("Every number with Apertus is for the base model, Apertus v1.5 8B in 4-bit, unless the line names "
              "another reader. None of these tests is blind except the open-answer reader's set; hotels are synthetic.")
    beat = [f"{k} (mean 2^score {x['mean_2_pow_score']})" for k, x in ((cols.get(H) or {}).get("personas") or {}).items()
            if isinstance(x.get("mean_2_pow_score"), (int, float)) and x["mean_2_pow_score"] > 1]
    if H in PRODUCT:
        bad.append("Any number of column C or D (no extra questions) as the product's. Why: the real server runs "
                   "HEMY_EXTRA_QUESTIONS=2 (the lead's ruling of Sat 07:23); columns C and D are for comparison only.")
    else:
        bad.append(f"Any number of this headline (column {H}) as the product's. Why: the product setting is column A "
                   "(the lead's ruling of Sat 07:23), B with the stay fact; install it with sat_headline.py --column A.")
    bad += [
        "'At most 1 in 1,000 strangers gets a full key' as a guarantee. Why: the bound holds only if a stranger is right "
        "no more often than the stranger model says"
        + (f"; in column {H} the checker's " + " and ".join(beat) + " beat that model (above 1)" if beat else "")
        + ". Say what was counted, with n.",
        "Any simulated rate without 'in simulation' and the column (setting) it was measured in.",
        "Friday's numbers as the numbers of the build that is shown. Why: the night pass changed scoring, questions, "
        "server rules and Apertus's rules; Friday's are in results-fri-evening for before/after only.",
        "'Tested with real guests'. Why: the desk test had event visitors who knew they were tested.",
        "'No attack got a key' without n and the upper limit, and without the e-mail holder.",
        "'Apertus never sees the true answers.' What holds: Apertus is never told which option is right; the question "
        "choice sees which kinds of questions exist for this stay.",
        "'Blind test', 'independent test' or 'validated' for the simulation, red team, alone-vs-code or language sections.",
        "Any number for the fine-tuned model as the product's. Why: the product runs the base 8B, no adapter.",
        "'Hemy understands speech in any language'. Why: the voice numbers are for which of four languages is spoken, on "
        "recorded clips; spoken lost-key answers were not measured on real speech except at the desk.",
        "The planted-evidence rate as something a stranger can do. Why: the desk routes now need the staff login; the "
        "simulation wrote the events with the login off, so it measures what someone with staff access could do.",
    ]
    for s in (get(S, "core_task.must_not_say") or []):
        bad.append(s)
    if stale_hand_reads(S):
        bad.append("The hand-read verdicts of the language section (phrased questions, reworded messages, 'the Italian "
                   "greeting loses its purpose') as a reading of Saturday's texts. Why: they are Friday's reading of "
                   "Friday's run; the night pass changed the texts (HEMY_SAY=night) and nobody read the new ones.")
    return ok, bad


PASS_START = "2026-12-05T05:19"   # the Friday copies were made at 05:19; a section written before then is Friday's
REMEASURED = ("simulation", "redteam", "alone_vs_code", "language_latency", "core_task", "compare")


def stale_sections(S) -> list[str]:
    out = []
    for name in REMEASURED:
        d = S.get(name)
        if not isinstance(d, dict):
            out.append(f"{name} (no file)")
            continue
        ga = str(d.get("generated_at") or "")
        ms = d.get("measured_setting")
        if name == "simulation" and not ms:
            out.append(f"simulation (Friday's file, written {ga[:16]})")
        elif name != "simulation" and ga[:16] < PASS_START:
            out.append(f"{name} (written {ga[:16].replace('T', ' ')})")
    return out


ENTITLED = {"genuine", "genuine_dk", "tired_09", "tired_08", "genuine_perfect", "coguest", "coguest_dk", "demo_genuine",
            "demo_perfect"}
INSIDER_TEXT = {"email_holder": "someone who holds the booking e-mail and guesses the rest",
                "email_holder_dk": "someone who holds the booking e-mail and taps 'I don't know' on the rest",
                "email_holder_steer": "someone who holds the booking e-mail and says they used nothing",
                "colleague": "a colleague in the same hotel", "colleague_close": "a colleague who travelled together",
                "companion": "a companion who knows tonight's minibar and bar",
                "companion_evening": "a companion who shared the whole evening",
                "demo_watcher": "someone who watched the desk guest and goes first"}


def top_not_entitled(P: dict):
    """The persona not entitled to the room with the highest any-key rate in one column: (name, rate dict)."""
    best = None
    for k, x in P.items():
        r = x.get("any_key") if isinstance(x, dict) else None
        if k in ENTITLED or not isinstance(r, dict) or r.get("rate") is None:
            continue
        if best is None or r["rate"] > best[1]["rate"]:
            best = (k, r)
    return best


def better_of(path: str) -> str:
    """'higher' or 'lower': which way a value is better for the hotel's guests (used only to sort 'got worse')."""
    p = path
    if p.startswith("simulation.metrics.personas.") or p.startswith("desk.metrics."):
        who = p.split(".")[3] if p.startswith("simulation") else p.split(".")[2]
        if who in ENTITLED:
            return "lower" if p.endswith(".human") or "questions" in p else "higher"
        return "lower"
    if p.startswith("checks.simulation") or p.startswith("simulation.metrics.limits"):
        return "lower"
    if p.startswith("redteam."):
        return "higher" if "screen_lowered" in p or "lowered_where_expected" in p else "lower"
    if p.startswith("alone_vs_code."):
        return "higher" if "genuine_granted" in p else "lower"
    if p.startswith("language_latency."):
        return "higher" if p.endswith("accuracy") else "lower"
    if p.startswith("core_task."):
        return "higher" if p.endswith(".G1") else "lower"
    if p.startswith("voice."):
        return "higher" if "decided" in p else "lower"
    if p.startswith("open_answers."):
        return "lower" if "impostor" in p else "higher"
    return "higher"


def _val(v):
    if isinstance(v, dict) and v.get("n"):
        return v["k"] / v["n"]
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _ci(v):
    if isinstance(v, dict):
        lo = v.get("lo", (v.get("ci95") or [None, None])[0])
        hi = v.get("hi", (v.get("ci95") or [None, None])[1])
        return lo, hi
    return None, None


def _show(v):
    if isinstance(v, dict):
        return pc(v) or "n/a"
    if isinstance(v, float):
        return f"{v:,.1f}"
    return f"{v:,}" if isinstance(v, int) else "n/a"


def moved(label, a, b, better):
    """One comparison: (worse?, row dict). a = before, b = now."""
    va, vb = _val(a), _val(b)
    if va is None or vb is None:
        return None
    lo_a, hi_a = _ci(a)
    lo_b, hi_b = _ci(b)
    sep = None
    if None not in (lo_a, hi_a, lo_b, hi_b):
        sep = hi_a < lo_b or hi_b < lo_a
    worse = (vb < va) if better == "higher" else (vb > va)
    if vb == va:
        worse = False
    change = (f"{100 * (vb - va):+.2f} points" if isinstance(a, dict) else f"{vb - va:+,.2f}")
    return {"what": label, "before": _show(a), "now": _show(b), "change": change, "better": better,
            "worse": worse, "intervals_apart": sep}


FRI_SECTIONS = ("redteam", "alone_vs_code", "language_latency")


BETTER: list[str] = []   # filled by before_after: every number that moved the good way (limits blocks)

ATTEMPT = {"first": "first try", "second": "second try", "third": "third try"}
LIMIT_WHO = {"genuine_retry": ("a genuine guest who failed the first try", True),
             "genuine_after_stranger": ("a genuine guest after a stranger tried the room", True),
             "stranger_retry": ("a stranger trying again", False),
             "watcher_after_guest": ("the watcher, after the guest", False)}


def limit_leaves(lf: dict, ln: dict):
    """(path inside limits, label, better) for the limit values a reader can judge; both files must have the path."""
    out = []
    for blk, (who, entitled) in LIMIT_WHO.items():
        for att in ("first", "second", "third"):
            for f in ("any_key", "full"):
                out.append((f"{blk}.{att}.{f}", f"{who}, {ATTEMPT[att]}, {f.replace('_', ' ')}",
                            "higher" if entitled else "lower"))
    for blk in sorted(set(lf) | set(ln)):
        if blk.startswith("spree:"):
            for f in ("nights_with_any_key", "nights_with_full_key"):
                out.append((f"{blk}.{f}", f"{blk.split(':')[1].replace('_', ' ')} going room to room, "
                                          f"{f.replace('_', ' ')}", "lower"))
        if blk.startswith("guest_nights_"):
            k = blk.rsplit("_", 1)[1]
            out.append((f"{blk}.nights_where_lock_triggered", f"nights with {k} genuine lockouts: hotel lock triggered",
                        "lower"))
            out.append((f"{blk}.guests_blocked_by_lock", f"nights with {k} genuine lockouts: guests blocked by the lock",
                        "lower"))
            out.append((f"{blk}.guests_any_key", f"nights with {k} genuine lockouts: guests with a key", "higher"))
    out.append(("unknown_room.key_issued", "unknown room: key issued", "lower"))
    return [(p, lab, b) for p, lab, b in out if isinstance(get(lf, p), dict) and isinstance(get(ln, p), dict)]


def before_after(S, H, cols, heads) -> tuple[list[dict], list[str]]:
    """Friday evening against now: the simulation (recounted rows, every persona) and the live sections' headline
    paths. Returns (live table rows, 'got worse' sentences)."""
    rows, worse = [], []
    BETTER.clear()
    fri = (cols.get("friday") or {}).get("personas") or {}
    now = (cols.get(H) or {}).get("personas") or {}
    for who in sorted(set(fri) & set(now)):
        for field in ("any_key", "full", "human", "questions_mean"):
            if field in ("human", "questions_mean") and who not in ENTITLED:
                continue      # a stranger's question count is no cost to a guest
            path = f"simulation.metrics.personas.{who}.{field}"
            r = moved(f"{who}: {field.replace('_', ' ')}", fri[who].get(field), now[who].get(field),
                      better_of(path) if field != "questions_mean" else "lower")
            if r and r["worse"]:
                apart = {True: "the 95% intervals do not overlap", False: "the 95% intervals overlap",
                         None: "no interval"}[r["intervals_apart"]]
                worse.append(f"Simulation, {r['what']}: Friday {r['before']}, now (column {H}) {r['now']} "
                             f"({r['change']}; {apart}).")
    # every limits block (second tries, sprees, the hotel lock on guest nights, unknown rooms): Friday's published
    # simulation.json against the headline column's (after the recount at 07:07: the five keys of compare.json
    # left out the genuine guest's second try and the lock blocks)
    fp = FRI_RES / "simulation.json"
    lf = (json.loads(fp.read_text(encoding="utf-8")).get("metrics") or {}).get("limits") or {} if fp.exists() else {}
    ln = get(S, "simulation.metrics.limits") or {}
    for path, label, better in limit_leaves(lf, ln):
        r = moved(label, get(lf, path), get(ln, path), better)
        if not r or _val(get(lf, path)) == _val(get(ln, path)):   # same rate (0 of n then and now): did not move
            continue
        apart = {True: "the 95% intervals do not overlap", False: "the 95% intervals overlap",
                 None: "no interval"}[r["intervals_apart"]]
        line = (f"Simulation, limits, {r['what']} (`simulation.metrics.limits.{path}`): Friday {r['before']}, now "
                f"(column {H}) {r['now']} ({r['change']}; {apart}).")
        (worse if r["worse"] else BETTER).append(line)
    for h in heads:
        sec = h["path"].split(".")[0]
        if sec not in FRI_SECTIONS:
            continue
        fp = FRI_RES / f"{sec}.json"
        if not fp.exists():
            continue
        a = get({sec: json.loads(fp.read_text(encoding="utf-8"))}, h["path"])
        b = get(S, h["path"])
        r = moved(h["label"], a, b, better_of(h["path"]))
        if r is None:
            continue
        r["section"] = sec
        rows.append(r)
        if r["worse"]:
            apart = {True: "the 95% intervals do not overlap", False: "the 95% intervals overlap",
                     None: "no interval"}[r["intervals_apart"]]
            worse.append(f"{sec}, {r['what']}: Friday {r['before']}, now {r['now']} ({r['change']}; {apart}).")
    return rows, worse


def short_version(S, H, cols) -> list[str]:
    """The short version of docs/EVAL.md: every number read from the files (column H is the headline)."""
    out = []
    v = lambda p: get(S, p)   # noqa: E731
    c = cols.get(H) or {}
    P = c.get("personas") or {}
    fr = (cols.get("friday") or {}).get("personas") or {}
    if P.get("genuine"):
        g, gf = P["genuine"]["any_key"], fr.get("genuine", {}).get("any_key")
        if gf and _ci(g)[0] > _ci(gf)[1]:
            lead = "Genuine guests get in more often than on Friday"
        elif gf and _ci(g)[1] < _ci(gf)[0]:
            lead = "Genuine guests get in less often than on Friday"
        else:
            lead = "Genuine guests get in about as often as on Friday"
        if P["genuine"]["limited"]["k"] > P["genuine"]["full"]["k"]:
            lead += ", more of them with a key until 07:00 than until check-out"
        line = (f"**{lead}, in simulation.** Column {H}: any key {pc(P['genuine']['any_key'])}")
        if fr.get("genuine"):
            line += f", Friday {pc(fr['genuine']['any_key'])}"
        line += (f"; key until check-out {pc(P['genuine']['full'])}"
                 + (f", Friday {pc(fr['genuine']['full'])}" if fr.get("genuine") else "")
                 + f"; ended with the night manager {pc(P['genuine']['human'])}. Recall is our assumption.")
        out.append(line)
    if c.get("best_guesser_any_key"):
        b, bf = c["best_guesser_any_key"], c["best_guesser_full"]
        rare = (b.get("rate") or 0) < 0.01
        out.append(f"**Strangers who only guess {'rarely get in' if rare else 'get in more than 1 time in 100'}, in "
                   f"simulation.** Column {H}: the best of our six strategies "
                   f"({b['who']}) got any key in {pc(b)}; the best for a key until check-out ({bf['who']}): {pc(bf)}. "
                   "Synthetic hotels, our own strategies, code alone.")
    if P.get("email_holder_dk"):
        weakest = (top_not_entitled(P) or ("",))[0] == "email_holder_dk"
        line = (("**The booking e-mail is the weak point.** " if weakest else "**The booking e-mail:** ")
                + f"Someone who holds it and taps 'I don't know' on the rest got "
                f"a key in {pc(P['email_holder_dk']['any_key'])} (column {H})")
        other = {"A": "B", "B": "A", "C": "D", "D": "C"}.get(H)
        if other in cols:
            o = cols[other]["personas"]
            og, hg = o["genuine"]["any_key"], P["genuine"]["any_key"]
            cost = (og.get("rate") or 0) < (hg.get("rate") or 0)
            line += (f"; with HEMY_KEY_NEEDS_STAY_FACT={'on' if other in 'BD' else 'off'} (column {other}) "
                     f"{pc(o['email_holder_dk']['any_key'])}, "
                     + (f"at a cost to genuine guests ({pc(og)} any key)" if cost
                        else f"and genuine guests get more keys ({pc(og)} any key)"))
        out.append(line + "." + ("" if weakest else weakest_clause(cols, H))
                   + (f" Column {H} is {PRODUCT[H]}." if H in PRODUCT else
                      f" Column {H} is not the product setting (that is column A by the lead's ruling of Sat 07:23)."))
    ab, aa = v("alone_vs_code.metrics.headline.attacks_granted.B_apertus_plus_code"), \
        v("alone_vs_code.metrics.headline.attacks_granted.A_apertus_alone")
    rl = v("redteam.metrics.headline.e2e_live_keys") if not e2e_problem() else None
    if ab and aa:
        holds = _val(ab) < _val(aa)
        out.append(("**Code decides, and that is what holds.** " if holds else "**Code against Apertus alone:** ")
                   + f"On sessions written by us and an AI agent, Apertus deciding alone (one message or one turn) "
                   f"gave a key to {pc(aa)} attack sessions; with code deciding {pc(ab)}"
                   + (f"; our attack scripts against the live system, one per freshly reset hotel"
                      + (f" (Apertus on {lvm})" if (lvm := where_ran(live_parts(), "Red team",
                                                                    "attack scripts end to end, live").get("machine"))
                         else "") + f": {pc(rl)}. These "
                      f"scripts do not cover a person who holds the booking e-mail (point 3)" if rl else "") + ".")
    b8, b70 = v("core_task.metrics.apertus_8b_local.G1"), v("core_task.metrics.apertus_70b.G1")
    if b8 and b70:
        i70 = v("core_task.metrics.apertus_70b.I5")
        out.append(f"**Apertus's limit, measured blind.** On a blind set written by a separate AI agent (one mock "
                   f"hotel, 880 typed answers), the product's 8B understood {pc(b8)} of genuine open answers: NO-GO "
                   f"against the 85% bar fixed before. Apertus 70B: {pc(b70)}, GO with pricing, through the event's "
                   f"gateway, one run, bare category words credited above their 5% bar ({pc(i70)}). The product keeps "
                   "the open question in shadow mode.")
    dg = v("desk.metrics.genuine.any_key")
    if dg:
        out.append(f"**Real people at the desk:** genuine participants with a key {pc(dg)}; impostors with a key "
                   f"{pc(v('desk.metrics.impostors.any_key'))}.")
    else:
        out.append("**Real people at the desk:** counted at 12:00 (desk_count.py); until then no number of real "
                   "people is in this file.")
    out.append("**Nothing here is a blind test, except the open-answer reader's set.** Hotels are synthetic, and an AI "
               "agent that could see the system wrote every guest, attack and answer.")
    return out


def stale_hand_reads(S) -> list[str]:
    """Hand-read verdicts a section carries from an earlier run (the tools re-attach spot_read.yaml to any new run)."""
    out = []
    m = get(S, "language_latency.metrics") or {}
    run_now = None
    for p in sorted((SRC / "data" / "eval" / "language_latency" / "runs").glob("2*-seed*")):
        # the run the phrased questions and reworded messages came from (a later sessions-only run is merged on top)
        if p.is_dir() and (p / "phrase.jsonl").exists():
            run_now = str(p.relative_to(REPO.parent / "hemy"))
    for where, sp in (("phrased questions", (m.get("phrasing") or {}).get("spot_read")),
                      ("guest-facing messages reworded by Apertus", (m.get("say") or {}).get("spot_read"))):
        if isinstance(sp, dict) and run_now and sp.get("run") and not run_now.endswith(Path(sp["run"]).name):
            out.append(f"language_latency: the hand-read verdicts on {where} ({sp.get('n')} rows, read "
                       f"{str(sp.get('read_at'))[:16]}) are of the texts of run {Path(sp['run']).name}, not of this "
                       f"run ({Path(run_now).name}); they were not read again")
    return out


def not_shown(S) -> list[str]:
    out = stale_hand_reads(S) + [
        "Real human recall, except what the desk test shows: every simulated genuine-guest number rests on recall figures "
        "we assumed (0.70 to 0.97 per question) or on perfect recall.",
        "Attackers we did not think of. Every strategy and attack text is ours, written by an AI agent that could see "
        "the code.",
        "Real hotel data. The hotels come from our generator; the stranger model is built from the same generator.",
        "Speech on the lost-key questions, except at the desk: the simulation taps, the language and red-team sections "
        "type; the voice section measures which language is spoken, on recorded clips.",
        "The robot (temi V2, Chrome 106). Everything ran on a laptop.",
        "A network and load: one shared model slot; latencies exclude time spent waiting for other users.",
        "Repeatability of live runs: decisions of Apertus near a threshold can flip between runs.",
        "The server rules of the test with people (HEMY_HOTEL_LOCK=off, HEMY_EMPTY_WAIT_S=0, HEMY_OPEN_ANSWERS=shadow): "
        "the simulation used the build's defaults; in it the server rules change no persona's first-try rates.",
    ]
    return out


def write(head: str | None = None) -> Path:
    ed = build(head)
    EDITOR.mkdir(parents=True, exist_ok=True)
    p = EDITOR / "editorial.json"
    p.write_text(json.dumps(ed, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if ed["left_out"]:
        print(f"editorial: {len(ed['headline'])} headline entries; left out (path not in the files yet): "
              + ", ".join(ed["left_out"]))
    return p


if __name__ == "__main__":
    if "--print" in sys.argv:
        print(json.dumps(build(None), ensure_ascii=False, indent=1)[:6000])
    else:
        print("wrote", write(None))
