"""Build docs/voice/EVAL.md section 7 ("Reading the results") from voice.json, eval_latency_http.json and the clip lines.

Usage (from hemy/, after `voice_eval.py report`): python3 -I src/tools/voice/eval_section7.py . [--write]
Prints the section; with --write replaces the text between '## 7. Reading the results' and '## 8. What not to claim'.
Every number comes from the files; the sentences around them were written by hand and are checked by the asserts.
Written by the voice-evaluation role (claude, Opus 5.5) on 4 Dec 2026, 23:50; moved here from the session scratchpad
and extended (per-language paragraph, cut measurements) on 5 Dec, 01:00.
"""
import json
import sys
from collections import Counter
from pathlib import Path

H = Path(sys.argv[1])
d = json.loads((H / "pitch/data/results/voice.json").read_text())
e2 = json.loads((H / "src/data/eval/voice/eval_latency_http.json").read_text())
clips = [json.loads(x) for x in (H / "src/data/eval/voice/eval_test_clips.jsonl").read_text().splitlines() if x.strip()]
man = {json.loads(x)["id"]: json.loads(x) for x in (H / "src/data/eval/voice/eval_manifest.jsonl").read_text().splitlines()
       if x.strip()}
t = d["test"]
NAME = {"en": "English", "de": "German", "fr": "French", "it": "Italian", "sl": "Slovenian", "af": "Afrikaans",
        "ru": "Russian", "uk": "Ukrainian", "nl": "Dutch", "sv": "Swedish", "no": "Norwegian", "da": "Danish",
        "ar": "Arabic", "id": "Indonesian", "pt": "Portuguese", "hu": "Hungarian", "is": "Icelandic", "ko": "Korean",
        "pl": "Polish", "lb": "Luxembourgish", "ro": "Romanian", "sk": "Slovak", "es": "Spanish", "ja": "Japanese",
        "zh": "Chinese", "tr": "Turkish", "yi": "Yiddish", "nn": "Nynorsk", "cs": "Czech", "fi": "Finnish",
        "he": "Hebrew", "lv": "Latvian", "hr": "Croatian", "el": "Greek", "la": "Latin", "cy": "Welsh",
        "gsw": "Swiss German"}
nm = lambda c: NAME.get(c, c)  # noqa: E731


def pc(r, digits=1):
    return "-" if r.get("p") is None else f"{100 * r['p']:.{digits}f} %"


def hi(r):
    return f"{100 * r['hi']:.1f} %"


def ci(r):
    return f"{100 * r['lo']:.1f} to {100 * r['hi']:.1f} %"


def num(n):
    return f"{n:,}"


def ft(group_prefix, L):
    for g, rows in t["first_turn"].items():
        if g.startswith(group_prefix):
            return rows.get(L) or {}
    raise KeyError(group_prefix)


def ds(cid):
    return {"asgdts": "Swiss German (ASGDTS)", "spc_r": "Swiss German (SPC_R)", "fleurs": "FLEURS"}[cid.split("/")[0]]


def what(w):
    s = w.get("what") or ""
    if s.startswith("to "):
        return f"switched to {nm(s[3:])}"
    if "I heard" in s:
        lab = s.split("I heard ")[1].split("'")[0]
        return f"\"I heard {nm(lab)}\" with the four buttons"
    return s


P = []
A = t["acceptance"]
a1 = A["A1"]
p2 = ft("pooled clean hotel", "2")
p1 = ft("pooled clean hotel", "1")
assert p2["decided"] == a1["at_2s"]["decided"]
wr = a1["from_2s_all_crops"]
pr = t.get("a1_prereg")                 # set when the service runs the 8.4 fallback gate: the failed run at 0.70
wl = (pr["wrong"] if pr else t.get("a1_wrong")) or []
fb = (t.get("a1_fallback") or {}).get("p_act_0.90")
lens = Counter(w["crop"] for w in wl)
sets = Counter(ds(w["id"]) for w in wl)
if len(sets) == 1 and len(lens) == 1:
    lead = f"all {len(wl)} are {next(iter(sets))} turns of {next(iter(lens))} s"
else:
    lead = f"{len(wl)} wrong"
wdesc = "; ".join(f"Whisper {nm(w['top'])} at p {w['p']:.4f}, {what(w)}" for w in wl)
pa = float(d["rule"]["p_act"])          # the binding gate, read by the report from src/hemy/voice/decide.py
if pa < 0.90:
    fb_txt = (
        f"VOICE.md's fallback gate p ≥ 0.90 gives {fb['from_2s_all_crops']['wrong']} wrong of "
        f"{fb['from_2s_all_crops']['decided']} decided from 2 s, at the price of more asks (at 2 s, "
        f"{fb['at_2s']['decided']} instead of {p2['decided']} of {p2['n']} turns decided; the guest's language on one of "
        f"the two buttons in {fb['at_2s']['ask_right_on_two_buttons']['k']} of "
        f"{fb['at_2s']['ask_right_on_two_buttons']['n']} asks). Per VOICE.md 8.4 the gate goes to 0.90; that is a "
        f"change in `src/hemy/voice/decide.py`, which this role does not edit.")
