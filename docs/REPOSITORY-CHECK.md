# Repository check (Sat 5 Dec 2026, 08:31 to 08:42)

This is an independent check of what the first commit of the working tree would push. A different agent
prepared the repository; this one did not. Nothing in the repository was changed except this file. On purpose,
this file names no person and holds no secret value.

Scratch copy of the would-be clone: `/tmp/claude-1000/s/965696757333/scratchpad/repo/check/clone`
(the tracked files plus `git ls-files --others --exclude-standard`, copied with rsync at 08:32. The tree was
unchanged at 08:40.)

## Verdict

The code runs from the clone, the tests pass and no key or token is in the files. However, the repository
must not be pushed yet:
1. **Critical:** real people's names are still in files that would be pushed (C1, C2).
2. **High:** two of the template's own submission requirements are not met (H1, H2).
3. **High:** `technical_report.md`, the file the template asks jurors to read, shows raw placeholders (H3).

## Findings

### Critical

- **C1. Jurors' names.** `pitch/FACTS.md` lines 568, 824, 831-837 list the main jury with full names, titles
  and employers. `pitch/STORY.md` lines 228, 339, 419, 466, 521, 564, 600 tie surnames to pitch tactics ("…
  (what is never asked)"). The preparer found them and left them in. Fix: replace the names with roles (for
  example "external juror, FHNW") in both files. If that is not possible in time, add the two paths to `.gitignore`;
  nothing reads them at run time (the report and the decks only cite them).
- **C2. The captain's first name** is in `design/CHARACTER-SPEC.md:5`, `docs/CONTRACT.md:311,340,341` and
  `docs/night/scripts/night-pass-restart.js:27`. It also appears as the Mac home folder `/Users/<first name>/`
  in 11 files: `docs/core-task/FINETUNE-READER.md`, `docs/core-task/bench/ft/TRAIN-LOG.md`,
  `docs/core-task/bench/ft/studio/serve_18093.sh`, and 8 JSON files under `src/data/finetune/` (`check/fairness.out.json`,
  `eval/q4km-run2/analysis/recheck.json`, `base.summary.json`, `tuned.summary.json`, the four `proof-*.json`).
  The captain's GitHub account will probably show his name anyway, so he decides. If the name must go: in prose
  write "the captain"; in paths write `~/`.

### High

- **H1. The template requires a report PDF in the root**, named `TeamName_Report.pdf` (template README,
  "Technical Report (pdf)"). There is none: the PDF is at `docs/report/technical_report.pdf`. Fix: after the last
  report build, copy it to `SPARK_Report.pdf` in the root (`*.pdf` is not ignored).
- **H2. The template requires the demo link** in a "**Demo:**" field at the top of `technical_report.md`
  (template README, "Demo video (URL)"). The current header has no Demo line. Fix: add
  `- **Demo:** <video URL>` once the film is uploaded. The report agent owns this file.
- **H3. `technical_report.md` is template source, not readable text.** A juror who opens it on GitHub sees
  `{{results:…}}`, `{{if P=A}}` and `${P}` in place of numbers. The bound, readable file is
  `technical_report.bound.md`, but nothing points a juror to it. Fix (the report agent or the lead decides):
  commit the bound text as `technical_report.md` and keep the source under another name. Or at least put
  one line under the title: "Numbers are filled in by build_pdf.sh; the readable text is
  technical_report.bound.md / the PDF".

### Medium

- **M1. The template's history names a real person.** The 5 commits from the event's template are kept by the
  four commands. Three of them carry the name and work e-mail address of the challenge partner's juror (the two
  others are a GitHub noreply address). This data is already public in the event's template repository, but it
  goes against "no real person's name or e-mail in the repository". Option: on GitHub, create the repository
  with "Use this template", which squashes the history into one commit by the creator, then
  `git fetch origin && git reset --soft origin/main` and commit on top of it. That rewrites our local branch
  only, and it is the captain's call.
