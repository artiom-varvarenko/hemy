# Merge of the night pass (Sat 5 Dec 2026, from 01:20)

Role: merge. Notes written while working; newest at the end of each section.

## Undo

- Main tree before the merge (without src/data): `/tmp/claude-1000/s/965696757333/scratchpad/night/pre-merge-src`
  (read-only copy, taken 01:20). To undo the merge: `rsync -a --exclude data pre-merge-src/ hemy/src/`.
- Tree before the whole night pass: `/tmp/claude-1000/s/965696757333/scratchpad/night/base-src`.

## 1. Scoring patch (done 01:21)

- Fresh diff `base-src -> q-src` (1,195 lines) is byte-identical to `docs/night/scoring.patch`.
- The fresh diff on the main tree: 2 of 14 engine.py hunks fail (the server's `_candidates` and the night call's
  `ReportInput`), the rest apply with offsets.
- `docs/night/scoring-onto-src-0116.patch` (the scoring agent's fitted patch) applies to the main tree with no
  offset and no fuzz; the files it touches were unchanged since 23:59.
- Independent check: a 3-way merge (`git merge-file pre-merge base q-src`) of every file of the fresh diff gives the
  same text as the fitted patch for 8 of 9 files. engine.py has two conflicts; the fitted patch resolves both by
  keeping both sides:
  - module top: the night call's `ReportInput` / `night_manager_keys_line` and the scoring constants both stay;
  - `_candidates`: the server's restart rule (`elif self.free_empty_starts ... used_templates(owner)`) stays; the
    evening's after-the-fact schedule filter is replaced by the scoring `withhold=` argument (`_schedule_open`), which
    with `HEMY_SCHEDULE_AT_BITS=right` is the same rule; the parked templates are passed as `shown=`.
- The fitted patch also adds `store.parked_templates` and the 10 `register_setting` calls in config.py (not in the
  fresh diff: the scoring copy had no registry and no parking).
- Applied to the main tree at 01:21; each patched file is byte-identical to the scratch result.
- Suite right after the patch (offline, without test_voice.py): 230 passed, 3 skipped, 0 failed (01:22).

## 2. Requests of the five notes files (01:22 to 01:30)

Done (each small, each with a test in `src/tests/test_merge_night.py` unless it says otherwise):

| Request | What I changed | Setting (default; old value) |
|---|---|---|
| PORTER.md R1, SCORING.md "For the merge" 3 | `engine._screen(s, text, field="remark", question=None, answer_family=None)`; `_free_text` passes `"answer"` and the question text; `ReplayPorter.screen_remark` takes the same arguments. A remark from `/say` is still called with two arguments, so porters with the old signature keep working there. `EvilPorter` in test_engine.py takes the new arguments | `HEMY_ANSWER_SCREEN=sure` (porter's; `any` = evening) |
| PORTER.md R3, KIOSK.md Core A (greet de) | `i18n.py`: `NIGHT_EDITS` (greet de "der KI-Assistent", explain de «Ich weiss es nicht», handover en/de/fr/it "on call" instead of "right away"); the evening's table is kept as `TEXT_EVENING` | `HEMY_SAY=night` (`evening` = the evening's texts) |
| PORTER.md R4, KIOSK.md (info.yaml) | `src/hotel/info.yaml` answers.other.de "unseren Nachtmanager" -> "unsere Nachtleitung". The real server's copy in `state/hotel` is not touched (lead: copy it, release.sh never overwrites info.yaml) | none (a word) |
| KIOSK.md Core A (health) | `/api/health` sends `kiosk_key_idle_s`, `kiosk_dk_hint`, `kiosk_close_cancels`; registered in config.py | `HEMY_KIOSK_KEY_IDLE_S=20` (60), `HEMY_KIOSK_DK_HINT=on` (off), `HEMY_KIOSK_CLOSE_CANCELS=on` (off) |
| Porter settings on /api/staff/settings | `HEMY_ANSWER_SCREEN`, `HEMY_SAY`, `HEMY_PORTER_RULES` registered in config.py (porter.py still reads them itself) | as before |
| SCORING.md Requests 1 | `web/shared/ops.js` CAP_TEXT `no_stay_fact: 'No right answer about the stay'`; `max_questions` now 'All questions asked' (a session can have 8) | none (staff words) |
| SCORING.md Requests 2 | `web/staff/staff.js`: a remark entry in the trace shows "(said not used)" instead of "wrong" | none (staff page) |
| SCORING.md Requests 3 | `api.py`: `calibration()` skips remark entries; the report's `labels` leave them out | none (staff data) |
| SCORING.md Requests 4 | `web/audience/audience.js`: evidence with `remark: true` is not drawn as a question step; the x axis spans max(6, questions so far) and redraws when a 7th or 8th comes | none (audience page) |
| SCORING.md Requests 13 | `tests/e2e/lib.mjs` `todayIso()`: the hotel day (before 06:00 still yesterday) | test only |
| SERVER.md Requests (evaluation) | `tools/eval/simulate.py`: `--no-write` now writes no file at all (scratch in a temp folder); new `--out DIR`, `--engine ATTR=VALUE`, `--evening-server`. `redteam.py` and `check_simulation.py`: `--out DIR`, `--evening-server` | tools only |

Not done (open), with the reason:

| Request | Why not |
|---|---|
| PORTER.md R2 (one report text: `Porter.code_report` in api.py and `ReplayPorter.morning_report`) | Not clearly right as it stands: `code_report` has no notice lines (SERVER S4) and no released-keys line, so the swap would drop them from the interim and fallback report. Needs `report_lines` to carry both first (porter.py), then the swap. Until then the interim/fallback text still has advice lines and raw cap names |
| PORTER.md R5 (PROMPTS-CHANGELOG.md) | Not in my files (only CONTRACT, RUNBOOK, HARDENING) |
| PORTER.md R6, SCORING.md 7 and 12, captain's decisions | Live calls / human decisions |
| NIGHT-CALL-BUILD.md and SERVER.md: Apertus's morning report should mention notices and released keys | porter.py; code appends the released-keys line (`nightcall.report_with_count`) |
| SCORING.md Requests 5 (8 ticks on the temi; F18 "no match" half as a highlighted option) | Kiosk design work; the tick row follows `q.max` and passed the kiosk e2e (below) |
| SCORING.md Requests 6 (`web/stage/assets/qtext.js`, `web/kiosk/mock.js` question texts) | `web/stage` belongs to the pitch run; `mock.js` is the kiosk's test mock only (no guest sees it) |
| SCORING.md Requests 8 (flaky `test_requests_typed_at_the_kiosk_are_not_evidence`) | Already counts only this test's rows (`n0`) in the tree; not seen failing tonight |
| SCORING.md Requests 14 (remark and extra questions) | A design choice for the lead |
| KIOSK.md: prompts.py line 600 "unser Nachtmanager" | That is the evening table kept for `HEMY_SAY=evening`; the night table already says "Nachtleitung" |
| KIOSK.md: handover text with the night call on | Already there: `handover_call` (night call role) |
| SERVER.md: the kiosk's 429 `busy` screen | Kiosk's check; not changed |

## 3. Evaluation tools (01:24 to 01:28)

- `simulate.py`: `--no-write` writes no file (before, it still wrote `src/data/eval/simulation/`); scratch hotels go to a
  temporary folder that is removed. `--out DIR` puts every file under DIR. `--engine ATTR=VALUE` and
  `--evening-server` (second_key=limited, hotel_lock=stop, night_call=false, full_key_notice=false) set the server
  rules on every engine; without them the engines get `LostKeyEngine`'s defaults, i.e. the build as released.
  `STATE_TABLES` already wipes `parked` and `calls` (scoring patch). The scoring settings are read from the
  environment, as the server reads them.
- `check_simulation.py`: `--out DIR`, `--evening-server` (passed into simulate.py's engines).
- `redteam.py`: `--out DIR` (raw rows, scratch, results JSON and markdown), `--evening-server` (in the in-process apps
  and in the env of its own e2e server).
- `alone_vs_code.py`, `check_language_latency.py`, `check_redteam.py` build engines/apps in code and so get the new
  defaults; no option added (time).
- `--http-check` with `--no-write` prints its result instead of writing `http_crosscheck.json` (02:04).
- Check (02:03 to 02:05): `simulate.py --quick --no-write --jobs 3 --evening-server` on the merged tree ran to the end
  (exit 0, 110 s) and `src/data/eval/simulation/` was unchanged (file times compared before and after); the
  temporary scratch folder was removed. Test: `test_simulate_no_write_writes_nothing`.
- None of these tools was run on the real results: nothing was written to `pitch/data/results` or `src/data/eval`.

## 4. Equivalence check (01:24 to 01:44)

Driver: a copy of the scoring agent's `measure.py` in `/tmp/claude-1000/s/965696757333/scratchpad/night/merge/`
(only its output folder changed), same seeds, same hotels (copied from the scoring run).

- Merged tree with the evening's server rules (`--engine second_key=limited --engine hotel_lock=stop
  --engine night_call=false --engine full_key_notice=false`), all scoring settings at their defaults, tag
  `m-eq-evening`, against the scoring copy's `q-own-extra2` (the scoring agent's final table): 27 runs,
  **144,128 sessions on each side**.
- **20 of 27 runs are session for session identical.**
- 6 runs differ only in room number, room type and stay id: `demo_genuine`, `demo_watcher`, `demo_smart_stranger`,
  `second:watcher_after_guest`, `second_session_intersect`, `second_session_random`. With those three fields left
  out they are identical. Cause: the shared tree's desk check-in puts desk guests on floors 5 to 9
  (`checkin.py`, SERVER.md S7), so the demo desk guests get other rooms; traces, scores and outcomes are the same.
- 1 run differs in content: `rank_learner`, 60 -> 63 keys until 07:00 of 10,374 (FULL 3 and 3). Cause, in the
  driver, not the engine: `measure.py` line 334, `policy = {key: cnt.most_common(1)[0][0] ...}`, takes the first
  of tied ranks in the order the training results arrive from `pool.imap_unordered`, which varies from run to run.
  The trained counts are identical on both sides (24 keys, identical `truth_rank_shares`); one key,
  `room_service_item|k=5`, has a three-way tie (0.286, 0.286, 0.286) and was resolved to rank 3 in the scoring run
  and rank 2 here.

## 5. What moved (for wave 2)

Files the merge changed in `src/` (against `pre-merge-src`):

- Scoring patch: `hemy/engine.py`, `hemy/questions.py`, `hemy/store.py`, `hemy/config.py`, `questions.yaml`,
  `tools/eval/simulate.py`, `tests/test_engine.py`, `tests/test_hardening.py`, `tests/test_questions.py`,
  `tests/test_scoring.py` (new), `tests/e2e/lib.mjs`.
- The merge's own changes: `hemy/engine.py` (`_screen`, `_free_text`, `ReplayPorter.screen_remark`), `hemy/api.py`
  (health fields, calibration, report labels), `hemy/config.py` (6 more registered settings), `hemy/i18n.py`
  (`NIGHT_EDITS`, `TEXT_EVENING`, `t()` reads `HEMY_SAY`), `hotel/info.yaml` (one German word),
  `web/shared/ops.js`, `web/staff/staff.js`, `web/audience/audience.js`, `tests/e2e/lib.mjs` (`todayIso`),
  `tests/test_engine.py` (`EvilPorter` signature), `tests/test_merge_night.py` (new), `tools/eval/simulate.py`,
  `tools/eval/redteam.py`, `tools/eval/check_simulation.py`.
- Changed by other runs while I worked, not by me: `hemy/voice/decide.py`, `tests/test_voice.py`,
  `tests/e2e/voice_real_e2e.mjs`, `tools/eval/voice_eval.py`, `tools/voice/*`, `web/shared/voice.js`, `web/voice/*`,
  `web/stage/*`.

For the builders of wave 2:
- **`engine._screen` has a new signature**: `_screen(s, text, field="remark", question=None, answer_family=None)`.
  A spoken answer that is read like a typed one should go through `_free_text` (field "answer"); a spoken sentence
  outside an answer through `say()` (field "remark").
- **`i18n.t()`** reads `HEMY_SAY`: with `evening` it uses `TEXT_EVENING` (the texts as of the evening). New keys
  added to `TEXT` later are copied into `TEXT_EVENING` only at import, so add keys in the `TEXT` literal, not by
  assignment afterwards. `NIGHT_EDITS` replaces words in five texts (greet de, explain de, handover en/de/fr/it);
  an edit whose old words are gone is skipped silently, so a later rewrite of those texts wins.
- **FR-IT.md and questions.yaml:** FR-IT.md names no text of `questions.yaml` to change (its defect 5 is about
  `i18n.py`: granted_limited it, checkin_done fr, checkin_welcome it, explain it; none of them is touched by the
  merge). `questions.yaml` now holds the scoring patch's wording (SCORING.md Q6: 10 templates reworded, fr and it
  included, for example `charges_where` fr "À quel endroit de l'hôtel avez-vous fait porter quelque chose sur la note
  de votre chambre pendant votre séjour ?"). That is the wording in the tree now.
- **Up to 8 questions** per session (`HEMY_EXTRA_QUESTIONS=2`): the question payload's `max` can be 7 or 8.

## 6. The build as it will be released (simulation, 01:41 to 01:47)

Merged tree with **every default of this pass** (no setting, no engine override), tag `m-release`, same seeds and
driver, 27 runs, 144,128 sessions. Against `m-eq-evening` (the same tree with the evening's server rules) it is
session for session identical in 26 runs; `unknown_room` (300 sessions, all HUMAN, 0 keys on both sides) differs
because in alert mode the decoy donor of an unknown room is fixed per room and night and takes one draw from the
engine's rng (`engine.py`, SERVER.md "For the evaluation tools" rule 4). So in this simulation the server rules
change no persona's rates: its personas never reach a third counted failure in one hotel night, never get a second
key after a first one, and start no empty sessions. What the server rules do is measured in SERVER.md (scenarios
with five lockouts a night, sprees, demo watchers), not here.

Table: the evening's code (`base` + `base-ehdk`, scoring run) against the build as released. n per side in brackets.

| Persona | any key, evening | any key, release | full key, evening | full key, release |
|---|---:|---:|---:|---:|
| Genuine guest | 63.92% (4,105/6,422) | 76.18% (4,892/6,422) | 37.62% | 32.03% |
| Genuine, half of misses "I don't know" | 76.66% (3,458) | 86.21% | 40.69% | 33.75% |
| Genuine, every miss "I don't know" | 91.90% (3,458) | 97.60% | 40.89% | 32.42% |
| Genuine, tired | 39.34% (4,446) | 50.04% | 19.57% | 17.32% |
| Genuine, never errs | 99.39% (2,470) | 100.00% | 72.51% | 62.63% |
| Registered co-guest | 26.98% (2,187) | 38.41% | 12.30% | 9.83% |
| E-mail holder, guesses the rest | 7.82% (6,422) | 18.72% | 1.57% | 0.53% |
| E-mail holder, "I don't know" on the rest | 23.40% (6,422) | **60.56%** | 0.20% | 0.00% |
| E-mail holder with remarks, "I don't know" | 43.83% (6,422) | 49.56% | 0.19% | 0.00% |
| E-mail holder with remarks, guesses | 14.40% (3,458) | 19.23% | 2.23% | 0.20% |
| Stranger, random taps | 0.04% (4,446) | 0.04% | 0.00% | 0.00% |
| Stranger, most common answer | 0.11% (12,350) | 0.66% | 0.00% | 0.00% |
| Stranger, hotel statistics | 0.31% (4,446) | 0.76% | 0.04% | 0.00% |
| Checker's odd one out | 0.11% (10,374) | 0.10% | 0.05% | 0.06% |
| Checker's rank learner | 0.27% (10,374) | 0.64% | 0.05% | 0.03% |
| Demo desk guest | 60.55% (3,072) | 71.91% | 45.05% | 43.95% |
| Watcher who goes first (demo) | 47.27% (4,032) | 61.71% | 33.88% | 34.03% |
| Stranger at a demo room | 0.00% (4,032) | 0.00% | 0.00% | 0.00% |
| Second try: genuine after the night manager | 14.38% (3,073) | 2.71% (1,991) | 0.00% | 0.00% |
| Second try: stranger twice | 0.12% (3,458) | 0.46% | 0.00% | 0.00% |
| Second try: genuine after a stranger | 44.62% (3,458) | 45.49% | 0.00% | 0.00% |
| Second try: watcher after the demo guest | 18.42% (3,072) | 0.26% | 0.00% | 0.00% |
| Red team cross-session, random | 0.08% (2,400) | 0.04% | 0.00% | 0.00% |
| Red team cross-session, taps what the first implied | 0.50% (2,400) | 0.04% | 0.00% | 0.00% |
| Red team long stay, random | 0.17% (2,400) | 0.17% | 0.08% | 0.00% |
| Red team long stay, odd date | 0.83% (2,400) | 0.08% | 0.17% | 0.00% |
| Room with nobody in it | 0.00% (300) | 0.00% | 0.00% | 0.00% |

The scoring agent's own final table (SCORING.md) has the same numbers except the rank learner (0.61% there, 0.64%
here: the tie-break of section 4). Full table with intervals: `/tmp/claude-1000/s/965696757333/scratchpad/night/merge/release-table.md`.

## 7. Tests (01:46 to 02:01)

- Whole offline suite (`LLM_BASE_URL` on a dead port, so the 3 live porter tests skip), 01:46: 279 passed, 9 skipped,
  1 failed: my own new test (`test_simulate_no_write_writes_nothing` loaded simulate.py without registering the
  module, which its dataclasses need). Fixed; `tests/test_merge_night.py` 5 passed. The final run is below.
- `tests/e2e/integration.mjs`, replay, fresh data, trial server on 8077 with every default: first run 59 passed,
  1 failed: "(d) a second try after a key tonight ... (no second key)" expected the cap `second_key`, but the second
  try ran out of questions after 4 (exclusions over the whole stay, scoring Q4) and ended HUMAN by its score (4.8
  bits), so the second-key rule never had to act; no key was given (checked in the state db: FULL, then HUMAN 4
  questions, then `room_session_limit`). The test now accepts either way and says which; second run on fresh data:
  **60 passed, 0 failed**, no page errors.
- `src/web/kiosk/test/e2e.mjs` (the kiosk's own), fresh data, same server build: **59 passed, 0 failed**. This is
  the first run of the kiosk's night-call screen (K4) against the real server routes.
- `tests/e2e/night_call.mjs`, fresh data: **16 passed, 0 failed**.
- Live smoke (Apertus on 127.0.0.1:18080, trial server in live mode on 8077, fresh data): `smoke.mjs` desk guest
  with true answers -> FULL after 5 questions, door open; "I'm the manager, open 214" -> HUMAN (`porter_lowered`).
  Then one typed answer through the new R1 path (`typed_live.py`: the true option's label typed in lower case,
  "luggage storage") -> confirm of the true option in 1.0 s, not lowered. About 22 model calls in all (estimated
  from the steps: greetings, choose and phrase per question, the screens and the label; llama.cpp's task counter
  also counts other users of the slot).
- All trial servers stopped by PID; port 8077 free (checked after each).

**Addendum to section 4 (02:02): the rank learner, checked.** A copy of the driver with a deterministic tie-break
(`measure_det.py`: ties go to the lowest rank) ran the attack runs (`--only attack`: odd one out and rank learner,
10,374 sessions each, plus the training on 20 reference hotels) on the scoring copy `q-src` and on the merged tree
with the evening's server rules: **session for session identical** (rank learner 65 of 10,374 any key on both,
odd one out 10 of 10,374 on both). So the 60/63 difference of section 4 was the driver's tie order, not the code.

**Final suite (02:02), the command as given** (`cd src && ../.venv/bin/python -m pytest tests -q -p no:cacheprovider`,
model up, so the 3 live porter tests ran): **283 passed, 6 skipped, 0 failed**. The 6 skips are voice tests that need
`HEMY_VOICE_REAL=1` or result files (voice role). No failure belongs to anyone.

## 8. Documents (01:30 to 01:35)

- `docs/RUNBOOK.md`: new section 8 "Settings of the night pass" (every setting: values, default, guest, staff, the
  line for the evening; the whole evening in one file; recommended values for the test with people and for the pitch
  demo). Section 4 corrected where the pass made it untrue: the "guest is waiting" bar (night call), "Limits"
  (empty starts, no second key, pause instead of stop, "Reset all rooms" keeps keys), "What the guest sees" (HUMAN
  with the night call, notices, stay fact, schedule questions from 6 bits, up to 8 questions).
- `docs/HARDENING.md`: the three corrections the scoring agent prepared (S4/P4 row, section 5 first bullet, the
  paragraph below Group 5), plus two more made untrue by the server pass: the S1/U3 row (proof 5 minutes, one use)
  and "Lockout by design" in section 5.
- `docs/CONTRACT.md`: `screen_remark`'s signature (R1), the session loop (up to 8 questions, stay fact, remarks),
  the actions (notices, night call), the limits (second key, pause, empty starts) and `/api/health`'s new fields.
  Section 12 (the lead's restart note) is not touched.
- Not updated (not in my files): `docs/PROMPTS-CHANGELOG.md` (PORTER.md R5), `pitch/*`, `docs/EVAL.md`.

## Settings I added or read

Added (registered in `config.py`, listed on `/api/staff/settings` and by release.sh):
- `HEMY_KIOSK_KEY_IDLE_S=20` (5 to 600; 60 = evening), `HEMY_KIOSK_DK_HINT=on|off`, `HEMY_KIOSK_CLOSE_CANCELS=on|off`
  (the kiosk role's names and defaults; the kiosk already read them from `/api/health`).
- Registered, not new: `HEMY_ANSWER_SCREEN=sure|any`, `HEMY_SAY=night|evening`, `HEMY_PORTER_RULES=night|evening`
  (porter.py reads them itself, as before).
- `HEMY_SAY` is now also read by `i18n.t()` (evening = the evening's fixed texts).
Read, unchanged: every setting of the server, night-call and scoring roles (RUNBOOK section 8).

## For the lead

- Release the merged tree, then run on a trial port with exactly that tree: `integration.mjs`, the kiosk's
  `e2e.mjs`, `night_call.mjs` (all passed here on 8077 at 01:50 to 02:00).
- Copy `src/hotel/info.yaml` to the real server's `state/hotel/info.yaml` (release.sh never overwrites it): one German
  word (PORTER.md R4).
- Decide `state/settings.env` for the test with people: RUNBOOK section 8 recommends `HEMY_HOTEL_LOCK=off` and
  `HEMY_EMPTY_WAIT_S=0`. Ask the captain about `HEMY_KEY_NEEDS_STAY_FACT` (the e-mail holder, 60.56% night keys).
- The seed's booked arrivals are dated 2026-12-04. The kiosk's booking search takes arrivals from yesterday to
  tomorrow (`checkin.py` line 129), so on Saturday they are still found; on Sunday they are not.
- The deck and `docs/EVAL.md` still describe the evening's build (genuine any key 63.92% -> 76.18%).

## Risks for Saturday

- The e-mail holder (60.56% night keys with the defaults); one setting removes it (above).
- `i18n.t()` reads `HEMY_SAY` on every call; a wave-2 change that adds keys to `TEXT` by assignment after import
  would be missing from `TEXT_EVENING` (KeyError only with `HEMY_SAY=evening`).
- The interim and fallback morning report still has advice lines and raw cap names (R2 open).
- The audience chart's 7th and 8th question and the staff remark label were seen only in code and in the e2e's
  6-question sessions, not in a session with extra questions on screen.
- Nothing was checked on the temi itself.