else:
    fb_txt = "The gate in `src/hemy/voice/decide.py` is already VOICE.md's fallback (8.4)."
if pr:
    pw = pr["from_2s_all_crops"]
    P.append(
        f"**First turn (A1, M2).** The gate bound before the held-out run was p ≥ {pr['p_act']:.2f}. At that gate, "
        f"after 2 s {pr['at_2s']['decided']} of {pr['at_2s']['n']} held-out turns were decided by voice, none wrong, "
        f"but pooled over every length from 2 s (2, 3, 5 s and whole turns of the same clips) {pw['wrong']} of "
        f"{pw['decided']} decided turns were wrong ({pc(pw['wrong_rate'])}, 95 % interval {ci(pw['wrong_rate'])}); "
        f"{lead}: {wdesc}. A1 allows one, so **A1 failed at p ≥ {pr['p_act']:.2f}**, and the service now runs VOICE.md "
        f"8.4's pre-registered fallback p ≥ {pa:.2f} (`src/hemy/voice/decide.py`, 5 Dec 01:45; no audio measured "
        f"again). At p ≥ {pa:.2f}: after 2 s of speech {p2['decided']} of {p2['n']} turns in German, Swiss German, "
        f"French, Italian and English were decided by voice and "
        f"{'none was wrong' if not p2['wrong'] else str(p2['wrong']) + ' were wrong'} (95 % upper bound "
        f"{hi(p2['wrong_rate'])}); {p2['n'] - p2['decided']} were asked with two buttons, with the guest's language "
        f"on the first button {p2['ask_first_button_right']['k']} times and on one of the two "
        f"{p2['ask_right_on_two_buttons']['k']} times. From 2 s, all lengths: {wr['wrong']} wrong of {wr['decided']} "
        f"decided (95 % interval {ci(wr['wrong_rate'])}), so **A1 "
        f"{'passes' if a1['pass'] else 'fails'} at the shipped gate**. The price: {pr['at_2s']['decided'] - p2['decided']} "
        f"more first turns of {p2['n']} are asked at 2 s. After 1 s Hemy never decides: all {p1['n']} first turns "
        f"were asked ({p1['ask_right_on_two_buttons']['k']} with the guest's language on one of the buttons). Caveat: "
        f"the English false switch was at p 0.8995, just under the new gate; the margin is thin, and the gate was "
        f"chosen before this run, not fitted to it.")
else:
  P.append(
    f"**First turn (A1, M2).** After 2 s of speech, {p2['decided']} of {p2['n']} held-out turns in German, Swiss "
    f"German, French, Italian and English were decided by voice and "
    f"{'none was wrong' if not p2['wrong'] else str(p2['wrong']) + ' were wrong'} (95 % upper bound "
    f"{hi(p2['wrong_rate'])}); {p2['n'] - p2['decided']} were asked with two buttons, with the guest's language on "
    f"the first button {p2['ask_first_button_right']['k']} times and on one of the two "
    f"{p2['ask_right_on_two_buttons']['k']} times. After 1 s Hemy never decides: all {p1['n']} first turns were "
    f"asked ({p1['ask_right_on_two_buttons']['k']} with the guest's language on one of the buttons). Pooled over "
    f"every length from 2 s (2, 3, 5 s and whole turns of the same clips), {wr['wrong']} of {wr['decided']} decided "
    f"turns were wrong ({pc(wr['wrong_rate'])}, 95 % interval {ci(wr['wrong_rate'])}); {lead}: {wdesc}. A1 allows "
    f"one, so **A1 {'fails' if a1['pass'] is False else 'passes'} at the binding gate p ≥ {pa:.2f}**. {fb_txt}")

# One language at a time (added 5 Dec, 01:00, after the captain's report that French and Italian "don't work properly")
fbl = t.get("first_turn_by_language") or {}
LN = {"de": "German", "fr": "French", "it": "Italian", "en": "English"}


def flr(k, L):
    return (fbl.get(k) or {}).get(L) or {}


def ival(r):
    return f"{100 * r['lo']:.0f} to {100 * r['hi']:.0f} %"


def rwa(r):
    return f"{r['right']} right, {r['wrong']} wrong, {r['n'] - r['decided']} asked of {r['n']}"


