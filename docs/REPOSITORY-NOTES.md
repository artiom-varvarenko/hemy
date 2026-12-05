# Repository preparation: notes

Job "repository": make hemy/ ready so that four commands commit and push a repository a juror can clone,
read and run. No commit, push, `git add` or change to the remotes was made by this job.

## The four commands (for the captain)

**Replaced after the check (Sat 08:48); the version below is the one to use.** The template's README says
"Create your repo from this template (**Use this template**)". So, on GitHub first: open the event's template
repository, **Use this template**, owner your account, **Public**. GitHub makes one commit, "Initial commit",
by you. Then, from `~/projects/hack-apertus-basel/hemy`, after the last agent has written its files (report,
film, deck):

```bash
pitch/tools/make_submission_zip.sh
git remote add origin <URL of the new repository> && git fetch origin && git reset --soft origin/main
git add -A && git -c user.name="Team SPARK" -c user.email="team-spark@users.noreply.github.com" commit \
  -m "Hemy: a hotel robot checks a locked-out guest at night, with Apertus" \
  -m "Backend, robot screen and staff pages (src/), evaluation and results (src/data, pitch/data, docs/EVAL.md), technical report, decks and film. What was left out of the repository and how to make it again: docs/REPOSITORY.md."
git push -u origin main
```

1. Makes the ZIP for the upload (`submission/`, not committed) and copies the report to `SPARK_Report.pdf`
   in the root, as the template asks. It refuses a deck over 10 pages or a report over 6 (exit 3): then stop.
2. Puts our branch on top of GitHub's one commit. `reset --soft` changes no file; it drops the template's
   five local commits from what is pushed (three of them carry a juror's name and e-mail address).
3. Commits every file that `.gitignore` lets through, under the team's name.
4. Pushes. A normal push, no `--force`.

If the repository was made empty instead (no template): `git fetch` finds nothing and the `reset` fails. Then
run command 2 without `&& git fetch origin && git reset --soft origin/main`; the push then carries the
template's five commits, juror's name included.

- **Identity.** The `-c user.name/user.email` in the commit line keep the name and e-mail of this machine's
  git configuration out of the public history (it holds a personal name and a school address). Drop them
  if you want your own name on the commit.
- **Size of the push:** about 82 MiB (measured at 08:29 by packing a copy of the files a commit would take:
  1,694 files, 201 MB before compression; largest file the film, 17.3 MB; no file over 50 MB). Over the
  event Wi-Fi, expect a few minutes.
- `git add -A` also stages the deletion of `src/.gitkeep` and every file other agents changed until then.
  `git status --short | wc -l` before it shows how many paths go in.

### Check on the website after the push

1. The repository is **public** (open the URL in a private window).
2. The README shows on the front page, with its tables and code blocks.
3. `pitch/video/hemy-film.mp4` opens (GitHub shows "View raw"), and `docs/report/technical_report.pdf`
   and `src/web/guide/print/hemy-guided-deck.pdf` render.
4. No `state/` folder, no `.env` file, no `submission/` folder in the file list.
5. The history has two commits: GitHub's "Initial commit" by you, then "Hemy: ..." by Team SPARK (or the
   name you chose). `SPARK_Report.pdf` is in the root.

## The ZIP

```bash
pitch/tools/make_submission_zip.sh            # deck and report at their default paths
```

Writes `submission/SPARK-hemy-submission.zip` with exactly two files, `SPARK-hemy-deck.pdf` and
`SPARK-hemy-technical-report.pdf`, and (since 08:45) copies the report to `SPARK_Report.pdf` in the root,
which is committed (`NO_ROOT_COPY=1` skips the copy); refuses a deck over 10 pages or a report over 6 (exit 3). Defaults:
`src/web/guide/print/hemy-guided-deck.pdf` and `docs/report/technical_report.pdf` (written by
`src/tools/report/build_pdf.sh`). Other files: give them as the two arguments. Run it again after the last
report or deck build; it prints both files' times.

## Log

- 08:15 started. With the .gitignore of Friday 17:59 a commit would take 12,443 untracked files, 607 MB
  (src/data 317 MB, pitch/video 66 MB, design/character 61 MB, design/shots 51 MB, pitch/shots 46 MB,
  docs/core-task 25 MB). Largest files: two 17 MB films, 15 MB simulation CSVs (several copies), 14.5 MB
  rendered fine-tune rows, 4 MB sqlite WAL files in tmp-redteam working copies. A stray 24-byte file named `-`
  in the root was gone by 08:19 (not read; now ignored anyway).
