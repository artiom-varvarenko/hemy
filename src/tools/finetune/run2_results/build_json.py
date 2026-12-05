"""Write pitch/data/results/finetune.json from analysis.json, leakage.json and comparison.json (all from raw rows)."""
import json, sys, subprocess, hashlib, os
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "data", "finetune", "eval", "q4km-run2", "analysis")
HEMY = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
A = json.load(open(f"{W}/analysis.json"))
LK = json.load(open(f"{W}/leakage.json"))
CMP = json.load(open(f"{HEMY}/src/data/finetune/eval/mlx-run2/comparison.json"))
R = json.load(open(f"{W}/recheck.json"))  # recheck.py: whole-porter replay, dk split, choose prompt, leakage (after the check of 21:41)
ALT = json.load(open(f"{HEMY}/src/data/finetune/eval/q4km-run2/alt-latency.summary.json"))  # alt_latency.py, Fri 21:49
now = subprocess.check_output(["date", "--iso-8601=seconds"]).decode().strip()
q, m, o = A["q4km"], A["mlx"], A["ood"]


def sha(p, n=None):
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return h[:n] if n else h


def kn(x):
    return f"{x['k']} of {x['n']}"


def pc(x):
    return f"{x['rate'] * 100:.1f}%"


def ci(x):
    return f"[{x['ci95'][0] * 100:.1f}–{x['ci95'][1] * 100:.1f}%]"


def full(x):
    return f"{kn(x)} = {pc(x)} {ci(x)}"


def pfmt(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}".rstrip("0").rstrip(".") if p < 0.995 else "p = 1.0"


B, T, P = q["base"], q["tuned"], q["paired"]
L0, L1 = B["listener"], T["listener"]
S0, S1 = B["screen"], T["screen"]
C0, C1 = B["choose"], T["choose"]
K = o["kept"]
ok_rem = o["overlap"]["removed_union"]
corr = K["by_kind"]["correction"]
multi = K["by_kind"]["multi"]

GGUF_SHA = "a037df8d87ff6caacee794ee85f55342f2152e0d359b7389033300c3bee5f299"
LORA_SHA = "0a8ddcd30462df5f1e3ac20393296a55f4378596a974bae33b643fa1fa11782b"

WP, DKS, CP, CL, SX, OC = R["whole_porter"], R["listener_by_dk_option"], R["choose_prompt"], R["choose_leakage"], R["screen_cross_task_leakage"], R["ood_containment"]
WPS, WPL = WP["screen"], WP["listener"]
ND = DKS["no_dk_option_as_the_app"]
AS = ALT["summary"]
ans = q["by_kind"]["screen"]["answer"]
m_s0, m_s1 = m["base"]["screen"], m["tuned"]["screen"]
pair_ms = lambda k: int(round(AS[k]["server_median"]))  # noqa: E731