- **M2. `docs/report/07-models.md` (Fri 20:55) contradicts the README, which links to it.** It lists Whisper
  and Silero under "Built or benchmarked, not in the app". It says "No result of the voice models is quoted in
  the technical report". Its choose-input table says "No party size, no nights" with a note that this changed in
  the evening. The README says Whisper and Silero are "in the product", and both running servers have
  `HEMY_VOICE_ANSWERS` on. The report agent should update it, or the README should stop linking to it.
- **M3. The README never names the two error rates the challenge scores** (false keys and wrongly refused or
  handed-over genuine guests). It only says "Evaluation, all numbers: docs/EVAL.md". Add one sentence with no
  number, for example: "Both error rates, each as k of n with a 95% interval: `docs/EVAL.md`, 'The short version'
  points 1-4, and report section 4".
- **M4. "What leaves the building: Nothing" is true of the product, not of the public test copy.** The README
  links that copy (`deploy/try-worker/`, "a test aid"). It is reached through Cloudflare, and at 08:36 its server
  (port 8200) had `LLM_BASE_URL` set to the SSH tunnel to the team's second machine (port 18091). The real
  server (8000) uses the local llama-server on 18080, which matches the README. Add half a sentence so that no
  juror finds this out alone: "the public test copy of the event ran through Cloudflare, with the model on the
  team's second machine".
- **M5. The alone-vs-code recount differs in one value.** `merge_results.py --check` printed
  `alone_vs_code … recount 15/16 the same`. The evaluation owner should say which value differs, or fix it.
- **M6. An attacker's map.** The repository holds the red team's corpus and attack scripts, and
  `src/data/eval/editor/editorial.json` "findings" (the known ways to get a key). It also names the live test
  address (`hemy.vexeralabs.com`, `deploy/try-worker/`, `docs/night/TRY.md`, `docs/RUNBOOK.md`). That is fine for
  an honest evaluation. Push after the test with people ends (11:30), or take the public copy down after the
  event. The Worker's feedback endpoint (`/try/feedback`) takes unauthenticated writes with no rate limit: anyone
  can fill the KV store.

### Low

- **L1.** `check_simulation.py recompute` and `recheck` fail in the clone with `FileNotFoundError:
  src/data/eval/simulation/ten_thousand_nights.csv`, because that file is left out on purpose.
  `docs/REPOSITORY.md` says so and gives the command that makes it again (`simulate.py --seed 1`, about 10 minutes).
  This is the only command found that failed for want of an excluded file.
- **L2.** Older or draft PDFs that a juror could open by mistake: `docs/report/friday/technical_report.pdf`,
  `docs/report/setting-B/technical_report.pdf`, `pitch/hemy-pitch-draft.pdf`,
  `pitch/shots/stage/placeholder-deck-print-check.pdf`. The README points to the right files, but a one-line note
  or exclusion would help.
- **L3.** The README says "The server binds 127.0.0.1 only". `run.sh` binds elsewhere with `HOST=…
  HEMY_ALLOW_PUBLIC=1`. Say "by default".
- **L4.** In an environment made only from `src/requirements.txt`, all of `tests/test_voice.py` is skipped
  (numpy is missing), not only the tests that need audio or Whisper. The README's sentence on skips is slightly
  off for a fresh clone; the result (no failure) holds.
- **L5.** `deploy/try-worker/wrangler.jsonc` and `docs/night/TRY.md` hold the KV namespace id and the VPC
  service id. These are identifiers, not credentials; the account id stays out (`.wrangler/` is ignored).
- **L6.** The home user handle appears in absolute paths in about 210 files (logs, RUN.json, results). It is a
  handle, not a name.
- **L7.** The 70 guide voice mp3s are the cloud voice service output, published under the repository's Apache-2.0. Check that
  the cloud voice service plan used allows this (a free plan needs attribution).

## What was checked, and how

1. **Clone.** 1,697 files, 192 MiB (201 MB). Largest: `pitch/video/hemy-film.mp4` 17.3 MB, then
   `src/data/finetune/train.jsonl` and `src/data/finetune/mlx/train.jsonl` at 11 MB each. No file is over 20 MB.
   Nothing from `state/` or `.venv/`. No stray file `-`.