- 08:21 .gitignore rewritten with a comment per rule. Left out: working copies (`src/data/**/tmp-*`, also
  nested under `src/data/eval/sat/`), the 8 "ten thousand nights" CSVs (112 MB, byte-identical on re-run),
  the film's drafts, checks and voice cache, kiosk and concept screenshots, the first deck's review rounds,
  rendered fine-tune rows, the Worker's `.wrangler` cache, five notes that name jurors. In: the guided
  deck's 70 synthetic voice files (exception to `*.mp3`; 56 are in the current manifest, 14 are older
  takes, 6.7 MB). Every exclusion was checked against readers in src/tools, src/tests, pitch/tools and the
  decks; the list with commands is in `docs/REPOSITORY.md`.
- 08:21 leak scan: by value (7 distinct values read from 9 secret files under state/): 0 hits. By shape:
  8 `personas.json` files (a JSON key whose value is a lowercase identifier, not a secret) and
  `src/tests/test_hardening.py` line 80 (a deliberately wrong test key made of words). E-mail addresses:
  only `example.org`. Phone numbers: only the invented night number +41 61 555 01 23 and one variant in
  `src/tests/test_porter.py` (a test of a wrong number). Judged invented: it is the night number of the invented hotel
  throughout code and texts and follows the film convention 555 01 23; whether the number is assigned was
  not checked. Guests, bookings and their data are generated by `src/tools/gen_hotel.py`; names such as
  the guest in the film are invented.
- 08:22 `pitch/tools/make_submission_zip.sh` written and run: deck 10 pages, report 6 pages, ZIP 1.2 MB with
  two files. A 32-page PDF as report was refused (exit 3); a missing file gives exit 2.
- 08:23 to 08:27 trial on port 8087 from a scratch copy of exactly the files a commit would take (staff
  login off, replay mode, scratch data and state): `/api/health` ok, kiosk, privacy, door, desk, staff and
  both decks answer 200; one lost-key session ran from start to an outcome. pytest on the same copy:
  620 passed, 11 skipped (3 live-model tests, 7 voice tests that need audio or Whisper, 1 live test).
  `sat_headline.py --self-check` ok; `bind_results.py --list` gives the same pending keys as on the real
  tree. Trial server stopped.
- 08:28 README.md (jury), docs/REPOSITORY.md (map, left out), .gitattributes, one-paragraph READMEs in
  src/data/eval, src/data/eval-fri-evening, src/tools/eval, docs/night, deploy/try-worker.
- 08:29 final scans on the 1,694 files: no secret by value or shape; names: see the list for the lead in
  the job's result (kept out of this file so that no name lands in the repository).
- 08:29 push size measured: about 82 MiB.
- 08:30 done. Index, remotes and stash untouched (0 staged paths, remotes as before). Open for the lead
  and the captain: names left in files that are not this job's (list in the job's result), the commit
  identity, the film's file name if the narrator cut is chosen (one line in `.gitignore`), and re-running
  `pitch/tools/make_submission_zip.sh` after the last report and deck builds.

## After the check (Sat 5 Dec 2026, 08:43 to 08:50)

Job "repository fix": every finding of `docs/REPOSITORY-CHECK.md` reproduced, fixed where the file is this
job's, described for the lead where it is not. No commit, push, `git add`, stash, clean or change to the
remotes in this repository; no file deleted. This section names no person and holds no secret value.

### Fixed here

- **C1, jurors' names.** Reproduced: of the 1,694 paths a commit would take, only `pitch/FACTS.md` and
  `pitch/STORY.md` held them. Nothing reads either at run time (only code comments of the stage deck and
  `docs/report/08-references.md` cite them), so both are now in `.gitignore`, with the reason.
- **H1, report PDF in the root.** `pitch/tools/make_submission_zip.sh` now also copies the report to
  `SPARK_Report.pdf` in the root (byte-compared after the copy). It is command 1 of the four, so the copy is
  always the last build.
- **M1, the template's history.** The four commands now follow the template ("Use this template", then
  `git fetch` and `git reset --soft origin/main`): the push carries GitHub's one commit and ours, not the five
  local template commits that name a juror. The earlier text (an empty repository) went against the
  template's own rule.
- **M3, the two error rates:** a short README section points to `docs/EVAL.md` points 1 to 4 and report
  section 4. **M4:** the README now says that the public test copy ran through Cloudflare with Apertus on the
  team's second machine (seen at 08:46: the server on 8200 uses the SSH tunnel on 18091; the real one on 8000
  uses the local llama-server on 18080). **L1, L3, L4:** README sentences on `ten_thousand_nights.csv`,
  "127.0.0.1 by default" and the skipped voice tests in an environment from `src/requirements.txt` only.