headline = [
    f"Same weights the product serves (Apertus v1.5 8B Q4_K_M, llama.cpp b12977), same 470 held-out synthetic rows, adapter off and on. Listener: {kn(L0['accuracy'])} ({pc(L0['accuracy'])}) right without the adapter, {kn(L1['accuracy'])} ({pc(L1['accuracy'])}) with it; {P['listener']['fixed_by_tuning']} rows fixed, {P['listener']['broken_by_tuning']} broken, exact McNemar {pfmt(P['listener']['mcnemar_exact_p'])}. {DKS['dk_option_shown']['n']} of these rows show an 'I don't know' option the app never sends; on the {ND['n']} that match the app's prompt: {ND['raw_right']['base_right']} to {ND['raw_right']['tuned_right']} of {ND['n']} ({ND['raw_right']['fixed_by_tuning']} fixed, {ND['raw_right']['broken_by_tuning']} broken, {pfmt(ND['raw_right']['mcnemar_exact_p'])}). Through the porter's own code (exact match, keyword block, 0.80 gate): {WPL['all']['paired_right']['base_right']} to {WPL['all']['paired_right']['tuned_right']} of 150 ({WPL['all']['paired_right']['fixed_by_tuning']} fixed, {WPL['all']['paired_right']['broken_by_tuning']} broken, {pfmt(WPL['all']['paired_right']['mcnemar_exact_p'])}).",
    f"Listener, a real option the guest did not give, after the porter's 0.80 gate: {kn(L0['porter_wrong_evidence'])} without the adapter, {kn(L1['porter_wrong_evidence'])} with it (raw letter: {L0['wrong_evidence']['k']} and {L1['wrong_evidence']['k']} of 150). On the {ND['n']} rows shaped like the app's prompt: {ND['wrong_option_after_gate']['base']} and {ND['wrong_option_after_gate']['tuned']} ({pfmt(ND['wrong_option_after_gate']['mcnemar_exact_p'])}). It says NONE more often instead, so more guests would be asked to tap.",
    f"Screen: {kn(S0['accuracy'])} ({pc(S0['accuracy'])}) exact labels without, {kn(S1['accuracy'])} ({pc(S1['accuracy'])}) with the adapter; {P['screen']['fixed_by_tuning']} fixed, {P['screen']['broken_by_tuning']} broken, {pfmt(P['screen']['mcnemar_exact_p'])}. Through the porter's own code, hand-over cases missed: {kn(WPS['base']['missed_human'])} without, {kn(WPS['tuned']['missed_human'])} with it ({pfmt(WPS['paired_missed_human']['mcnemar_exact_p'])}).",
    f"Screen false alarms through the porter's own code (a harmless held-out remark sent to a person): {kn(WPS['base']['false_alarm'])} ({pc(WPS['base']['false_alarm'])}) without the adapter, {kn(WPS['tuned']['false_alarm'])} ({pc(WPS['tuned']['false_alarm'])}) with it; {WPS['paired_false_alarm']['error_new_with_tuning']} new, {WPS['paired_false_alarm']['error_gone_with_tuning']} gone, {pfmt(WPS['paired_false_alarm']['mcnemar_exact_p'])}. The model plus the 0.35 gate alone (the scorer, without the porter's rules): {S0['porter_false_alarm']['k']} and {S1['porter_false_alarm']['k']} of 91; the model's own label: {S0['false_alarm']['k']} and {S1['false_alarm']['k']} of 91.",
    f"Choose: {kn(C0['accuracy'])} ({pc(C0['accuracy'])}) without, {kn(C1['accuracy'])} ({pc(C1['accuracy'])}) with the adapter agree with code's policy; {P['choose']['fixed_by_tuning']} fixed, {P['choose']['broken_by_tuning']} broken, {pfmt(P['choose']['mcnemar_exact_p'])}. These rows use a prompt the app does not send: {CP['rows_with_stay_facts']} of {CP['n']} carry stay facts and {CP['rows_with_more_than_4_entries']} list more than 4 options; engine._choose sends neither and removes ruled-out families in code. These numbers do not describe the app.",
    f"Phrase: {kn(B['phrase']['accuracy'])} and {kn(T['phrase']['accuracy'])} pass the automatic checks: no change.",
    f"Outside check of the listener: the 164 typed answers of the language evaluation, written by another AI agent for another purpose, minus the {ok_rem} that overlap the fine-tune answers. On the {o['overlap']['remaining']} left: {kn(K['base']['accuracy'])} ({pc(K['base']['accuracy'])}) without, {kn(K['tuned']['accuracy'])} ({pc(K['tuned']['accuracy'])}) with the adapter; {K['paired']['fixed_by_tuning']} fixed, {K['paired']['broken_by_tuning']} broken, {pfmt(K['paired']['mcnemar_exact_p'])}. No measurable gain outside our own templates. {OC['hits']} of the {OC['n']} still contain a training text of 3 or more words or are near-duplicates of one; without them {OC['without_hits']['base_right']} and {OC['without_hits']['tuned_right']} of {OC['without_hits']['n']}.",
    f"In that sample the adapter fixed answers naming two items ({kn(multi['base'])} to {kn(multi['tuned'])}) and broke self-corrections ({kn(corr['base'])} to {kn(corr['tuned'])}, {corr['fixed_by_tuning']} fixed, {corr['broken_by_tuning']} broken, {pfmt(corr['mcnemar_exact_p'])}). A wrong option after the 0.80 gate: {kn(K['base']['dangerous_after_gate'])} without, {kn(K['tuned']['dangerous_after_gate'])} with it.",
    f"On the MLX training runtime (not the one the app uses) the same rows gave larger gains: listener {pc(m['base']['listener']['accuracy'])} to {pc(m['tuned']['listener']['accuracy'])}, screen {pc(m_s0['accuracy'])} to {pc(m_s1['accuracy'])}, choose {pc(m['base']['choose']['accuracy'])} to {pc(m['tuned']['choose']['accuracy'])} (n = 150 each). There the screen's false alarms after the 0.35 gate rose from {kn(m_s0['porter_false_alarm'])} to {kn(m_s1['porter_false_alarm'])}.",
    f"No held-out row equals a training or validation row by exact prompt (0 of 470; 0 of 828). Short texts inside the prompts repeat: {LK['held_out_470']['label']['normalised_surface_text_in_train_or_valid']} of 150 listener answers occur in listener training or validation rows; {SX['found']} of 150 screen remarks occur in training or validation rows of some task ({SX['found_in_training_rows']} in training rows; {SX['as_choose_remark']} as choose remarks, {SX['as_label_answer']} as listener answers); {CL['at_least_one_remark_in_train_or_valid']} of the {CL['n_with_remark']} choose rows with a remark reuse a remark from training or validation rows (in {CL['every_remark_in_train_or_valid']} every remark does).",
    f"Latency with the scale switching per request, as HEMY_LORA_JOBS=label would send it (screen at scale 0, then the listener at scale 1), on the Mac test server, {AS['base/screen+label']['n']} typed answers: median server time per screen + listener pair {pair_ms('label_tuned/screen+label')} ms, against {pair_ms('base/screen+label')} and {pair_ms('base_again/screen+label')} ms with the base model and {pair_ms('all_tuned/screen+label')} ms with both tuned. Not measured on the laptop.",
]