2. **Leak scan.**
   - Secret values: 16 distinct values were read inside one script from the 9 secret files under `state/`
     (both API keys, the board token, both staff tokens, the tunnel token and its three decoded fields, the staff
     links). The script searched all 1,697 files byte for byte, including binaries. There were **0 hits** for
     any key, token or tunnel field. The only hits were the event gateway's host name (public, named by the
     organisers), the public test domain, the cloud voice service API host, and a link-file fragment that is the
     project's folder name.
   - Key shapes: no matches, apart from test tokens made of words and `process.env` references. This covered
     sk_/sk-, hf_, ghp_, AKIA, AIza, xox, private-key blocks, JWTs, Bearer, `?key=`/`?t=`/`token=` in URLs, and
     key/token/secret/password followed by 20 or more characters. Mixed-case strings of 36 or more characters
     were only `chatcmpl-…` ids and a base64-encoded red-team attack.
   - E-mail addresses: only `example.org` and the commit line's `users.noreply.github.com`.
   - Phone numbers: only `+41 61 555 01 23` and the test variant `…01 32`. They are judged invented: the
     number is the fictional hotel's, it uses the 555 film convention, and it is a constant in `config.py`.
   - Guests: all 48 stays in `src/hotel/pms.json` have `source: synthetic` and `participant: null`. Names come
     from `gen_hotel.py`'s FIRST/LAST lists, and e-mail addresses are masked `example.*`.
   - PDF metadata: no author, only Chromium. No name in PDF text or in any image or audio file.
3. **Does it stand alone?**
   - `pytest`, with the README's command, in the clone: 620 passed and 11 skipped (3 live model, 7 voice, 1 live).
   - With every installed package outside `src/requirements.txt` blocked (this stands in for a fresh venv): 576
     passed, 5 skipped, 0 failed.
   - The README's replay command, on port 8088 with scratch data and state and staff login off: `/`, `/staff`,
     `/desk`, `/door/101`, `/audience`, `/privacy`, `/api/health` and the guided deck answered 200, and every
     asset they link answered 200. One lost-key session ran to an outcome. The trial server was then stopped.
   - Checks: `merge_results.py --check` passed (0 Wilson differences, 81 headlines, 0 missing).
     `check_redteam.py recompute`, `check_alone_vs_code.py verify` and `sat_headline.py --self-check` also passed.
     `build_pdf.sh` built the report in the clone: 6 pages, 14 "pending" keys (the test with people, not counted
     yet).
4. **README against the code.**
   - These match the code: Apertus's jobs and what it is given; scores and the decision in code; the
     "Was this you?" notice (on by default); two sessions per room per night; the pause after 3 failed sessions.
   - These match too: the model ids, revisions, file name and size (5,059,027,136 bytes); the licences; Whisper,
     Silero and Piper; no external URL in any page or in the backend.
   - Every path it names exists. The film is 119.5 s long; the deck has 10 pages and the report 6.
   - Wording found nowhere as an overclaim. Open points: M2, M3, M4 and L3.
5. **ZIP tool.**
   - An 11-page deck: refused, exit 3. A 7-page report: refused, exit 3. Both over the limit: both refusals
     printed. Not a PDF, or a missing file: exit 2.
   - The default run made a ZIP holding exactly `SPARK-hemy-deck.pdf` and `SPARK-hemy-technical-report.pdf`.
6. **The four commands** (`docs/REPOSITORY-NOTES.md`).
   - They work on this repository: branch `main`, the only remote is `template`, so `remote add origin` does
     not clash. There are no hooks, no commit signing and no LFS. Credentials for github.com go through `gh`.
   - The commit message has no attribution line. `-c user.name/user.email` keeps the machine's personal
     identity out of the commit.
   - `git add -A` also stages this file and `technical_report.bound.md`.
   - Push size was not measured again.