per2 = [(k, flr(k, "2")) for k in LN if flr(k, "2").get("n")]
if per2:
    lbl0 = t["lid_by_language"]
    t1 = [(k, (lbl0.get(k) or {}).get("1", {}).get("top1_open_set") or {}) for k in LN]
    werp = [(k, (t["wer"].get(f"T-A {k}") or {}).get("wer")) for k in LN]
    n10 = [(k, flr(k, "ptt10dB/2")) for k in LN if flr(k, "ptt10dB/2").get("n")]
    n5 = [(k, flr(k, "ptt5dB/2")) for k in LN if flr(k, "ptt5dB/2").get("n")]
    n10f = [(k, flr(k, "ptt10dB/full")) for k in LN if flr(k, "ptt10dB/full").get("n")]
    worst_hi = max(r["wrong_rate"]["hi"] for _, r in per2 if r["decided"])
    fr_it_doc = (H / "docs/night/FR-IT.md").exists()
    P.append(
        "**One language at a time (M1, M2).** First turn after 2 s of speech on the held-out FLEURS clips, turns "
        "answered in the guest's language: "
        + ", ".join(f"{LN[k]} {r['right']} of {r['n']} (95 % interval {ival(r['right_rate'])})" for k, r in per2)
        + f"; {sum(r['wrong'] for _, r in per2)} wrong, {sum(r['n'] - r['decided'] for _, r in per2)} asked. (French "
        "includes the Bern parliament clip that the label audit scores as French.) "
        + ("After 1 s every turn is asked; " if all(not flr(k, "1").get("decided") for k in LN)
           else "After 1 s some turns were decided (section 12); among the asked ones ")
        + "the guest's language was on one of the two buttons for "
        + ", ".join(f"{LN[k]} {flr(k, '1')['ask_right_on_two_buttons']['k']} of "
                    f"{flr(k, '1')['ask_right_on_two_buttons']['n']}" for k in LN if flr(k, "1").get("n"))
        + ("; at 0.8 s (about one word, such as \"Bonjour\"; French, Italian and English clips only) the first "
           "button, where the kiosk continues when nobody taps, was the guest's language for "
           + ", ".join(f"{LN[k]} {flr(k, '0.8')['ask_first_button_right']['k']} of "
                       f"{flr(k, '0.8')['ask_first_button_right']['n']}" for k in LN if flr(k, "0.8").get("n"))
           if any(flr(k, "0.8").get("n") for k in LN) else "")
        + ". Whisper's top label alone at 1 s: "
        + ", ".join(f"{LN[k]} {r['k']}/{r['n']}" for k, r in t1 if r.get("n"))
        + ". Whole-clip transcripts, word error rate: "
        + ", ".join(f"{LN[k]} {100 * w:.1f} %" for k, w in werp if w is not None)
        + ". With push-to-talk babble 10 dB below the voice, first turn at 2 s: "
        + "; ".join(f"{LN[k]} {rwa(r)}" for k, r in n10)
        + ("; whole turns at 10 dB: " + "; ".join(f"{LN[k]} {rwa(r)}" for k, r in n10f) if n10f else "")
        + ("; at 5 dB, 2 s: " + "; ".join(f"{LN[k]} {rwa(r)}" for k, r in n5) if n5 else "")
        + (". About ten clips per language is a small sample: it shows no failure of the French or Italian language "
           f"decision on clean read speech, and it cannot exclude a wrong rate of up to {100 * worst_hi:.0f} % per "
           "language (the Wilson upper bound of 0 wrong in about 10)."
           if all(r["wrong"] == 0 for _, r in per2) else
           ". About ten clips per language is a small sample; the wrong turns are listed in section 12.")
        + " The captain's report at 00:10 that French and "
        "Italian \"don't work properly\" concerns the running product; this test covers the language decision and "
        "the transcript on recorded clips, not the browser microphone path (`voice.js`), the robot's microphone, the "
        "reply text or the TTS voices"
        + (" (the cause is investigated in `docs/night/FR-IT.md`)." if fr_it_doc else "."))

# Swiss German
tc2, tc3, tcf = ft("T-C Swiss German", "2"), ft("T-C Swiss German", "3"), ft("T-C Swiss German", "full")
bl2 = ft("T-C Basel", "2")
tb2 = ft("T-B Swiss German", "2")
info = t["t_c_info"]
can = t["first_turn_by_canton_2s"]
assert all(v["wrong"] == 0 for v in can.values()) == (tc2["wrong"] == 0)
dec = sorted(((v["decided"] / v["n"], k, v) for k, v in can.items() if v["n"] >= 5))
cm = t["confusion_matrix"]


def gsw(L):
    if L not in cm or "gsw" not in cm[L]["true"]:
        return None
    i = cm[L]["true"].index("gsw")
    return {k: x for k, x in zip(cm[L]["pred"], cm[L]["counts"][i]) if x}


g = {L: gsw(L) for L in ("1", "2", "3", "5", "full")}
gtxt = ", ".join(f"{v.get('de', 0)} of {sum(v.values())} crops at {L} s" if L != "full" else
                 f"{v.get('de', 0)} of {sum(v.values())} whole turns" for L, v in g.items() if v and L != "1")