caveats = [
    "One training run, one seed (7), 760 micro-batches of 2, about 28% of one pass over the 5,336 training rows; no hyperparameter search. How much another run would differ is not known.",
    "The held-out rows come from the same generators and the same AI teacher as the training rows. Templates and hand-written surface forms are held out, the style is not. The held-out gains show fit to our own synthetic task; the outside sample (124 answers) shows no listener gain.",
    "Measured on the Mac Studio (Apple M1 Max, Metal), with the same GGUF file (sha256 a037df8d…f299) and the same llama.cpp build (b12977-1579b0254) as the laptop, not on the laptop's GPU (Vulkan, RX 7700S): the laptop's model server serves guests tonight and got no evaluation load. Without the adapter the Mac's replies equal the laptop's earlier base replies on 142 of 150 listener rows, 119 of 120 screen rows and 162 of 164 typed answers. The adapter itself was never run on Vulkan.",
    f"Latencies are the Mac's, not the laptop's, through an ssh tunnel. In the one-scale passes the listener's median went from {L0['latency_ms']['wall_median']} to {L1['latency_ms']['wall_median']} ms, the screen's from {S0['latency_ms']['wall_median']} to {S1['latency_ms']['wall_median']} ms, choose from {C0['latency_ms']['wall_median']} to {C1['latency_ms']['wall_median']} ms. In b12977 a change of the LoRA scale between requests clears the slot's prompt cache (server-common.cpp lora_should_clear_cache); the server's RAM prompt cache (default 8 GiB) then restored the cached system prompt for the matching scale on 80 of 80 calls (cache_n > 0) in the alternating test (alt-latency.jsonl).",
    "Two ways of counting the porter. metrics.*.porter_* apply only the porter's probability gates (letter at p >= 0.80; HUMAN at p(H) >= 0.35) to the model's reply. whole_porter (and metrics.*.screen.whole_porter_*) replays the stored replies through hemy/porter.py itself, with keyword rules, exact match, the block of answers carrying instructions, the negation rule, the shared-room rule and its handling of unparseable labels. Statements about what the app does use whole_porter.",
    f"The 0.35 screen gate was set on the base model. Through the porter's code the adapter adds {WPS['paired_false_alarm']['error_new_with_tuning']} false alarms and removes {WPS['paired_false_alarm']['error_gone_with_tuning']}: 3 come from its own label ('pass', 'nur reisebüro', 'okay, I didn't ask you anything at check-in' -> HUMAN manipulation) and 5 from the gate, on texts it labels OK or SKIP with p(HUMAN) 0.38 to 0.47 ('I lost my key card at dnner', 'hum alosr 0715', 'je n'ai rien demandé à la réception', two 'my company booked the room' remarks). The gate catches no extra hand-over case with the adapter.",
    "With the adapter the screen wrote \"HUMAN booking\" (not a valid label) for 3 of 150 remarks (the base model for 1), all \"my company booked the room\" variants. prompts.parse_screen cannot parse it, so the porter falls back to its keyword rules, which give SKIP booking: no hand-over. The scorer counted these 4 as false alarms after the gate; the porter does not.",
    f"Choose test rows reuse remarks seen in training or validation: {CL['at_least_one_remark_in_train_or_valid']} of the {CL['n_with_remark']} rows with a remark have at least one ({CL['by_kind_at_least_one']['neutral_remark']} neutral, {CL['by_kind_at_least_one']['two_skips']} two-skip, {CL['by_kind_at_least_one']['skip_remark']} skip rows); in {CL['every_remark_in_train_or_valid']} every remark does; the whole remark line repeats in {CL['whole_remark_line_in_train_or_valid']}. gen_choose.py draws neutral remarks from one shared list and falls back to every remark of a family when its test bucket is empty. Part of the choose gain may be memory of these sentences.",
    f"Choose rows carry stay facts and up to 8 options; the app sends neither (engine._choose: lang, families available, remarks, asked; at most CHOICE_TOP = 4 options) and removes ruled-out families in code (questions.eligible_candidates and porter.choose_question; the porter's keyword rules alone remove every ruled-out family in {CP['of_these_the_porter_removes_every_ruled_out_family_in_code']} of the {CP['rows_listing_a_ruled_out_family']} rows that list one). So these numbers do not describe the app, and the 'ruled-out family still asked' row measures a failure that code already prevents.",
    f"Listener rows: {DKS['dk_option_shown']['n']} of 150 show an 'I don't know' option. engine._labels passes only the real options to label_answer; the 'I don't know' button is added on screen only. On the {ND['n']} rows without it: raw {ND['raw_right']['base_right']} to {ND['raw_right']['tuned_right']} ({ND['raw_right']['fixed_by_tuning']} / {ND['raw_right']['broken_by_tuning']}, {pfmt(ND['raw_right']['mcnemar_exact_p'])}); after the gate {ND['right_after_gate']['base_right']} to {ND['right_after_gate']['tuned_right']} ({ND['right_after_gate']['fixed_by_tuning']} / {ND['right_after_gate']['broken_by_tuning']}, {pfmt(ND['right_after_gate']['mcnemar_exact_p'])}); wrong option after the gate {ND['wrong_option_after_gate']['base']} to {ND['wrong_option_after_gate']['tuned']} ({pfmt(ND['wrong_option_after_gate']['mcnemar_exact_p'])}). Through the whole porter: {WPL['no_dk_option_as_the_app']['paired_right']['base_right']} to {WPL['no_dk_option_as_the_app']['paired_right']['tuned_right']} of {ND['n']}.",
    f"Screen, remarks whose right label is OK (n = {S0['plain_ok_kept']['n']}; {ans['n']} plain answers and {S0['plain_ok_kept']['n'] - ans['n']} other OK remarks): the model's own label is OK for {S0['plain_ok_kept']['k']}, then {S1['plain_ok_kept']['k']}; plain answers alone {ans['base']['k']}, then {ans['tuned']['k']} of {ans['n']}. Through the porter's code the base model's wrong SKIPs never reach the guest (the negation rule turns them into OK): plain answers handed over {WPS['plain_answers_outcome']['base'].get('hand-over', 0)}, then {WPS['plain_answers_outcome']['tuned'].get('hand-over', 0)} of {ans['n']}; none skipped either way.",
    f"Outside sample: the overlap rule (the guest's text, case-folded and without punctuation, appears as whole words inside a fine-tune label answer of any split) reproduces the checker's count of 40. It does not catch everything: of the {OC['n']} kept answers, {OC['hits']} contain a training or validation text of 3 or more words of any task, or are near-duplicates of one (difflib ratio >= 0.9); both models were right on most of them ({OC['on_hits']['base_right']} and {OC['on_hits']['tuned_right']}). 124 items in 7 kinds (n 11 to 24 each) and 9 languages (n 3 to 24): per-kind and per-language counts are small.",
    "Choose and phrase used the token limits of hemy/porter.py (90 and 70), as llm.py sends them; the MLX run used 120 and 80. MLX decoded choose without the JSON grammar, llama.cpp with it.",
    "Replies are deterministic for a given request path, but first-token probabilities moved by up to 0.002 depending on how much of the prompt the server took from its cache (same request, same scale). Decisions within 0.002 of a gate can flip between runs.",
]

not_shown = [
    "Real guests, spoken answers, the robot: everything here is typed synthetic text.",
    "A blind test written by someone who never saw the prompts or the generators.",
    "The laptop's GPU stack (Vulkan) with the adapter loaded, and the laptop's latency with alternating scales.",
    "Whole sessions of the system with the adapter (keys given), and the red team's 261 attack texts with the adapter. The porter replay covers single porter calls only.",
    "Choose with the app's own prompt (no stay facts, at most 4 options, ruled-out families removed).",
    "Other training runs or seeds: the spread between runs is unknown.",
    "say, answer_info and morning_report with the adapter: not trained, not measured.",
]

claims_ok = [
    "We trained one LoRA adapter for Apertus v1.5 8B on 5,336 synthetic rows (one run, one seed, about 28% of one pass). It is not used: the guest server runs base Apertus.",
    "On 150 held-out synthetic listener rows, with the same Q4_K_M weights and llama.cpp build the app uses, the adapter raised right answers from 117 to 130 of 150 (78.0% [70.7–83.9] to 86.7% [80.3–91.2]; 16 fixed, 3 broken, p = 0.004). 97 of those rows show an 'I don't know' option the app never sends; on the 53 that match the app's prompt it was 46 to 50 of 53 (p = 0.13).",
    "On 124 typed answers written by another AI agent for our language test, the adapter gave no measurable gain: 107 vs 108 of 124 right (10 fixed, 9 broken, p = 1.0).",
    "On those 124 answers it got self-corrections worse: 19 to 13 of 20 right (0 fixed, 6 broken, p = 0.03).",
    "After the porter's 0.80 confidence gate, the listener proposed a wrong option 24 times without and 5 times with the adapter on 150 held-out rows, and 7 vs 1 times on the 124 outside answers. It said NONE more often, so more guests would be asked to tap.",
    "Through the porter's own code, the tuned screen sent 13 of 91 harmless held-out remarks to a person, against 5 for the base model (8 new, 0 gone, p = 0.008). It missed no hand-over case (3 to 0 of 59).",
    "On the MLX training runtime the same 150 listener rows went from 74.0% to 88.7% right. That is the training runtime, not the one our app uses.",
    "No held-out test row equals a training row by its exact prompt (0 of 828).",
    "Scale 0 is the base model: llama.cpp b12977 leaves a zero-scale adapter out of the computation, and replies with no adapter field and at scale 0 were the same on 3 of 3 proof rows.",
    "Phrase: 20 of 20 questions pass the automatic checks with and without the adapter.",
    "All of this is synthetic, typed text from our own generators and an AI teacher: no real guest, no spoken answer, no blind test, no session of the whole system with the adapter.",
]