- **H3, in part:** the README's report row now says which file is readable text (`technical_report.bound.md`)
  and which is the source. **M2, in part:** the README links `07-models.md` only for section 7.1 (Apertus,
  correct) and names report Table 3 for the full list.
- **L2, in part:** `pitch/hemy-pitch-draft.pdf` (first deck, Fri 21:44) and
  `pitch/shots/stage/placeholder-deck-print-check.pdf` are now in `.gitignore`; `docs/REPOSITORY.md` lists both.

### Found, not fixed (for the lead)

- **M5.** The one differing value: `alone_vs_code`, latency of Apertus alone, judge call, median ms (n=86):
  the recount says 1604.0 (`statistics.median`, the mean of the two middle values), the section states 1600
  (the upper middle value). Neither the report nor `docs/EVAL.md` quotes it; only the merged `results.json`
  files carry it.
- The rest are in files this job may not write; the exact changes are in the job's result for the lead: the
  captain's first name in 6 text files and 8 JSON files (two of them pinned by
  `docs/report/sources/finetune-run2/SHA256SUMS`, so those should stay), the Demo line and a reading note in
  `technical_report.md`, section 7.2 of `docs/report/07-models.md`, the old report PDFs in `docs/report/friday/`
  and `docs/report/setting-B/`, and `pitch/README.md` and `pitch/SCRIPT.md`, which still call
  `hemy-pitch-draft.pdf` the submission file. For the guide agent: 14 of the 70 voice mp3s are older takes
  not in `manifest.json` (6.7 MB).

### The check's steps 1 to 3, again (08:45 to 08:48)

1. **Copy.** A clone of this repository with exactly the files a commit would take, then the four commands
   run in it against a local stand-in for a template-made GitHub repository (one "Initial commit"), then a
   fresh clone of that, as a juror gets it: **1,694 files, 200.1 MB; the pushed repository packs to 82 MB.**
   Two commits: "Initial commit" and Team SPARK's. Largest file `pitch/video/hemy-film.mp4` 17.3 MB, then the
   two fine-tune `train.jsonl` at 11 MB; no file over 20 MB. Nothing from `state/`, `.venv/` or `submission/`;
   `SPARK_Report.pdf` is in the root and equals `docs/report/technical_report.pdf`. The only `*.env` file is
   `deploy/try-worker/tools/try.settings.env` (HEMY_* switches only).
2. **Leak scan.** By value: 9 distinct values read inside the script from the 9 secret files under `state/`
   (including the nested `state/try/settings.env` and the tunnel token's decoded fields), searched byte for
   byte in all 1,694 files: **0 hits**. By shape: one hit, `src/tests/test_hardening.py:80`, the test's wrong
   key `wrong-token-0000`. E-mail addresses: only `example.org` and `users.noreply.github.com`. Phone numbers:
   only the invented hotel's `+41 61 555 01 23` (also written without spaces) and the test variant `…01 32`.
   Jurors' names: none left. Two kinds of real names remain, judged acceptable but listed for the captain:
   the model id of a public Hugging Face repository in the report's model chain (provenance of the 4-bit
   build), and a Bern parliamentarian named in the reference transcript of one public speech-corpus clip
   (6 manifest files; the text is the clip's reference for the word error rate). PDF metadata of the root
   report: no author.
3. **Tests in the copy.** The README's pytest command in the juror's clone: **620 passed, 11 skipped** in
   46 s; `hemy` was imported from the clone, and the clone was clean afterwards. The ZIP tool in the clone:
   default run made the ZIP with the two PDFs and the root copy; a 32-page report was refused with exit 3 and
   left the root copy as it was. The replay server was not started again (the test with people runs on this
   laptop until 11:30; the check ran it between 08:32 and 08:42).

### The four commands (final)

See "The four commands" at the top of this file: Use this template on GitHub (public), then
`pitch/tools/make_submission_zip.sh`; `git remote add origin <URL> && git fetch origin && git reset --soft origin/main`;
`git add -A && git -c user.name=... commit ...`; `git push -u origin main`.

### Left for the captain

- Push after 11:30 (the test with people), since the repository maps the known ways to a key and the public
  test copy's address, and take the public copy down after the event (its `/try/feedback` takes
  unauthenticated writes).
- Whether his first name may stay (his GitHub account will show his name anyway).
- The two real names judged acceptable above; the cloud voice service plan's terms for the 70 published voice files.
- The Demo URL, once the film is uploaded, in `technical_report.md`.