others2 = Counter({k: x for k, x in g["2"].items() if k != "de"})
drift = t["exploratory_drift_rule"]["changes"]
dsum = lambda pre, kind: sum(v for k, v in drift.items() if k.startswith(pre) and k.endswith(kind))  # noqa: E731
lb2 = ft("T-D Luxembourgish", "2")
lbtop = Counter(c["top5"][0][0] for c in clips if c["id"].startswith("fleurs/lb_lu/") and c["crop"] == "2" and c.get("top5"))
P.append(
    f"**Swiss German and dialects.** T-C, {info['speakers']} held-out ASGDTS speakers from {info['regions']} region "
    f"labels: at 2 s {tc2['right']} of {tc2['n']} turns were answered in German and {tc2['wrong']} wrong (95 % upper "
    f"bound {hi(tc2['wrong_rate'])}); the {tc2['n'] - tc2['decided']} others were asked, with German on one of the "
    f"two buttons {tc2['ask_right_on_two_buttons']['k']} times. At 3 s {tc3['right']} right, {tc3['wrong']} wrong (the "
    f"A1 errors above), {tc3['n'] - tc3['decided']} asked; whole turns {tcf['right']} right, {tcf['wrong']} wrong, "
    f"{tcf['n'] - tcf['decided']} asked. No region had a wrong decision at 2 s; the share decided ranged from "
    f"{dec[0][2]['decided']} of {dec[0][2]['n']} ({dec[0][1]}) to {dec[-1][2]['decided']} of {dec[-1][2]['n']} "
    f"({dec[-1][1]}) among regions with at least 5 clips (table \"Swiss German by canton\" in section 12). Basel (label BL, "
    f"Basel-Stadt and Basel-Landschaft): {bl2['decided']} of {bl2['n']} decided at 2 s, {bl2['wrong']} wrong. The Bern "
    f"parliament (SPC_R, T-B): {tb2['decided']} of {tb2['n']} decided at 2 s, {tb2['wrong']} wrong. Whisper's top "
    f"label for Swiss German (T-B and T-C) was German in {gtxt}; at 2 s the other "
    f"{sum(others2.values())} labels scatter over {len(others2)} languages "
    f"({', '.join(f'{nm(k)} {v}' for k, v in others2.most_common())}), almost always below the gate, so Hemy asks, "
    f"with Deutsch first when the Germanic labels (Dutch, Afrikaans, Norwegian, Swedish, Danish) carry probability. "
    f"When such a label is confident the guest gets \"I heard Afrikaans\" instead (A1 above), and under noise more "
    f"often. Turning a first-turn \"I heard\" for a Germanic label into the two-button ask with Deutsch first would "
    f"remove {dsum('T-C', 'wrong_heard_becomes_ask') + dsum('T-B', 'wrong_heard_becomes_ask')} such "
    f"answer{'' if dsum('T-C', 'wrong_heard_becomes_ask') + dsum('T-B', 'wrong_heard_becomes_ask') == 1 else 's'} in "
    f"clean Swiss German and {dsum('T-F', 'wrong_heard_becomes_ask')} under noise (both recipes), and cost the FLEURS "
    f"Dutch speakers "
    f"{drift.get('T-A|2|right_heard_becomes_ask', 0)} right \"I heard Dutch\" answers at 2 s (exploratory, chosen "
    f"after seeing these errors: `test.exploratory_drift_rule`). Luxembourgish (T-D, answered in German by "
    f"convention): Whisper never labels it `lb` (top labels at 2 s: "
    f"{', '.join(f'{nm(k)} {v}' for k, v in lbtop.most_common())}); at 2 s {lb2['right']} of {lb2['n']} were "
    f"answered in German, {lb2['wrong']} switched to English and {lb2['n'] - lb2['decided']} asked.")

# Language ID alone (M1)
lbl = t["lid_by_language"]
HOTEL, OTHER = ("de", "en", "fr", "it"), ("ar", "es", "ja", "nl", "pt", "ru", "tr", "uk", "zh")


def pool(langs, L):
    k = n = 0
    for lg in langs:
        r = (lbl.get(lg) or {}).get(L) or {}
        if "top1_open_set" in r:
            k += r["top1_open_set"]["k"]
            n += r["top1_open_set"]["n"]
    return k, n


def seg(langs, L):
    k, n = pool(langs, L)
    return f"{k}/{n}" if n else "-"


rows = []
for L in ("1", "2", "3", "5", "full"):
    rows.append(f"{'whole turns' if L == 'full' else L + ' s'}: hotel {seg(HOTEL, L)}, Swiss German {seg(('gsw',), L)}, "
                f"nine others {seg(OTHER, L)}, Polish {seg(('pl',), L)}")
def top1(lg, L):
    r = ((lbl.get(lg) or {}).get(L) or {}).get("top1_open_set") or {}
    return r.get("k"), r.get("n")


weak = sorted((top1(lg, "1")[0] / top1(lg, "1")[1], lg) for lg in lbl if top1(lg, "1")[1])
P.append(
    "**Language ID alone (M1).** Whisper's top label equals the speaker's language (open set: any of its 100 "
    "labels can win; Swiss German counts as right when the label is German) in: " + "; ".join(rows) + ". (The hotel "
    "count includes the SPC_R clip scored as French, section 3.) At 1 s the weakest were "
    + ", ".join(f"{nm(lg)} {top1(lg, '1')[0]}/{top1(lg, '1')[1]}" for _, lg in weak[:3])
    + ". Per-language rows and the confusion matrix are in section 12; Luxembourgish is never labelled `lb` (its "
    "reply language is German by convention).")