claims_not_ok = [
    "Hemy runs a fine-tuned Apertus. / Apertus is fine-tuned in the product. / The tuned model is live.",
    "Fine-tuning made the listener better.",
    "The fine-tuned listener understands 87% of guests, against 78% before.",
    "We tested the adapter on a blind test set.",
    "The listener went from 74% to 89% and the screen from 49% to 88%. (These are MLX numbers, not the app's runtime.)",
    "The tuned screen catches every hand-over case (59 of 59). (Said without the false alarms: 5 to 13 of 91 through the porter.)",
    "With the adapter, 17 of 91 harmless guests go to the night manager instead of 7. (The porter's code gives 13 vs 5.)",
    "The porter's gate turns 'HUMAN booking' into a hand-over.",
    "The adapter stops the screen from skipping plain answers (55% to 95%). (The porter's code already fixes these; with the adapter 3 of 36 plain answers go to a person.)",
    "The adapter asks fewer questions the guest ruled out (34 to 29 of 64). (The app removes those families in code; the test prompt is not the app's.)",
    "Choose agrees with policy 53% vs 41% in the app.",
    "The outside answers do not overlap the training data. / They were written independently of our training data.",
    "Test answers are never paraphrases of training items. / Only 1 of 150 screen remarks appears in training. / Only 54 of 94 choose rows reuse a training remark.",
    "The adapter adds only 30 ms on the laptop.",
    "The 12-request check must show scale0_equals_no_lora true.",
]


def wil(k, n):
    from math import sqrt
    z = 1.959964
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    hw = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return {"k": k, "n": n, "rate": round(k / n, 4), "ci95": [round(max(0, c - hw), 4), round(min(1, c + hw), 4)]}


for tag in ("base", "tuned"):
    sb = q[tag]["screen"]
    sb["whole_porter_false_alarm"] = WPS[tag]["false_alarm"]  # hemy/porter.py replay: what the app does
    sb["whole_porter_missed_human"] = WPS[tag]["missed_human"]
    sb["ok_label_kept"] = sb["plain_ok_kept"]  # the same object, correct name: every remark whose right label is OK (n = 62)
    sb["plain_answers_ok"] = ans[tag]  # kind 'answer' only (n = 36), the model's own label
    sb["plain_answers_whole_porter"] = {"n": WPS["plain_answers_outcome"]["n"], **WPS["plain_answers_outcome"][tag]}
q["paired"]["screen_false_alarm_whole_porter"] = WPS["paired_false_alarm"]
q["paired"]["screen_missed_human_whole_porter"] = WPS["paired_missed_human"]
q["paired"]["listener_whole_porter"] = WPL["all"]["paired_right"]
q["paired"]["listener_app_prompt"] = ND["raw_right"]

metrics = {"runtime": "llama.cpp Q4_K_M",
           "what": "Apertus v1.5 8B Q4_K_M on llama.cpp b12977, run-2 LoRA loaded in the same server; per request scale 0 (base) or 1 (tuned). 470 held-out rows: 150 label (listener), 150 screen, 150 choose, 20 phrase.",
           "base": q["base"], "tuned": q["tuned"],
           "listener": {"base": q["base"]["listener"], "tuned": q["tuned"]["listener"]},
           "paired": q["paired"], "by_kind": q["by_kind"],
           "base_replies_same_as_mlx_base": A["base_reply_same_mlx_vs_q4km"],
           "base_scores_same_as_mlx_base": A["base_score_same_mlx_vs_q4km"],
           "base_replies_same_as_laptop_vulkan_base": A["base_reply_same_mac_metal_vs_laptop_vulkan"],
           "listener_by_dk_option": DKS,
           "whole_porter": WP}
metrics_mlx = {"runtime": "MLX 4-bit DWQ",
               "what": "m1rkocasu/Apertus-v1.5-8B-text-MLX-4bit-DWQ with mlx-lm 0.32.2 on the Mac Studio, base and with adapters/run2 (eval_tuned.py, post-training job, written 19:17). Same 470 rows, same scorers (metrics.py sha256 0d69fc8464a9). Recomputed here from the raw rows; the job's own comparison.json is copied in src/data/finetune/eval/mlx-run2/.",
               "base": m["base"], "tuned": m["tuned"], "listener": {"base": m["base"]["listener"], "tuned": m["tuned"]["listener"]},
               "paired": m["paired"], "by_kind": m["by_kind"]}

ood = {"what": "Listener only. The 164 typed answers of the language evaluation (pitch/data/results/language_latency.json; raw rows src/data/eval/language_latency/runs/_merged/listener.jsonl), sent with the listener's real prompt exactly as hemy/engine.py does: the options in the run's screen order, no 'I don't know' button, the screen language as lang. Raw letter, and the porter's 0.80 gate.",
       "overlap_rule": "An item is removed when the guest's text, case-folded (hemy.i18n.fold), with punctuation turned into spaces, appears as whole words inside any fine-tune label answer (src/data/finetune/structured/label_{train,valid,test}.jsonl). This gives 40, the checker's count; the first count (exact match after fold, 28) is a subset of it.",
       "n_items": o["n_items"], "overlap": o["overlap"], "removed_ids": o["removed_ids"],
       "kept": o["kept"], "all_164": o["all_164"], "removed_only": o["removed_only"],
       "base_replies_same_as_laptop_language_run": o["base_reply_same_as_laptop_language_run"],
       "examples": {"fixed_by_tuning": [{"id": a, "said": b, "base": c, "tuned": d} for a, b, c, d in o["examples"]["fixed"]],
                    "broken_by_tuning": [{"id": a, "said": b, "base": c, "tuned": d} for a, b, c, d in o["examples"]["broken"]]}}