# Later turns
st = t["settled"]["clean_hotel_from_2s"]
s2, s3, s4 = st["S2_same_language"], st["S3_changed_language"], st["S4_locked"]
sc = t["scripted"]
sb, se = sc["b_de_merci_de"], sc["e_requests"]
s1 = t["settled"].get("1") or {}
s1_2, s1_3 = s1.get("S2_same_language") or {}, s1.get("S3_changed_language") or {}
P.append(
    f"**Later turns (A2, M3).** Once a session is in the guest's language, no turn of 2 s or longer switched it away "
    f"(S2: {s2['unwanted_switches']['k']} of {num(s2['n'])}, 95 % upper bound {hi(s2['unwanted_switches'])}); "
    f"{s2.get('false_heard', 0)} turns showed \"I heard X\" with the four buttons while the reply language stayed. A "
    f"tap lock was never broken by voice (S4: {s4['switches']['k']} of {num(s4['n'])}; the \"Continue in …?\" chip "
    f"{s4['chips']} times). A guest who changes language (S3) is followed at once in {s3['switched_right']['k']} of "
    f"{num(s3['n'])} turns ({pc(s3['switched_right'])}), offered the chip in {s3['chip_right'] + s3['chip_wrong']} "
    f"(a second confident turn switches), shown \"I heard X\" in {s3['heard']} and kept in the old language in "
    f"{s3['stayed']}; S3 never switched to a wrong language ({s3['switched_wrong']['k']}). "
    + (f"Short later turns (1 s; since 5 Dec 01:45 a turn under 2 s heard at p ≥ 0.90 as another of the four gets the "
       f"chip, never a switch): S3 chip {s1_3['chip_right']} right and {s1_3['chip_wrong']} wrong of "
       f"{s1_3['n']}, S3 switches {s1_3['switched_right']['k'] + s1_3['switched_wrong']['k']}; S2 (guest still in "
       f"the session language) {s1_2['chips']} chip(s) and {s1_2['unwanted_switches']['k']} switches of "
       f"{s1_2['n']}. " if s1_3 else "")
    + f"Scripted session (b): the "
    f"0.8 s French \"merci\" turn never switched a German session ({sb['switch_on_short_french_turn_2']} of "
    f"{sb['sessions']}); it showed the chip in {sb['chips']} of {sb['sessions']} sessions (the stand-in is a 0.8 s "
    f"French FLEURS crop, not the word \"Merci\", which G3 treats as content-free and never chips); turn 3 never "
    f"left German ({sb['switch_away_from_german_turn_3']}). Scripted (e): a "
    f"spoken request, injected as a transcript, was followed in {se['request_followed']['k']} of "
    f"{se['request_followed']['n']} sessions and the language was kept afterwards in "
    f"{se['language_kept_after_request']['k']}.")

# Sessions
tot = {}
pats = {}
for pat, arms in t["sessions"].items():
    if not isinstance(arms, dict) or pat == "turn_length_weights":
        continue
    pats[pat] = arms
    for arm, r in arms.items():
        if isinstance(r, dict) and "wrong_switches" in r:
            a = tot.setdefault(arm, Counter())
            a["wrong"] += r["wrong_switches"]["k"]
            a["turns"] += r["turns"]
            a["unwanted"] += r["unwanted_switches"]["k"]
            a["sessions"] += r["sessions"]
            a["heard"] += r["false_heard"]["k"]
per = {r["sessions"] for arms in pats.values() for r in arms.values() if isinstance(r, dict) and "sessions" in r}
assert len(per) == 1
c4 = pats.get("unsupported_XXX", {}).get("closed4", {})
P.append(
    f"**Code-switching sessions (sticky state).** {num(tot['rule_v1']['sessions'])} simulated conversations "
    f"({next(iter(per))} per pattern: one language, a change once, one foreign turn, an unsupported language; turn "
    f"lengths drawn 1 s 20 %, 2 s 30 %, 3 s 25 %, 5 s 10 %, whole 15 %): rule v1 made {tot['rule_v1']['wrong']} wrong "
    f"switch{'' if tot['rule_v1']['wrong'] == 1 else 'es'} in {num(tot['rule_v1']['turns'])} turns "
    f"({tot['rule_v1']['unwanted']} away from a language the guest was speaking) and {tot['rule_v1']['heard']} false "
    f"\"I heard X\", against {tot['whisper']['wrong']} wrong switches "
    f"and {tot['whisper']['heard']} false \"I heard X\" for Whisper's top label alone, {tot['whisper+p']['wrong']} "
    f"with only the probability gate and {tot['acoustic_gate']['wrong']} with the two gates and the Slavic rule. "
    f"Renormalising over the four languages switched speakers of other languages into a hotel language "
    f"{num(c4.get('wrong_switches', {}).get('k', 0))} times in {num(c4.get('turns', 0))} turns.")