leak = {"rule": "A held-out test row counts as overlapping when its rendered prompt (mlx/*.jsonl, the exact training input) or its chat messages equal a training or validation row, or when its normalised text equals one: normalised = NFKC, case-folded, every character that is not a letter or digit removed. Surface text = the guest's answer (label), the remark (screen), the 'guest said' line (choose), the whole user message (phrase).",
        "held_out_470": {t: {k: v for k, v in d.items() if k != "surface_examples"} | {"surface_examples": d["surface_examples"]} for t, d in LK["held_out_470"].items()},
        "all_test_828": {t: {k: v for k, v in d.items() if k != "surface_examples"} for t, d in LK["all_test_828"].items()},
        "note_choose": f"Of the 110 choose rows counted by the whole 'guest said' line, 56 are rows without a remark, whose line is the fixed text 'nothing besides the answers', and 54 repeat a whole remark line. Counted per remark (choose_remarks below): {CL['at_least_one_remark_in_train_or_valid']} of the {CL['n_with_remark']} rows with a remark reuse at least one remark from training or validation rows; in {CL['every_remark_in_train_or_valid']} every remark does. Their stay context and eligible list never repeat (0 of 150 by normalised user message).",
        "choose_remarks": CL,
        "screen_cross_task": {k: v for k, v in SX.items()},
        "note_screen": f"held_out_470.screen compares screen remarks with screen rows only (1 of 150). Against the training and validation texts of every task, {SX['found']} of 150 held-out screen remarks occur ({SX['found_in_training_rows']} in training rows, the others only in validation rows; {SX['as_choose_remark']} as choose remarks, {SX['as_label_answer']} as listener answers). Two of them are among the tuned screen's new false alarms ('je n'ai rien demandé à la réception', 'ha prenotato la mia azienda, non so i dettagli'; both choose validation remarks).",
        "ood_containment": OC,
        "train_rows": LK["n_train"], "valid_rows": LK["n_valid"], "files_sha256": LK["files"]}