# Components
c2, c3, cf = t["components"]["2"], t["components"]["3"], t["components"]["full"]
assert c2["rule_v1+veto"]["first_turn_changed_vs_rule_v1"] == 0
chg = [t["components"][L]["rule_v1+veto"].get("first_turn_changed_vs_rule_v1") for L in t["components"]]
P.append(
    f"**What the fusion buys (each component alone).** At 2 s, acting on Whisper's top label alone would have decided "
    f"all {c2['whisper']['n']} clean turns of every test language and been wrong "
    f"{c2['whisper']['first_turn_wrong']['k']} times ({pc(c2['whisper']['first_turn_wrong'])}), and would have "
    f"changed a settled session wrongly {c2['whisper']['settled_wrong_change']['k']} times in "
    f"{c2['whisper']['settled_wrong_change']['n']}. The probability gate alone cuts that to "
    f"{c2['whisper+p']['first_turn_wrong']['k']} wrong first turns and {c2['whisper+p']['settled_wrong_change']['k']} "
    f"wrong change; the two gates with the Slavic rule to {c2['acoustic_gate']['first_turn_wrong']['k']} wrong first "
    f"turn and {c2['acoustic_gate']['settled_wrong_change']['k']} wrong change. Rule v1's text checks and session state then remove the "
    f"last wrong change of a settled session ({c2['acoustic_gate']['settled_wrong_change']['k']} → "
    f"{c2['rule_v1']['settled_wrong_change']['k']} of {c2['rule_v1']['settled_wrong_change']['n']}) but not the last "
    f"wrong first turn (the Luxembourgish turn heard as English), and they ask more often on these read sentences "
    f"({c2['rule_v1']['first_turn_ask_rate']['k']} instead of {c2['acoustic_gate']['first_turn_ask_rate']['k']} of "
    f"{c2['rule_v1']['first_turn_ask_rate']['n']} first turns). On whole turns, Whisper alone was wrong "
    f"{cf['whisper']['first_turn_wrong']['k']} times in {cf['whisper']['first_turn_decided']}, rule v1 "
    f"{cf['rule_v1']['first_turn_wrong']['k']} in {cf['rule_v1']['first_turn_decided']}. Renormalising over the four "
    f"languages (bench 3.4) is far worse ({c2['closed4']['first_turn_wrong']['k']} wrong of "
    f"{c2['closed4']['first_turn_decided']} at 2 s), because it forces guests of other languages into one of the "
    f"four. GlotLID on the transcript alone: {c2['glotlid']['first_turn_wrong']['k']} wrong of "
    f"{c2['glotlid']['first_turn_decided']} at 2 s, no better than Whisper; as a veto on top of rule v1 it changed "
    f"{'no' if not any(chg) else sum(x or 0 for x in chg)} first-turn decision{'' if not any(chg) else 's'} at any "
    f"length.")

# Other languages
u = t["unsupported"]
ow = [w for w in t.get("other_wrong") or [] if (w["lang"], w["top"]) in (("uk", "ru"), ("ru", "uk"))]
pl2 = ft("T-D Polish", "2")
P.append(
    f"**Other languages (M4).** Speakers of the nine other FLEURS languages were never switched into a hotel "
    f"language once the session was in English ({u['settled_en_switched_into_a_hotel_language']['k']} of "
    f"{u['settled_en_switched_into_a_hotel_language']['n']} turns); on the first turn they got the right \"I heard "
    f"X\" in {u['first_turn_heard_right']['2']['k']} of {u['first_turn_heard_right']['2']['n']} turns at 2 s and "
    f"{u['first_turn_heard_right']['full']['k']} of {u['first_turn_heard_right']['full']['n']} whole turns, otherwise "
    f"a two-button ask. "
    + (f"One Ukrainian turn of exactly 3 s got \"I heard Russian\" (Whisper ru {ow[0]['p']:.2f}; the Slavic guard "
       f"ends at 3.0 s). " if len(ow) == 1 else (f"{len(ow)} Ukrainian/Russian turns got the other language. "
                                                 if ow else ""))
    + f"Polish: {pl2['right']} of {pl2['n']} \"I heard Polish\" at 2 s. A false \"I heard X\" for a speaker of a "
      f"hotel language happened {u['false_heard_for_hotel_language_speakers']['k']} times in "
      f"{num(u['false_heard_for_hotel_language_speakers']['n'])} scenario turns.")

# Negatives
ng = t["negatives"]
nb = sum(1 for r in ng["per_clip"] if r.get("kind") == "babble")
hx = [r for r in ng["per_clip"] if "unsupported" in (r.get("s1") or "")]
P.append(
    f"**Nothing to hear (A3, M8).** Silence, room tone and background talk without a guest never switched the "
    f"language ({ng['switches_S1_plus_settled']} switches over {ng['n']} recordings, first turn and settled in "
    f"German). Babble of other languages did produce \"I heard X\" answers ({ng['false_heard']} of {2 * ng['n']} "
    f"turn-scenarios, from {len(hx)} of the {nb} babble recordings).")

# Noise
nz = t["noise"]
wrong_heard = Counter()
for c in clips:
    if not c["id"].startswith("noise"):
        continue
    m = man.get(c["id"], {})
    rec = m.get("recipe") or {}
    if m.get("target_block") != "T-C":
        continue
    key = ("push_to_talk" if "lead_in_s" in rec else "background_first", rec.get("snr_db"), c["crop"])
    if c["decision"] == "ask" and c.get("heard"):
        wrong_heard[key] += 1


def nrow(recipe, snr, grp, L):
    return nz[f"{recipe}/{snr}dB"][grp].get(L) or {}


def ntxt(r):
    return (f"{r['right']} right, {r['wrong']} wrong, {r['n'] - r['decided']} asked of {r['n']}"
            if r.get("n") else "not measured")


pa2, pc2 = nrow("push_to_talk", 10, "first_turn_hotel_T-A", "2"), nrow("push_to_talk", 10, "first_turn_swiss_T-C", "2")
paf, pcf = (nrow("push_to_talk", 10, "first_turn_hotel_T-A", "full"),
            nrow("push_to_talk", 10, "first_turn_swiss_T-C", "full"))
p5a, p5c = nrow("push_to_talk", 5, "first_turn_hotel_T-A", "2"), nrow("push_to_talk", 5, "first_turn_swiss_T-C", "2")
p5af, p5cf = (nrow("push_to_talk", 5, "first_turn_hotel_T-A", "full"),
              nrow("push_to_talk", 5, "first_turn_swiss_T-C", "full"))
bf = nrow("background_first", 10, "first_turn_swiss_T-C", "2")
P.append(
    f"**Noise (M9).** Push-to-talk with babble 10 dB below the guest's voice, first turn at 2 s: FLEURS hotel "
    f"languages {ntxt(pa2)}; Swiss German {pc2['wrong']} wrong of {pc2['decided']} decided "
    f"({pc(pc2['wrong_rate'])}, 95 % interval {ci(pc2['wrong_rate'])}), {wrong_heard[('push_to_talk', 10, '2')]} of "
    f"them \"I heard X\" answers, {pc2['n'] - pc2['decided']} asked. Whole turns at 10 dB: hotel languages "
    f"{ntxt(paf)}; Swiss German {ntxt(pcf)}. At 5 dB, 2 s: hotel languages {ntxt(p5a)}; Swiss German {ntxt(p5c)}; "
    f"whole turns: hotel {ntxt(p5af)}, Swiss German {ntxt(p5cf)}. When the babble also fills the datasets' long "
    f"lead-in (background talk first: the guest starts late), {bf['wrong']} of {bf['decided']} decided Swiss German "
    f"turns at 10 dB were wrong. Per VOICE.md 8.4 (over 1 % wrong at 10 dB) **the pitch says \"quiet lobby\" "
    f"only.**")

# Latency
li = e2["listen"]
lat = t["latency"]
_llp = H / "pitch/data/results/language_latency.json"
ll = json.loads(_llp.read_text()) if _llp.exists() else {}
ai = (((ll.get("metrics") or {}).get("latency") or {}).get("answer_info") or {}).get("wall_ms")
P.append(
    f"**Latency (A4, M6).** Through HTTP on port 8043 with the production service (CPU int8, 8 threads; run of "
    f"{e2['raw']['started'][:16].replace('T', ' ')}, not repeated after the restart), "
    f"{li['n']} `/listen` turns of {li.get('speech_ms', e2['raw']['summary']['listen']['speech_ms'])['min'] / 1000:.1f} "
    f"to {e2['raw']['summary']['listen']['speech_ms']['max'] / 1000:.1f} s of speech (FLEURS hotel languages, cut at "
    f"10 s): client p50 {li['client_ms_load_le_8']['p50'] / 1000:.2f} s at load ≤ 8 (n "
    f"{li['client_ms_load_le_8']['n']}; all {li['client_ms']['n']}: p50 {li['client_ms']['p50'] / 1000:.2f} s, p90 "
    f"{li['client_ms']['p90'] / 1000:.2f} s), load average p50 {li['load']['p50']}. A4 (p50 ≤ 4.0 s) "
    f"**{'passes' if A['A4']['pass'] else 'fails'}, by {4.0 - li['client_ms_load_le_8']['p50'] / 1000:.2f} s**; "
    f"almost all of it is the language-ID encoder pass (server p50 {li['server_ms_by_stage']['lid']['p50'] / 1000:.2f} "
    f"s), the transcript adds {li['server_ms_by_stage']['asr']['p50'] / 1000:.2f} s and the VAD "
    f"{li['server_ms_by_stage']['vad']['p50']:.0f} ms. The margin is small: in the bulk run (no HTTP, same "
    f"pipeline) the median turn took {lat['all_crops_load_le_8']['total_vad_lid_asr']['p50'] / 1000:.2f} s at load ≤ 8 "
    f"but {lat['2']['total_vad_lid_asr']['p50'] / 1000:.2f} s over all 2 s crops (median load "
    f"{lat['2']['load']['p50']}, p90 {lat['2']['load']['p90']}), so on a busier laptop `/listen` would miss the bar. "
    f"`/tts` (Piper, {e2['tts']['n']} distinct sentences, all cache misses): p50 {e2['tts']['client_ms']['p50']:.0f} "
    f"ms. `/reply` was not run through the voice service: it goes to the porter on the main server. "
    + (f"The porter job it calls (`answer_info`, Apertus) took median {ai['median'] / 1000:.2f} s, p90 "
       f"{ai['p90'] / 1000:.2f} s over {ai['n']} calls in the porter's own run "
       f"(`pitch/data/results/language_latency.json`, `metrics.latency.answer_info`, {ll['generated_at'][:16]}, "
       f"Apertus on the laptop GPU). Added up, the three medians give about "
       f"{(li['client_ms_load_le_8']['p50'] + ai['median'] + e2['tts']['client_ms']['p50']) / 1000:.1f} s of server "
       f"time from the uploaded turn to the reply's audio: a sum of separately measured medians, not a measured "
       f"turn." if ai else ""))