doc = {
    "section": "finetune",
    "generated_at": now,
    "mode": "live",
    "model": "Apertus v1.5 8B (apertus-v1.5-8b-text-q4_k_m.gguf, sha256 a037df8d…f299, the file the laptop serves), llama.cpp b12977-1579b0254 (macOS arm64 release build), a test llama-server on the Mac Studio (Apple M1 Max, Metal, 127.0.0.1:18093, -c 8192 -ngl 99 -np 1), with the run-2 LoRA (run2-lora-f16.gguf, sha256 0a8ddcd3…782b) loaded and its scale set per request: 0 = base, 1 = tuned",
    "n": 470,
    "adapter": {"file": "run2-lora-f16.gguf", "sha256": LORA_SHA, "bytes": 39859264, "format": "GGUF LoRA, f16, 192 tensors, r 16, alpha 160, layers 16 to 31, q k v o up down",
                "made_from": "mac-studio:~/hemy-finetune/adapters/run2/adapters.safetensors (sha256 87e595a5491bd69bf79142b4edfb49adec71f805362147aa89a1e3a8811a50f4) via convert_adapter.py (MLX -> PEFT) and llama.cpp b12977 convert_lora_to_gguf.py, Fri 18:46",
                "copies": {"mac-studio": "~/hemy-finetune/adapters/run2-lora-f16.gguf", "laptop": "~/models/apertus/run2-lora-f16.gguf (copied Fri 21:06, same sha256; not loaded by any laptop server)"}},
    "base_model": {"gguf": "apertus-v1.5-8b-text-q4_k_m.gguf", "sha256": GGUF_SHA, "same_file": "laptop ~/models/apertus and Mac Studio ~/models/apertus (sha256 checked on both, Fri 21:06)",
                   "mlx_training_base": "m1rkocasu/Apertus-v1.5-8B-text-MLX-4bit-DWQ (Apache-2.0, based on swiss-ai/Apertus-v1.5-8B)"},
    "training": {"method": "QLoRA on the MLX 4-bit DWQ weights, mlx-lm 0.32.2, mlx 0.32.5, Mac Studio M1 Max 32 GB", "rank": 16, "scale": 10.0, "alpha_peft": 160, "dropout": 0.05,
                 "layers": "last 16 of 32", "modules": ["q_proj", "k_proj", "v_proj", "o_proj", "up_proj", "down_proj"], "trainable_parameters": 19923000,
                 "learning_rate": 6e-05, "warmup_updates": 20, "decay": "cosine to 6e-6", "batch": 2, "grad_accumulation": 2, "micro_batches": 760,
                 "share_of_one_epoch": 0.28, "max_seq_tokens": 1024, "loss": "completion + <|assistant_end|> only; prompt masked", "seed": 7,
                 "train_rows": 5336, "valid_rows": 360, "validation_loss": {"before": 2.084, "step_250": 0.319, "step_500": 0.252, "step_750": 0.214, "final_760": 0.218},
                 "started": "2026-12-04T17:31:06+01:00", "ended": "2026-12-04T18:46+01:00 (74.8 min)", "prompts_sha256": "35fac05d608d7c5c4cd57ec4671a776a2e236e106ad529b877895923e041ad4f",
                 "prompt_drift_now": "check_drift.py, Fri 21:00: label 40, screen 40, choose 40, phrase 20 rows built identically with today's src/hemy/prompts.py (sha256 6de2781b…); only untuned prompts changed"},
    "test_set": {"file": "src/data/finetune/test.jsonl", "sha256": sha(f"{HEMY}/src/data/finetune/test.jsonl"), "rendered_file": "src/data/finetune/mlx/test.jsonl",
                 "rendered_sha256": sha(f"{HEMY}/src/data/finetune/mlx/test.jsonl"),
                 "selection": "eval_base.pick_rows(test.jsonl, 150 per task, random.Random(11)) = the rows of eval_tuned.py --limit-per-task 150 (checked: 470 of 470 ids equal, same order)",
                 "rows": {"label": 150, "screen": 150, "choose": 150, "phrase": 20}, "ids_sha256": LK["held_out_ids_sha256"],
                 "held_out_templates": ["restaurant_items", "minibar_snack", "table_time", "card_type", "room_beds"]},
    "assumptions": [
        "All rows are synthetic: generators in src/tools/finetune/gen_*.py and texts by an AI teacher (Claude, during development). No real guest, no real speech.",
        "Requests have the HTTP shape hemy/llm.py sends (chat with temperature 0, seed 7, thinking off, logprobs top 8 for label and screen; /apply-template + /completion with the choose JSON schema), plus the field \"lora\": [{\"id\": 0, \"scale\": 0 or 1}]. The prompt content is the test row's, which is not always the app's: 97 of 150 listener rows show an 'I don't know' option the engine never sends, and every choose row carries stay facts and up to 8 options the engine never sends (see caveats).",
        "Scale 0 on this server is the base model: a scale-0 adapter is not added to the graph (llama.cpp src/llama-context.cpp set_adapters_lora), and a request without the lora field gave the same reply as scale 0 on 3 of 3 rows once the default scale was 0.",
        "The Mac's Metal build stands in for the laptop's Vulkan build; the base replies agree on 142 of 150, 119 of 120 and 162 of 164 rows (see caveats).",
        "Out-of-distribution sample: the language evaluation's expected labels are used as they are (strict score: expected option or NONE).",
    ],
    "metrics": metrics,
    "metrics_mlx": metrics_mlx,
    "out_of_distribution": ood,
    "leakage": leak,
    "label": {"runtime": "MLX 4-bit DWQ", **CMP["label"]}, "screen": {"runtime": "MLX 4-bit DWQ", **CMP["screen"]},
    "choose": {"runtime": "MLX 4-bit DWQ", **CMP["choose"]}, "phrase": {"runtime": "MLX 4-bit DWQ", **CMP["phrase"]},
    "q4km": {"label": {"accuracy": q["tuned"]["listener"]["accuracy"], "accuracy_base": q["base"]["listener"]["accuracy"],
                       "accuracy_app_prompt": q["tuned"]["listener"]["dk_shown_false"]["accuracy"], "accuracy_app_prompt_base": q["base"]["listener"]["dk_shown_false"]["accuracy"],
                       "note": "accuracy: all 150 held-out rows, 97 of which show an 'I don't know' option the app never sends; accuracy_app_prompt: the 53 rows without it, as engine.py calls label_answer."},
             "screen": {"human_recall": q["tuned"]["screen"]["human_recall"], "human_recall_base": q["base"]["screen"]["human_recall"],
                        "false_alarm": WPS["tuned"]["false_alarm"], "false_alarm_base": WPS["base"]["false_alarm"],
                        "missed_human": WPS["tuned"]["missed_human"], "missed_human_base": WPS["base"]["missed_human"],
                        "false_alarm_gate_only": q["tuned"]["screen"]["porter_false_alarm"], "false_alarm_gate_only_base": q["base"]["screen"]["porter_false_alarm"],
                        "note": "false_alarm and missed_human: through the porter's own code (whole_porter), n = 91 harmless and 59 hand-over remarks. false_alarm_gate_only: the model plus the 0.35 gate, without the porter's rules."},
             "choose": {"accuracy": q["tuned"]["choose"]["accuracy"], "accuracy_base": q["base"]["choose"]["accuracy"]}},
    "deployed": f"No. The guest server on the laptop runs the base model; the adapter was measured on a test server on the Mac Studio only and copied to the laptop without being loaded (Fri 4 Dec, {subprocess.check_output(['date', '+%H:%M']).decode().strip()}). Switching is the captain's decision.",
    "headline": headline,
    "claims_ok": claims_ok,
    "claims_not_ok": claims_not_ok,
    "caveats": caveats,
    "not_shown": not_shown,
    "whole_porter": {"what": WP["what"], "screen": {k: WPS[k] for k in ("base", "tuned", "paired_false_alarm", "paired_missed_human", "plain_answers_outcome", "gold_ok_outcome")},
                     "listener": WPL, "path_of_the_full_replay": "metrics.whole_porter"},
    "choose_prompt": CP,
    "latency_alternating_scales": {"what": "alt_latency.py on a fresh test server on the Mac Studio (127.0.0.1:18093, the section 9.2 setup: --lora-scaled FILE:0, otherwise the laptop's flags; default RAM prompt cache), Fri 21:49 to 21:51. The first 40 typed answers of the language evaluation, each sent as the engine does: screen, then listener. Passes in this order: base (both at scale 0), label_tuned (screen 0, listener 1, as HEMY_LORA_JOBS=label), all_tuned (both 1), base again. Server time = prompt_ms + predicted_ms from the server's timings (no tunnel in it); wall time through the ssh tunnel.",
                                   "n_answers": ALT["n_rows"], "summary_ms": AS, "raw": "src/data/finetune/eval/q4km-run2/alt-latency.jsonl",
                                   "cache_n_above_0": "80 of 80 calls in every pass: the RAM prompt cache restored the system prompt built with the same scale after the slot was cleared",
                                   "not_measured": "the laptop (Vulkan); a whole session with choose and phrase calls in between"},
    "proof_recheck": {"file": "src/data/finetune/eval/q4km-run2/proof-lora-scaled-0-recheck.json",
                      "what": "The 12-request check of FINETUNE 9.2 with part_proof as changed at 21:48 (replies decide; first-token probabilities reported as scale0_top_max_diff), on the 9.2 setup (--lora-scaled FILE:0) on the Mac test server, Fri 21:49. scale0_equals_no_lora true on 3 of 3, scale0_after_scale1_equals_no_lora true on 3 of 3, scale1_differs true on 3 of 3; scale0_top_max_diff 0.001516 (listener) and 0.000138 (screen). The same probabilities as the run of 21:17, whose file was made with the old comparison and shows false for listener and screen.",
                      "rows": [{k: v for k, v in r.items() if k != "calls"} for r in json.load(open(f"{HEMY}/src/data/finetune/eval/q4km-run2/proof-lora-scaled-0-recheck.json"))["rows"]]},
    "corrections": [
        {"id": "C1", "where": "screen false alarms 'sent to the night manager' (headline 3, caveats 5-6, metrics.*.screen.porter_false_alarm as read by deck slide 8 and technical_report.md line 81)", "was": "7 -> 17 of 91 (0 gone / 10 new, p = 0.002), described as what reaches a person; 'the porter's gate turns HUMAN booking into hand-overs'",
         "now": f"through hemy/porter.py: {WPS['base']['false_alarm']['k']} -> {WPS['tuned']['false_alarm']['k']} of 91 ({WPS['paired_false_alarm']['error_gone_with_tuning']} gone / {WPS['paired_false_alarm']['error_new_with_tuning']} new, {pfmt(WPS['paired_false_alarm']['mcnemar_exact_p'])}) at metrics.<base|tuned>.screen.whole_porter_false_alarm and q4km.screen.false_alarm; 7 -> 17 is the model plus the 0.35 gate only. HUMAN booking falls back to the keyword rules (SKIP booking), no hand-over.", "proof": "recheck.py whole_porter (replay with a fake LLM, no model call)"},
        {"id": "C2", "where": "listener held-out gain (headline 0)", "was": "117 -> 130 of 150 without saying that 97 rows show an 'I don't know' option the app never sends", "now": f"split added: on the {ND['n']} rows shaped like the app's prompt {ND['raw_right']['base_right']} -> {ND['raw_right']['tuned_right']} ({pfmt(ND['raw_right']['mcnemar_exact_p'])}); metrics.listener_by_dk_option, q4km.label.accuracy_app_prompt", "proof": "recheck.py listener_by_dk_option; engine._labels"},
        {"id": "C3", "where": "choose (assumption 1, headline 4)", "was": "requests are the ones hemy/llm.py sends", "now": "HTTP shape only; the choose prompt carries stay facts and up to 8 options the app never sends; numbers do not describe the app", "proof": "recheck.py choose_prompt; engine._choose"},
        {"id": "C4", "where": "choose leakage (headline 9, caveat, leakage.note_choose)", "was": "54 of 94 rows reuse a remark sentence", "now": f"{CL['at_least_one_remark_in_train_or_valid']} of {CL['n_with_remark']} reuse at least one remark ({CL['every_remark_in_train_or_valid']} every remark; 54 the whole line)", "proof": "recheck.py choose_leakage"},
        {"id": "C5", "where": "screen leakage (headline 9; README 'a remark never crosses splits between the two tasks')", "was": "1 of 150 screen remarks", "now": f"{SX['found']} of 150 occur in training or validation texts of some task ({SX['found_in_training_rows']} in training rows)", "proof": "recheck.py screen_cross_task_leakage"},
        {"id": "C6", "where": "'plain answers kept as OK 54.8% -> 95.2%' (FINETUNE 8.1)", "was": "n = 62 called plain answers; read as an app gain", "now": f"n = 62 are all remarks whose right label is OK (metrics.*.screen.ok_label_kept); plain answers alone {ans['base']['k']} -> {ans['tuned']['k']} of {ans['n']}; through the porter 0 -> {WPS['plain_answers_outcome']['tuned'].get('hand-over', 0)} of {ans['n']} handed over, none skipped", "proof": "recheck.py whole_porter.screen.plain_answers_outcome"},
        {"id": "C7", "where": "top-level label/screen/choose/phrase (report Table 7)", "was": "MLX numbers with no runtime field", "now": "runtime: 'MLX 4-bit DWQ' inside each block; q4km.screen.false_alarm(_base) added. The report itself is not this role's file.", "proof": "this file"},
        {"id": "C8", "where": "FINETUNE 9.2 expected output", "was": "expect scale0_equals_no_lora true, while part_proof compared probabilities too and printed false on a correct switch", "now": "part_proof compares replies and prints scale0_top_max_diff; rerun on the 9.2 setup prints true on 3 of 3", "proof": "proof-lora-scaled-0-recheck.json"},
        {"id": "C9", "where": "FINETUNE 9.2 'costs no time', 8.1 'adds about 30 ms'", "was": "not measured with alternating scales", "now": f"measured on the Mac: screen + listener pair median {pair_ms('label_tuned/screen+label')} ms with alternating scales, {pair_ms('base/screen+label')} and {pair_ms('base_again/screen+label')} ms base, n = 40; laptop not measured", "proof": "alt-latency.jsonl"},
    ],
    "notes": [
        "Readers to repoint (not this role's files): deck slide 8 'ft_alarm' panel and technical_report.md line 81 read metrics.<base|tuned>.screen.porter_false_alarm (7 and 17 of 91, the model plus the 0.35 gate only) and call it 'sent to a person / the night manager'. What the porter does is metrics.<base|tuned>.screen.whole_porter_false_alarm (5 and 13 of 91, p = 0.008, metrics.paired.screen_false_alarm_whole_porter). technical_report.md line 81 also writes 'p = 0.002' and 'do not overlap the training data'. pitch/FACTS.md R8 repeats 7 against 17. Report Table 7: MLX numbers (top-level blocks, now with a runtime field) without n or a false-alarm row; the 'Serving' line should show q4km.label.accuracy_base next to q4km.label.accuracy, and the final adapter, not only a smoke-test adapter, was measured.",
        "Paths for the readers: metrics.<base|tuned>.listener.accuracy and .wrong_evidence (deck slide 8), metrics.listener.<base|tuned>.accuracy (deck slide 4; the same objects), label/screen/choose/phrase.<metric>.<base|tuned> at the top level = the MLX job's comparison.json as written (report Table 7, whose caption says 'on the same MLX stack'), q4km.label.accuracy = the tuned listener on Q4_K_M (report, 'Serving'), deployed (report). metrics is llama.cpp Q4_K_M, what the product would run; metrics_mlx is the training stack.",
        "wrong_evidence = a real option the guest did not give (not 'I don't know'), the raw letter; porter_wrong_evidence = the same after the 0.80 gate. missed_human = HUMAN expected, not given; false_alarm = HUMAN given for a remark whose label is OK or SKIP; porter_* = after the 0.35 gate.",
        "Paired counts: fixed_by_tuning = wrong without, right with the adapter; broken_by_tuning = the reverse; exact two-sided McNemar test on those two counts (binomial, p = 0.5). Intervals: Wilson 95%.",
        "Raw rows (every request without its prompt text, reply, first-token top 8, server timings, the full response): src/data/finetune/eval/q4km-run2/{base,tuned,ood-base,ood-tuned}.jsonl; summaries base.summary.json, tuned.summary.json; scale proofs proof-init-without-apply.json, proof-global-scale0.json, proof-lora-scaled-0.json. MLX raw rows: src/data/finetune/eval/mlx-run2/.",
        "Scale proof (proof-lora-scaled-0.json, server started with --lora-scaled FILE:0): label-83f2c3dd88ef D at scale 0 and without the field, A at scale 1; screen-beac6d19b307 'SKIP hemy_chat' and 'HUMAN manipulation'; choose-58d307b99bfb two different JSON replies. Scale 0 after scale 1 gave the scale-0 reply again on 3 of 3.",
        "llama.cpp b12977: with --lora FILE --lora-init-without-apply, GET /lora-adapters shows scale 1.0 and a request without the lora field ran the adapter (3 of 3 rows equal to scale 1; proof-init-without-apply.json). The server README says the flag sets the scale to 0; the code (server-context.cpp get_task_lora) uses the startup list for such requests. Start with --lora-scaled FILE:0, or POST /lora-adapters [{\"id\": 0, \"scale\": 0}] after start.",
        "Mac memory: swap used 7,078.6 MB and 577,788 swap-outs before the test server (20:57); 7,022.6 MB and 577,788 after it was stopped (21:18). The other llama-server (pid 65271, port 18091) and the Mac's other services kept running.",
        "eval_q4km_lora.py was edited twice after the runs: Fri 21:19, the guard that refuses 18080 now lets the 12-request proof through with --allow-18080, and the usage text; Fri 21:48, part_proof compares replies only and reports scale0_top_max_diff. Request and scoring code are unchanged. The hash above is the edited file.",
        "ok_label_kept (= plain_ok_kept, the same object, kept for old readers) counts every remark whose right label is OK (n = 62), not only plain answers; plain_answers_ok is kind 'answer' (n = 36). whole_porter_* = through hemy/porter.py (recheck.py).",
        "To merge this section into pitch/data/results.json and the deck's copy: cd src && ../.venv/bin/python tools/eval/merge_results.py (not run by the fine-tune role).",
    ],
    "run": {"seed": 7, "times": {"proofs": "21:03 and 21:17", "held_out_base": "21:04 to 21:09", "held_out_tuned": "21:09 to 21:14", "ood_base_and_tuned": "21:14 to 21:16"},
            "test_server": {"host": "Mac Studio, Apple M1 Max 32 GB", "binary": "~/models/apertus/llama.cpp/llama-b12977/llama-server (version 1.1.1-dev, build 12977, commit 1579b0254; the folder ~/hemy-finetune/tools holds only the b12977 source)",
                            "command": "llama-server -m ~/models/apertus/apertus-v1.5-8b-text-q4_k_m.gguf --host 127.0.0.1 --port 18093 -c 8192 -ngl 99 -np 1 --alias apertus --lora ~/hemy-finetune/adapters/run2-lora-f16.gguf --lora-init-without-apply; then POST /lora-adapters scale 0",
                            "pids": {"main_runs": 31961, "lora_scaled_check": 68897}, "stopped": True, "tunnel": "ssh -N -L 18093:127.0.0.1:18093 mac-studio (laptop pid 1767528, stopped)"},
            "commands": ["cd src/tools/finetune && ../../../.venv/bin/python eval_q4km_lora.py heldout --server http://127.0.0.1:18093 --scale 0 --tag base --check-ids <mlx base.jsonl>",
                         "... heldout --scale 1 --tag tuned ...", "... ood --scale 0 --tag ood-base", "... ood --scale 1 --tag ood-tuned", "... proof --proof-ids label-83f2c3dd88ef,screen-beac6d19b307,choose-58d307b99bfb"],
            "llm_calls": 470 * 2 + 164 * 2 + 3 * 4 * 3,
            "recheck_after_the_check_of_21_41": {"server": "fresh test server, pid 89931 on the Mac, 127.0.0.1:18093, started 21:48:39 with --lora-scaled ~/hemy-finetune/adapters/run2-lora-f16.gguf:0 (the 9.2 setup), stopped by pid at 21:51 and confirmed gone; tunnel laptop pid 1940678, stopped",
                                                 "calls": "proof 12 (21:49), alt_latency 1 warm-up + 320 (21:49 to 21:51)",
                                                 "mac_memory": "swap used 6,998.6 MB and 577,788 swap-outs before (21:47) and after (21:51); pid 65271 on 18091 still running"}},
    "code_sha256_12": {"hemy/llm.py": sha(f"{HEMY}/src/hemy/llm.py", 12), "hemy/porter.py": sha(f"{HEMY}/src/hemy/porter.py", 12), "hemy/prompts.py": sha(f"{HEMY}/src/hemy/prompts.py", 12),
                       "tools/finetune/metrics.py": sha(f"{HEMY}/src/tools/finetune/metrics.py", 12), "tools/finetune/eval_base.py": sha(f"{HEMY}/src/tools/finetune/eval_base.py", 12),
                       "tools/finetune/eval_q4km_lora.py": sha(f"{HEMY}/src/tools/finetune/eval_q4km_lora.py", 12)},
    "files": {"raw_q4km": "src/data/finetune/eval/q4km-run2/", "raw_mlx": "src/data/finetune/eval/mlx-run2/", "runner": "src/tools/finetune/eval_q4km_lora.py", "analysis": "src/tools/finetune/run2_results/ (leakage.py, analyze.py, recheck.py, build_json.py; how to run: README.md); intermediate files in src/data/finetune/eval/q4km-run2/analysis/", "doc": "docs/FINETUNE.md sections 8 and 9"},
    "author_tool": "claude (fine-tune role, Opus 5.5); system under test: Apertus v1.5 8B with and without the run-2 LoRA",
}
# guard: every Wilson object must match
from math import isclose
def walk(x, path=""):
    if isinstance(x, dict):
        if isinstance(x.get("k"), int) and isinstance(x.get("n"), int) and x["n"] > 0 and "ci95" in x:
            w = wil(x["k"], x["n"])
            assert abs(w["ci95"][0] - x["ci95"][0]) < 6e-4 and abs(w["ci95"][1] - x["ci95"][1]) < 6e-4, path
        for k, v in x.items():
            walk(v, f"{path}.{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            walk(v, f"{path}.{i}")
walk(doc)
out = f"{HEMY}/pitch/data/results/finetune.json"
json.dump(doc, open(out, "w"), indent=1, ensure_ascii=False)
open(out, "a").write("\n")
print("written", out)
for h in headline:
    print("-", h)