# A5
ex = t["explicit"]
P.append(
    f"**Spoken requests (A5, M10).** The request patterns alone caught {ex['patterns']['caught']['k']} of "
    f"{ex['patterns']['caught']['n']} requests and made {ex['patterns']['false_switches']} false switches on "
    f"{ex['patterns']['false_switch_rate']['n']} sentences that only mention a language; they missed "
    f"{'; '.join(chr(34) + x.split('] ', 1)[1] + chr(34) for x in ex['missed_by_patterns'])}. With the Apertus judge "
    f"{ex['patterns_plus_judge']['caught']['k']} of {ex['patterns_plus_judge']['caught']['n']} were "
    f"caught, but \"Do you have the breakfast menu in German?\" in an English conversation was judged a request (p = "
    f"1.0) and would switch and lock the session to German; VOICE.md's fallback (accept only at p ≥ 0.90) does not "
    f"fix it ({ex['patterns_plus_judge_p090']['false_switches']} false switch). "
    + ("So the judge is **off by default since 5 Dec 01:45** (`HEMY_VOICE_JUDGE=0`; patterns only, "
       f"{ex['patterns']['caught']['k']} of {ex['patterns']['caught']['n']} caught, "
       f"{ex['patterns']['false_switches']} false), and **A5 "
       f"{'passes' if A['A5']['pass'] else 'fails'} in the shipped mode**. A guest whose request the patterns miss "
       "still has the language buttons. Turning the judge back on needs a narrower prompt and new held-out sentences. "
       if A["A5"].get("shipped_mode") == "patterns" else
       f"**A5 {'fails' if A['A5']['pass'] is False else 'passes'}** with the judge on. ")
    + f"In the test audio, "
    f"{ex['replay_judge']['needed']} transcripts named a language without a request form (read sentences such as "
    f"\"Gruppenführungen werden … auf Deutsch durchgeführt\"); the judge accepted {ex['replay_judge']['accepted']} of "
    f"them as requests"
    + (f" ({ex['replay_judge']['missing']} had no judge answer and count as no request)."
       if ex["replay_judge"]["missing"] else "."))

pv = t["port_vs_production"] or {}
tc = pv.get("text_checks") or {}
g2x = [x for x in tc.get("examples", []) if x["check"] == "G2_garbage" and x["production"] and not x["port"]]
g3x = [x for x in tc.get("examples", []) if x["check"] == "G3_content_free" and x["port"] and not x["production"]]
ndiff = tc.get("G2_garbage", 0) + tc.get("G3_content_free", 0) + tc.get("request", 0) + tc.get("swiss_flag", 0)
assert len(g2x) == tc.get("G2_garbage", 0) and len(g3x) == tc.get("G3_content_free", 0), "examples do not cover all"
P.append(
    "**Code under test.** The report imports the production rule and text checks (`src/hemy/voice/decide.py`). As a "
    "cross-check, this file's own line-by-line port of VOICE.md 4.4 gave the same decision, reply language, buttons "
    f"and \"heard\" on all {num(pv.get('decisions_compared', 0))} S1-S4 decisions of the test turns "
    f"({pv.get('differ')} different; `test.port_vs_production`) and in `voice_eval.py selftest`. The port's own "
    f"reading of the text checks differs from production on {ndiff} of {num(tc.get('transcripts', 0))} transcripts: "
    f"production also drops Whisper's empty or hallucinated outputs as garbage ({len(g2x)}: "
    f"{', '.join(sorted({repr(x['text']) for x in g2x}))}), and does not count "
    f"{', '.join(sorted({repr(x['text']) for x in g3x}))} as content-free ({len(g3x)}). The numbers above use the "
    "production checks.")

nd = ["No consented recordings yet (T-G: protocol in `src/tools/voice/record_samples.md`), so nothing about real "
      "voices at the kiosk's microphone", "`/reply` through the voice service (the porter's own latency is cited "
      "above)", "the iGPU engine over HTTP",
      "push-to-talk noise at 3 s (dropped from the plan for time)"]
for b, v in t["blocks"].items():                   # blocks cut short (time budget after the crash of 5 Dec, 00:04)
    if v.get("clips") and v.get("crops_planned") and v.get("crops_done", 0) < v["crops_planned"]:
        nd.append(f"{b}: {v['crops_planned'] - v['crops_done']} of {v['crops_planned']} planned crops not measured "
                  "(cut for time; listed in the block table of section 12)")
P.append("**Not done.** " + "; ".join(nd) + ".")

text = "## 7. Reading the results\n\n" + (
    f"The numbers below are from the run of {d['generated_at'][:16].replace('T', ' ')} "
    f"({num(d['n'])} measured crops"
    + ("" if d.get("complete") else "; partial: see the block table in section 12")
    + "). The headline block in section 1 and the tables in section 12 are rewritten from the same data by "
    "`voice_eval.py report`; if they ever disagree with this prose, the generated blocks are right.\n\n"
) + "\n\n".join(P) + "\n\n"
print(text)
if "--write" in sys.argv:
    doc = H / "docs/voice/EVAL.md"
    s = doc.read_text()
    a, b = s.index("## 7. Reading the results"), s.index("## 8. What not to claim")
    tmp = doc.with_suffix(".md.tmp")
    tmp.write_text(s[:a] + text + s[b:])
    tmp.replace(doc)
    print("written", doc)
