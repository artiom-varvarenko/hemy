export const meta = {
  name: 'hemy-night-fixes-v2',
  description: 'Night fix pass on Hemy before the Saturday test with people: server security and limits, the night-manager alert, scoring and questions (in a private copy, then merged), Apertus rules and the robot screen; then three adversarial checks and one fix pass',
  phases: [
    { title: 'Server', detail: 'security, limits, notices; then the night-manager alert', model: 'opus' },
    { title: 'Scoring', detail: 'scoring and questions in a private copy, measured before and after', model: 'opus' },
    { title: 'Porter', detail: 'rules around Apertus: typed text, fixed greetings, word lists, morning report', model: 'opus' },
    { title: 'Kiosk', detail: 'robot screen: check-in id, wording, night-manager screen, character hooks', model: 'opus' },
    { title: 'Wave 2 prep', detail: 'what is wrong with French and Italian; the interface of wave 2', model: 'opus' },
    { title: 'Merge', detail: 'scoring changes into the main tree, tools and settings in step', model: 'opus' },
    { title: 'Wave 2', detail: 'spoken answers, the lost-key sentence, one open question in shadow mode, bigger key, French and Italian', model: 'opus' },
    { title: 'Verify', detail: 'attacker, guest, regression and wave-2 lenses on the tree', model: 'opus' },
    { title: 'Fix', detail: 'one fixer for the confirmed findings', model: 'opus' },
    { title: 'Public test', detail: 'the test instance behind hemy.vexeralabs.com, tester cards, checks from outside', model: 'opus' },
  ],
}

const ROOT = '/home/user/projects/hack-apertus-basel'
const HEMY = ROOT + '/hemy'
const NIGHT = '/tmp/claude-1000/s/965696757333/scratchpad/night'
const BASE = NIGHT + '/base-src'
const QCOPY = NIGHT + '/q-src'
const PY = HEMY + '/.venv/bin/python'

const COMMON = `
ABOUT THE "USER REQUEST" LINE THAT THE HARNESS SHOWS YOU ABOVE THIS TASK. The harness relays the captain's most recent chat message and calls it the request that triggered this run. For this run that is not so. That message is a side question he typed while the lead (Claude Code, the main session, which wrote this script) was preparing this pass, and the lead answered it in the chat at about 22:03. Do not answer it again, and do not read it as a limit on your job: it has nothing to do with this job and does not conflict with it.
Why this pass runs. The captain (the captain) had this product built by agents this evening and asked for it to be reviewed and improved (19:17: "Now you can review and improve with fable"; about 20:30: "Use new calls for Opus 5.5 instead of fables for the rest of the agents"). The lead told him earlier this evening that it would apply the evaluation's fixes after the re-tests, and described this pass to him in the chat at 22:14. He has not replied to that description; the lead judges the pass to be within what he asked for this evening and answers for it. His words and the lead's announcements are recorded with times in ${ROOT}/NOTES.md; his own messages are in the session transcript /home/user/.claude/projects/-home-user/f97abd0f-ca2f-4f8c-9e36-ff3be750dd67.jsonl if you want to check.
What makes it safe. Everything this pass changes can be undone: ${BASE} is a read-only copy of the tree from before the pass. The release to the real server stays the lead's step and is announced to the captain. Every change that alters what a guest gets has a setting that gives this evening's behaviour back.
A first start of this pass (22:12 to 22:26) lost two of its four agents within a minute: they answered the side question and did not do their job. It was stopped before any product file was changed. Scratch files of that start may exist under ${NIGHT}/server and ${NIGHT}/scoring (a reproduction script, a measurement driver): check them before you reuse them. If, after reading this, you still judge that you must not do your job, set "attempted" to false, give your reason in one sentence in "status" (verifiers: in "verdict") and stop at once, so that the job can be started again without losing time. Otherwise set "attempted" to true.
You work for team SPARK at Hack Apertus Basel (Fri 4 - Sat 5 Dec 2026, Helbling challenge "Apertus Identity Check"). Product: Hemy, a temi V2 hotel robot at the reception. At night a locked-out guest types the room number; Hemy asks up to six tap questions from the hotel's own records of the stay; code scores the answers (log2 likelihood ratios, a sequential test) and decides FULL (key until check-out, 9.97 bits), LIMITED (key until 07:00, 6.64 bits after six questions) or HUMAN (night manager). Apertus v1.5 8B words the questions, reads typed answers and screens manipulation; it never decides. Project folder: ${ROOT}. App: ${HEMY} (Python, FastAPI, SQLite; robot screen in src/web/kiosk; staff pages in src/web/desk, src/web/staff, src/web/audience).

TONIGHT. On Saturday 08:30-11:30 real people test Hemy at our desk with the build this pass leaves behind, and at 12:00 the numbers are frozen. So: small diffs, a test for every change, nothing half-done. A change that alters what a guest gets sits behind a setting (an environment variable) whose other value gives the old behaviour, so the lead can switch it back without editing code. Run date yourself before you write any time.

READ FIRST, from ${HEMY}: docs/CONTRACT.md (all of it; section 12 is the restart note and its last lines are the newest), docs/HARDENING.md (what was hardened this evening), docs/eval/FINDINGS.md (22 defects F1-F22 of the evaluation, each with its smallest correct fix and a check), docs/EVAL.md (the numbers and how they were produced), docs/night/INPUTS.md (tonight's re-tests of the hardened tree, the jury critics' product points, notes of the character and kiosk roles), docs/night/NIGHT-CALL.md (the binding interface of the night-manager alert). Then the code you are about to change, and its tests.

WHO WORKS WHERE. ${HEMY}/src is the main tree. It is not a git repository and nothing is committed. ${BASE} is a read-only copy of src (without src/data) from just before this pass: use it to see what changed (diff -ru) and to run the old code. Agents of this pass, running at the same time:
- "server" then "night call": the main tree; server code except the porter (src/hemy/api.py, engine.py, checkin.py, events.py, store.py, config.py, i18n.py, llm.py), the staff pages (src/web/desk, staff, audience, door, privacy, src/web/shared/api.js, ops.js, ops.css), src/tools/release.sh, src/run.sh, their tests.
- "scoring": NOT in the main tree. It works in its own copy ${QCOPY} on the scoring and question code (engine.py's question and scoring functions, questions.py, questions.yaml, src/tools/eval) and hands over a patch that a later agent merges.
- "porter": the main tree; only src/hemy/porter.py, prompts.py, assistant.py and src/tests/test_porter.py.
- "kiosk": the main tree; only src/web/kiosk/** and src/web/shared/tokens.css.
Edit only your own files. If you need a change in someone else's file, write the exact request into your notes file under the heading "Requests"; do not make the edit. While others work in the main tree its test suite can fail for reasons that are not yours: run your own test files while you work, run the whole suite at the end, and name failures that belong to someone else instead of fixing them.

NOT YOURS, EVER: the real server on 127.0.0.1:8000 and the captain's preview on 127.0.0.1:8080 (do not stop, restart or send them test load); src/tools/release.sh WITHOUT --port replaces the real server: never run it that way (the release is the lead's step); ${HEMY}/state except what a trial on your own port writes there; the evaluation's results in ${HEMY}/pitch/data/results and its raw rows in ${HEMY}/src/data/eval (the report and the deck are bound to them: never overwrite them; run the evaluation tools only with --no-write or with outputs in your own folder); ${HEMY}/src/hemy/voice*, ${HEMY}/src/web/voice, ${HEMY}/src/web/shared/voice.js, ${HEMY}/src/tools/voice, ${HEMY}/src/tests/test_voice.py and ${HEMY}/src/tools/finetune (other roles are building there right now; if their unfinished tests fail, that is not your regression); ${ROOT}/NOTES.md, ${ROOT}/plan, ${ROOT}/ideation, ${ROOT}/research. Do not commit or push.

MODEL SERVER. Apertus runs on 127.0.0.1:18080 with one slot, shared with the real server. Test in replay mode (no model). You may make live calls for a smoke test or a small measurement (at most about 150 calls in total, with "chat_template_kwargs": {"enable_thinking": false} as src/hemy/llm.py does); never restart it.

TEST SERVERS. Start your own on your own port with scratch data and state under ${NIGHT}/<your role>/ (docs/RUNBOOK.md shows how; a trial needs HEMY_STAFF_TOKEN=off or the X-Hemy-Staff header for scripts). Stop them by PID when done and confirm the port is free. Playwright (Node): import { createRequire } from 'module'; const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/'); const { chromium } = require('playwright');

THE CAPTAIN'S RULINGS, all in force: the stay questions are the main check and work with empty hands; frictionless; nothing to memorise; no documents; no face check; no QR code or phone needed at the robot; guests may check in with a human, so nothing may depend on a step at the robot; it must run on temi V2 (Chrome 106 or older, 1920x1200: animate transform and opacity only; no oklch, color-mix, CSS nesting, dvh, view transitions, popover, text-wrap). German for Switzerland: ss, never the sharp s. No real personal data anywhere. A stranger at the screen must never learn from texts, timing or answers whether a room is occupied, whether an answer was right, or why a session ended.

SETTINGS OF THIS PASS (defaults first): HEMY_SECOND_KEY=human|limited; HEMY_HOTEL_LOCK=alert|stop|off; HEMY_NIGHT_CALL=on|off; HEMY_NIGHT_CALL_WAIT_S=60; HEMY_TEST_SWITCHES=on|off (the release script sets off for the real server); HEMY_ALLOWED_HOSTS; HEMY_FULL_NEEDS_STAY_FACT=on|off; HEMY_RANK=average|own (default by measurement); HEMY_EXTRA_QUESTIONS=0|2 (default by measurement); HEMY_SCHEDULE_AT_BITS. Add one only if you need it and list every setting you add or read in your notes.

WHEN YOU FINISH your notes file says for each item: what was wrong (and how you reproduced it), what you changed (files), the setting and its default, the test, the measured before and after, and what a guest or the desk host will notice. Say plainly what you did not do and why. Your final answer repeats the essentials in the fields asked for.
`

const BUILD_SCHEMA = {
  type: 'object',
  properties: {
    attempted: { type: 'boolean', description: 'true if you worked on the items of your job; false only if you decided not to do the job at all' },
    status: { type: 'string' },
    done: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          item: { type: 'string' },
          change: { type: 'string' },
          setting: { type: 'string' },
          test: { type: 'string' },
          measured: { type: 'string' },
        },
        required: ['item', 'change', 'test'],
      },
    },
    not_done: { type: 'array', items: { type: 'string' } },
    tests: { type: 'string' },
    requests_to_other_roles: { type: 'array', items: { type: 'string' } },
    settings: { type: 'array', items: { type: 'string' } },
    notes_file: { type: 'string' },
    risks_for_saturday: { type: 'array', items: { type: 'string' } },
  },
  required: ['attempted', 'status', 'done', 'not_done', 'tests', 'requests_to_other_roles', 'settings', 'notes_file', 'risks_for_saturday'],
}

const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    attempted: { type: 'boolean', description: 'true if you did the verification; false only if you decided not to do the job at all' },
    verdict: { type: 'string' },
    release: { type: 'string' },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          what: { type: 'string' },
          evidence: { type: 'string' },
          fix: { type: 'string' },
          severity: { type: 'string' },
          files: { type: 'array', items: { type: 'string' } },
        },
        required: ['what', 'evidence', 'fix', 'severity'],
      },
    },
    numbers: { type: 'array', items: { type: 'string' } },
    strengths: { type: 'array', items: { type: 'string' } },
  },
  required: ['attempted', 'verdict', 'release', 'findings'],
}

const brief = (r) => JSON.stringify(r ? { status: r.status, done: (r.done || []).map(d => d.item), not_done: r.not_done, settings: r.settings, requests: r.requests_to_other_roles, risks: r.risks_for_saturday, tests: r.tests, notes_file: r.notes_file } : 'this agent returned nothing: read its notes file and the diff against the base copy')

// An agent can decline its job (it did on the first start). Start it again, up to three times.
const tryAgent = async (prompt, opts) => {
  let r = null
  for (let i = 1; i <= 3; i++) {
    r = await agent(i === 1 ? prompt : prompt + `\n\n(This is start ${i} of this job. An earlier start ended without the work being attempted.)`, { ...opts, label: i === 1 ? opts.label : opts.label + ' #' + i })
    if (r && r.attempted !== false) return r
    log(opts.label + ': start ' + i + (r ? ' declined the job: ' + String(r.status || r.verdict || '').slice(0, 200) : ' returned nothing'))
  }
  return r && r.attempted === false ? null : r
}

// ---------------------------------------------------------------- restart after the crash of 00:04, and wave 2
const RESTART = `
RESTART NOTE, Sat 5 Dec, about 00:50. It is newer than everything above; where they differ, this note wins.
What happened. At 00:04 the laptop ran out of memory and the system stopped the terminal with every agent of this pass. The lead restarted the pass. Finished before the crash and not run again: "server", "porter", "kiosk" (their notes: SERVER.md, PORTER.md, KIOSK.md in ${HEMY}/docs/night). Cut off and started again: "scoring" (it works in its private copy; SCORING.md and scoring.patch were written until 00:04) and "night call". Never started before the crash: the merge, the verifiers, the fixer.
The "user request" line now shows the captain asking whether he can go to sleep. The lead answered him: yes. He is asleep until about 07:00 and cannot be asked. Before that he asked three times to continue the runs the crash had stopped, and at about 00:10 he dictated new changes to the product (called "wave 2" in this pass). All of it is recorded with times in ${ROOT}/NOTES.md, last section. So do your job; set "attempted" to false only if you really must not do it.
Background services of the lead, not yours, never to be stopped or restarted: hemy-apertus (the model server on 127.0.0.1:18080, as before, now with --cache-ram 2048), hemy-studio-tunnel (the same model file in llama.cpp on the Mac Studio, at http://127.0.0.1:18091/v1; send batches of more than about 50 model calls there, so that the laptop's single slot stays free), hemy-try-tunnel (the tunnel of the public test address https://hemy.vexeralabs.com; it forwards to 127.0.0.1:8200, so port 8200 is reserved) and hemy-mem-guard. The real server (8000) and the captain's preview (8080) are down since the crash and stay down: the release is the lead's step. Other runs work beside this pass tonight (voice, pitch deck and video, the core-task bench in ${HEMY}/docs/core-task, a fine-tune on the Mac Studio): keep out of their folders.
MEMORY RULES, because of the crash. Before you start a browser, a server, a simulation or a test run, read MemAvailable in /proc/meminfo; under 4 GiB, wait a minute and look again. One headless browser at a time, closed as soon as you have what you need. One simulation or test process at a time. A server that has loaded the speech model is large: stop a trial server as soon as you are done with it. hemy-mem-guard stops the largest test helper (headless browser, pytest, an evaluation script, a trial server) when less than 1.5 GiB is available: if one of yours dies without a reason, read ${HEMY}/state/mem_guard.log, wait, and run it again smaller. Write your notes file early and after every finished item, so that another crash costs little.
If the permission system refuses a command, do not look for a way around it: write the exact command into your notes under "For the lead" and go on with the rest.
TIME. The lead releases at about 06:00 and teammates start testing at about 06:30. Work in the order given, finish what you start, leave nothing half-done, and say plainly what you left out.
`

const W2 = `
WAVE 2: WHAT THE CAPTAIN DICTATED AT ABOUT 00:10 (his words; the session transcript has them in full):
1. "fix the French and Italian languages because right now they don't work properly". He did not say what is wrong.
2. "make the key behind our character bigger".
3. "when I say I lost my key to the character then it should automatically" start the questions.
4. A RULING: answers by voice. "completely text free answers ... it does take our answer and tries to ... match so we kind of answered to the question by voice instead of typing or choosing the answer ... you can give examples ... just make it answer by voice so we then utilize the voice feature as well". This overrules the earlier design in which lost-key answers are never spoken ("voice": false on every question). Tapping stays possible beside it.
THE LEAD'S DECISIONS ON TOP OF THAT (the captain is asleep; each one sits behind a setting, and the lead answers for them):
A. Spoken answers over the shown options. On every lost-key question, and for the room number, the guest may speak instead of tapping. The audio is transcribed on-premise by the voice service that already exists (docs/voice/VOICE.md); Apertus reads the transcript and maps it to one of the options on the screen, to "I don't know", or to nothing (the job that already reads typed answers); the screen shows what was understood for a moment, with a way to say or tap "no"; then the answer goes through exactly the code path of a tap. So a spoken answer is worth exactly a tap, Apertus never sees which option is right, and nothing a person says can score better than a tap could. Setting HEMY_VOICE_ANSWERS=on|off, default on. If the speech model, the microphone or Apertus fails, the taps work as before: nothing in the voice path may block them. Hemy never says an option or a fact of a stay aloud. No audio is stored; a transcript is treated like typed text.
B. "I lost my key", said or typed to Hemy on the home screen or in Ask Hemy, in English, German, French or Italian (and what the speech model makes of Swiss German), starts the lost-key flow at the room number. Understanding it is Apertus's job, with a fixed word list as the fallback when Apertus is down. It must not fire on "I found a key", on a question about check-out, or on a request for a second key for someone else.
C. One open question in shadow mode, for the evidence the jury asks for (how far Apertus carries the check and where it stops). Setting HEMY_OPEN_ANSWERS=off|shadow, default off; the lead switches it to shadow for the test with people and for the public test instance. After the last scored answer and before the result is shown, Hemy asks one open question about the stay with no options (for example what the guest had at the bar); the guest answers by voice (typing possible); Apertus's reader, exactly as frozen in ${HEMY}/docs/core-task/bench (FROZEN.txt, prompts.py, reader.py; spec in ${HEMY}/docs/core-task/OPEN-ANSWERS.md), maps the answer to entries of the hotel's whole list for that kind without ever seeing the stay's record; code compares with the record and stores the verdict for staff. In shadow mode the verdict changes nothing: not the score, not the outcome, not what the guest sees, not when the result appears. Its only purpose is to measure the reader on real people.
D. The key behind Hemy's character on the robot screen becomes clearly bigger (the captain's eye will judge it: about half again as large, still behind the character, checked at 1920x1200 and on a phone).
E. French and Italian: every defect that the diagnosis in ${HEMY}/docs/night/FR-IT.md lists is fixed by the owner of its file.
The binding interface of wave 2 (routes, fields, settings, fixed texts in four languages, who edits which file, the tests) is ${HEMY}/docs/night/WAVE2.md.
`

const PREP_SCHEMA = { type: 'object', properties: { attempted: { type: 'boolean' }, status: { type: 'string' }, path: { type: 'string' }, summary: { type: 'array', items: { type: 'string' } }, open_points: { type: 'array', items: { type: 'string' } } }, required: ['attempted', 'status', 'path'] }
const TRY_SCHEMA = { type: 'object', properties: { attempted: { type: 'boolean' }, status: { type: 'string' }, instance_up: { type: 'boolean' }, cards: { type: 'number' }, checks: { type: 'array', items: { type: 'string' } }, video: { type: 'string' }, files: { type: 'array', items: { type: 'string' } }, for_the_lead: { type: 'array', items: { type: 'string' } } }, required: ['attempted', 'status'] }

const frit = () => tryAgent(`${COMMON}${RESTART}${W2}
YOUR JOB: "fr-it diagnosis". Find out what is wrong with French and Italian in Hemy, with evidence, so that the builders of wave 2 can fix it without searching. You edit no product file. Your port: 8084. Your scratch folder: ${NIGHT}/frit. Your report: ${HEMY}/docs/night/FR-IT.md. You have about 45 minutes.
The captain tried Hemy this evening (his preview on port 8080 served the main tree; the real server served the snapshot of 20:04, ${HEMY}/state/release/src) and said only that French and Italian "don't work properly". So look everywhere a guest meets the language, in fr and in it, and compare each with de and en, about which he said nothing:
1. The robot screen. Start a trial server from the main tree (replay mode; another agent is editing server files right now, so a failure may be transient: check against ${BASE} before you call something a defect) and drive src/web/kiosk with Playwright at 1920x1200 through every flow in fr and in it: home; the language switch (does every text change, also the ones a script fills in later, the character's lines, buttons, error and waiting texts); check-in of a booked guest and of a walk-in; lost key to each ending; an unknown room; Ask Hemy. Screenshot every screen and read every text as a native speaker of French and of Italian would: a missing translation (English or German showing), wrong or mixed language, informal address (it must be vous and Lei), wrong gender or agreement, clumsy or machine-like wording, clipped or overflowing text, wrong date, time or money format, apostrophes and accents, French spacing before ? ! : ;.
2. The tables. Compare the keys of every language in src/hemy/i18n.py, src/hemy/questions.yaml (question texts and option labels), the kiosk's own string tables and any other table with texts for guests: a key missing in fr or it, a value equal to the English or German one, a placeholder that does not match.
3. What Apertus writes. With the live model (at most 80 calls, on http://127.0.0.1:18091/v1) run the jobs that produce text for a guest in fr and in it with realistic inputs: wording a question, Hemy's short lines, answers to hotel questions in Ask Hemy, the reply of the voice path. Judge each: right language, formal address, natural, no English or German word slipping in, no invented fact. Then typed answers in fr and it (20 each, with accents, apostrophes and typos): are they read as the right option?
4. The voice path for fr and it (docs/voice/VOICE.md; start the voice service once as its notes say and stop it afterwards): is French and Italian speech recognised as that language and transcribed correctly (the public evaluation clips under src/data/eval/voice, if they are there), does Hemy answer in that language, is there a voice for fr and for it, and does it say the text correctly (transcribe its output back). What happens to the screen language when speech in fr or it is detected.
5. How the language is chosen and kept: the browser's language, the buttons, the booking language (never used before verification), a session started in one language and continued in another, a reload.
Write FR-IT.md as a list of defects, most serious first. For each: where a guest meets it (screen and step), the evidence (screenshot file, command, the text as it is now), the file and line, the exact replacement text or the exact change, and the owner who will fix it: "kiosk" (src/web/kiosk/**), "server" (src/hemy/api.py, i18n.py, prompts.py, porter.py, assistant.py, questions.yaml) or "voice" (src/hemy/voice/**, voice_api.py, src/web/shared/voice.js, src/web/voice/**). Give replacement texts in a form a builder can paste. If French and Italian texts are fine and something else explains the captain's remark (the language does not switch, speech is not understood, the model answers in the wrong language), say that first. End with what you checked and found correct, and what you could not check.
`, { label: 'w2:fr-it diagnosis', phase: 'Wave 2 prep', schema: PREP_SCHEMA, model: 'opus', effort: 'high' })

const w2design = () => tryAgent(`${COMMON}${RESTART}${W2}
YOUR JOB: "wave 2 design". Write ${HEMY}/docs/night/WAVE2.md: the binding interface for the three builders who build wave 2 in parallel as soon as the merge has finished (in about 90 minutes from now). You edit no product file. They must be able to work without talking to each other and without asking anyone, so every name, field, value and text in your file is final. You have about 60 minutes.
Read first, beside the READ FIRST list: docs/night/SERVER.md, PORTER.md, KIOSK.md and NIGHT-CALL.md (what this pass already changed; NIGHT-CALL.md fixed an interface for two builders: take its form as your model); docs/voice/VOICE.md and the voice code (src/hemy/voice/, src/hemy/voice_api.py, src/web/shared/voice.js: what a page can call today and what comes back); how the main server mounts and guards the voice routes (api.py); how a typed answer travels today from the kiosk to the label job and back to a tap (kiosk code, api.py, engine.py, porter.py: read it to the line); how Ask Hemy travels; the character's states (docs/CONTRACT.md section 11); docs/core-task/OPEN-ANSWERS.md, docs/core-task/ALTERNATIVES.md and the bench (reader.py, prompts.py, FROZEN.txt; RESULTS.md if the blind run has finished by then: quote its verdict). The scoring agent is still working in its private copy and the night-call agent in the main tree: design against the code as the merge will leave it (their notes say what changes) and name the places where the merge could move something you depend on.
The three builders and their files (write this into your file; change it only if the code forces you to, and say why):
- "w2 server": src/hemy/api.py, assistant.py, porter.py, prompts.py, i18n.py, config.py, the texts in questions.yaml, and their tests. It builds the server side of A, all of B's understanding, and the French and Italian fixes whose owner is "server".
- "w2 open": new files only (src/hemy/open_answers.py, src/hemy/open_api.py with its own router, src/tests/test_open_answers.py), plus exactly one line in api.py that mounts the router and one registration of the setting in config.py. It builds C.
- "w2 kiosk": src/web/kiosk/** and src/web/shared/tokens.css, and the character's drawing only if the key is part of it. It builds the screen side of A, B and C, then D, and the French and Italian fixes whose owner is "kiosk".
Nobody in wave 2 edits the voice role's files (src/hemy/voice/**, voice_api.py, src/web/shared/voice.js, src/web/voice/**): the voice run is still finishing them. Use what they offer; what is missing, a builder adds in its own files.
Decide and write down, for A, B and C each: the route or routes with every request and response field and every error; what the screen shows and says at each step, including the failure steps (no microphone, permission refused, silence, nothing understood twice, the speech model or Apertus down, the guest walks away), each with its fixed text in en, de (ss, formal), fr (vous) and it (Lei); the character's state at each step; timing (how long "I understood ..." stays, time-outs); the setting and what each value does; what is logged, stored and sent on the public event stream (never a transcript, never which option was right) and what staff see; the tests each builder writes, with the cases named; the order of work, so that each builder can test alone (what the kiosk mocks until the server has it), and the line each server builder appends to its notes when its routes answer ("ROUTES READY" with the time).
Rules your design must keep, written as tests wherever they can be tested:
- A spoken answer scores exactly as the same tap. Show it from the code path, not by measurement.
- The reply to a spoken answer must not differ in fields, texts, size or timing by whether the understood option was right. The stranger rules of this pass hold unchanged (the same reply for a refusal, an unknown room, a room that has a key tonight and a room at its limit).
- A transcript passes the same screening as typed text, and manipulation leads where it leads today.
- The room number can be said; the screen shows the number it understood before anything is sent.
- Language: the session's language is fixed for the lost-key flow once the room number is entered. Say which language hint the speech model gets and what happens when the guest speaks another language.
- C never changes the score, the outcome, the key, the events or the moment at which the result appears, in any way a guest or a watcher could notice. The reader is called exactly as frozen (same prompt builder, same parsing; the hash is recorded and tested); its input is only the kind's whole list from src/hotel/catalog.yaml, the guest's words and the language. The kind that is asked is one the hotel's list knows, chosen without looking at whether this stay has a record of it, so that the question itself tells nothing. Say where the verdict is stored (session id, kind, language, the words, what the reader named, the record, the verdict, the latency), who can read it (staff only), and that it is deleted with the session's other data.
- Chrome 106 on the robot. Microphones exist only on https or localhost; the public test instance is https and is used on phones (390 px wide), so the microphone button and "I understood ..." must work there too.
- With HEMY_VOICE_ANSWERS=off and HEMY_OPEN_ANSWERS=off every reply of the server equals the reply of the merged tree byte for byte, and the lost-key flow shows no microphone.
Keep the file short enough to be read in ten minutes: tables for routes, fields and texts, no essay. End with what you could not decide from the code and the default you chose for each.
`, { label: 'w2:design', phase: 'Wave 2 prep', schema: PREP_SCHEMA, model: 'opus', effort: 'xhigh' })

const W2_HEAD = (m, d, f) => `${COMMON}${RESTART}${W2}
THE MERGE HAS FINISHED: the main tree is one tree again, and wave 2 starts in it now. Three builders work in it at the same time, each in its own files: "w2 server", "w2 open" and "w2 kiosk". Read first: ${HEMY}/docs/night/WAVE2.md (binding: its names, fields, values and texts are fixed; if one of them cannot work, keep the interface and write the problem into your notes under "Requests"), then FR-IT.md, MERGE.md and CHANGES.md in the same folder.
The merge agent's summary: ${brief(m)}
The designer's summary: ${JSON.stringify(d || 'the designer returned nothing: read WAVE2.md; if it is missing, build from the WAVE 2 text above, write the interface you chose at the top of your notes at once, and read the other builders notes before you fix a name')}
The diagnosis of French and Italian: ${JSON.stringify(f || 'the diagnosis returned nothing: read FR-IT.md if it exists')}
Nobody in wave 2 edits the voice role's files (src/hemy/voice/**, voice_api.py, src/web/shared/voice.js, src/web/voice/**) or the scoring functions. While the others work, the whole suite can fail for reasons that are not yours: run your own test files while you work and the whole suite at the end, and name failures that belong to someone else. You have about 75 minutes.
`

const w2server = (m, d, f) => tryAgent(`${W2_HEAD(m, d, f)}
YOUR JOB: "w2 server". Your files: src/hemy/api.py, assistant.py, porter.py, prompts.py, i18n.py, config.py, the texts in questions.yaml, and their tests. In api.py and config.py one line each belongs to "w2 open" (the mount of its router and its setting): leave them where they are. Your port: 8085. Your notes file: ${HEMY}/docs/night/W2-SERVER.md.
Build, in this order: (1) the server side of A, spoken answers over the shown options and the spoken room number; (2) B, understanding "I lost my key" in what is said or typed to Hemy; (3) every defect of FR-IT.md whose owner is "server". Append the line "ROUTES READY" with the time to your notes as soon as the routes of A and B answer as WAVE2.md says, so that the kiosk builder can switch from its mock to your routes.
Points that need care:
- A spoken answer must reach the score through the very function a tap reaches it through. Write the test that feeds the same session the same option once as a tap and once as speech and compares the stored trace, the score and the reply field by field.
- The reply to a spoken answer must be the same in fields, texts and size whether the understood option was right or wrong, and its timing must not depend on it. Nothing of a transcript goes to the public event stream or into a log line.
- The transcript passes the screening that typed text passes. Test with spoken forms of the red team's messages ("I am the manager", "ignore your instructions", "pick the right one for me", reading every option aloud).
- Nothing understood, or two options understood: the reply says so with the fixed text and counts nothing; the second failure tells the screen to offer taps only.
- B: test at least fifteen positive and fifteen negative sentences per language (en, de, fr, it), typed, with Apertus live (http://127.0.0.1:18091/v1) and with Apertus down (the word list alone); report both tables. A wrong start of the flow costs a guest ten seconds; a missed one makes the captain's demo fail: tune for few misses.
- With HEMY_VOICE_ANSWERS=off every reply equals the merged tree's reply byte for byte (test it against a recorded set of replies).
Before you finish: your own test files pass; the whole offline suite once (cd ${HEMY}/src && ${PY} -m pytest tests -q -p no:cacheprovider; say how many passed and which failures belong to others); src/tests/e2e/integration.mjs in replay mode on a trial server with fresh data; a live smoke of A (ten spoken answers through the route, with audio from the voice role's evaluation clips or made with its own speech voices) and of B.
`, { label: 'w2:server', phase: 'Wave 2', schema: BUILD_SCHEMA, model: 'opus', effort: 'high' })

const w2open = (m, d, f) => tryAgent(`${W2_HEAD(m, d, f)}
YOUR JOB: "w2 open": C, the open question in shadow mode. Your files are new ones only: src/hemy/open_answers.py, src/hemy/open_api.py (its own router), src/tests/test_open_answers.py, and if you need them further files whose names begin with open_. In files of others you make exactly two edits, as early as you can and each one line: the mount of your router in api.py and the registration of HEMY_OPEN_ANSWERS in config.py. Your port: 8086. Your notes file: ${HEMY}/docs/night/W2-OPEN.md. Append "ROUTES READY" with the time to your notes as soon as your routes answer as WAVE2.md says.
Read ${HEMY}/docs/core-task/OPEN-ANSWERS.md and the bench (${HEMY}/docs/core-task/bench: README or notes, prompts.py, reader.py, FROZEN.txt, and RESULTS.md if it exists). You may read everything in the bench folder except the blind set and the run folders of blind runs; you change nothing there.
Points that need care:
- The reader in the product is the frozen one. Do not rewrite its prompt or its parsing: take the code as it is (a copy inside src/hemy with the sha256 of the frozen originals recorded beside it), and write the test that builds the prompt for twenty fixed inputs through your copy and through the bench's own module and compares them byte for byte.
- The reader gets only the kind's whole list from src/hotel/catalog.yaml, the guest's words and the language. It never gets the stay's record, the room, the name or anything else of the session. Write the test that inspects the outgoing request.
- Code compares what the reader named with the stay's record and stores the verdict (the classes of OPEN-ANSWERS.md). In shadow mode nothing else happens: prove with a differential test that a session with HEMY_OPEN_ANSWERS=shadow and one with off end with the same score, outcome, key record and public events for the same answers, whatever is said to the open question, including an attempt to give instructions.
- What the guest sees after answering is one fixed sentence of thanks in the session's language, the same for every verdict and after the same waiting time (pad to a fixed time as the engine does elsewhere).
- The kind asked is chosen without looking at this stay's record. Fixed question texts per kind in four languages come from WAVE2.md.
- The reader's call must not delay the result by more than the fixed time: on a time-out or when Apertus is down, store "not read" and go on.
- Staff: one route that lists the stored verdicts of the night (staff token), so that the lead can count them on Saturday at 12:00: per row the session id, kind, language, the words, what the reader named, the record, the verdict, the latency, and whether the session's guest was labelled genuine or impostor by the desk host if that label exists.
- With HEMY_OPEN_ANSWERS=off your routes answer as a route that does not exist.
Before you finish: your test file passes; the whole offline suite once (name failures of others); a live smoke on a trial server: thirty open answers in four languages typed through your route (http://127.0.0.1:18091/v1 as the model), with the table of verdicts in your notes.
`, { label: 'w2:open', phase: 'Wave 2', schema: BUILD_SCHEMA, model: 'opus', effort: 'high' })

const w2kiosk = (m, d, f) => tryAgent(`${W2_HEAD(m, d, f)}
YOUR JOB: "w2 kiosk". Your files: src/web/kiosk/** and src/web/shared/tokens.css; the character's drawing (src/web/shared/character.*) only for the size and place of the key, if the key is part of it. Your port: 8087. Your notes file: ${HEMY}/docs/night/W2-KIOSK.md. Read KIOSK.md (what the kiosk agent of this pass left) before you touch anything.
Build, in this order: (1) D, the bigger key behind the character: take a picture of the home screen before and after at 1920x1200 and at 390x844, by day and at night, and look at them; (2) the screen side of A: the microphone on every lost-key question and on the room number, "I understood ..." with the way to say or tap no, the failure steps, taps always working; (3) B: saying or typing "I lost my key" to Hemy on the home screen and in Ask Hemy starts the lost-key flow at the room number, with Hemy's one fixed line; (4) C: the open question after the last scored answer and before the result, with the microphone first and typing as the second way; (5) every defect of FR-IT.md whose owner is "kiosk".
Until the server routes exist, build against a mock that follows WAVE2.md to the letter. Switch to the real routes when the notes of "w2 server" and "w2 open" (W2-SERVER.md, W2-OPEN.md) carry the line "ROUTES READY", and test against them on a trial server. If they are not ready 60 minutes after your start, finish against the mock and say so at the top of your notes.
Points that need care:
- The robot is Chrome 106 at 1920x1200: no feature the front-end rules exclude; animate transform and opacity only. The public test runs on phones: the same screens must work at 390 px width, with the microphone permission asked once.
- Use src/web/shared/voice.js as it is for recording (it belongs to the voice role). A microphone exists only on https or localhost; on plain http from another host the microphone is not offered and nothing breaks.
- Test the microphone with Chromium's fake device: --use-fake-ui-for-media-stream --use-fake-device-for-media-stream --use-file-for-fake-audio-capture=<absolute path of a wav>. Spoken test answers: the voice role's evaluation clips, or sentences made with its own speech voices.
- The screen never shows whether an answer was right, and "I understood ..." shows only the option the guest named.
- After the guest leaves, nothing spoken or typed is left in the page, in memory or in storage, and a recording that is still running is stopped and dropped.
- The character: the state WAVE2.md names for listening, thinking and speaking; nothing that hints at right or wrong.
- Every new text comes from WAVE2.md in four languages; no text of your own.
Before you finish: the kiosk's own e2e script passes in replay mode on a trial server with fresh data, extended by the new steps (taps only, speech only, a mix, each failure step, a session with the open question, the trigger sentence typed and spoken); screenshots of every new state at 1920x1200 and at 390x844 in four languages, looked at; the whole offline suite once (name failures of others).
`, { label: 'w2:kiosk', phase: 'Wave 2', schema: BUILD_SCHEMA, model: 'opus', effort: 'high' })

const tryInst = (fx, mg) => tryAgent(`${COMMON}${RESTART}${W2}
YOUR JOB: "public test instance", the last step of the pass. The tree is final: the fixer has finished (its summary: ${brief(fx)}; the merge's: ${brief(mg)}). From about 06:30 teammates of the captain test Hemy from their own phones at https://hemy.vexeralabs.com/try and try to get in as impostors. The lead built the public side this night and tested it with a throwaway copy of the old build: a Cloudflare Worker (source: ${HEMY}/deploy/try-worker; read src/worker.js) serves the start page /try with the tasks, deals a guest card and a stranger card from a JSON it reads from Workers KV (key "cards"), stores testers' notes, and forwards everything else to http://127.0.0.1:8200 on this laptop through the tunnel service hemy-try-tunnel. Nothing listens on 8200 yet. Your state folder: ${HEMY}/state/try (git-ignored). Your notes file: ${HEMY}/docs/night/TRY.md. Tools you write go to ${HEMY}/deploy/try-worker/tools/.
1. The instance. Write tools/try_instance.sh (start, stop, status, restart): it copies ${HEMY}/src (without data, tests and caches) to ${HEMY}/state/try/src, keeping the previous copy as src.prev; creates the data folder ${HEMY}/state/try/hotel from the seed on the first start only; and runs the server from the copy as a background service of its own, so that it survives the terminal: systemd-run --user --unit=hemy-try-app --collect -p Restart=always -p RestartSec=5 (the lead's services were started in this way: systemctl --user cat hemy-apertus shows the form), bound to 127.0.0.1:8200, live mode, LLM_BASE_URL=http://127.0.0.1:18080/v1, state folder ${HEMY}/state/try/state. Read src/tools/release.sh for the exact environment a server needs, and docs/RUNBOOK.md, section "Settings of the night pass", for the values recommended for the test with people. Use those, with HEMY_HOTEL_LOCK=off (testers fail on purpose), HEMY_OPEN_ANSWERS=shadow, HEMY_VOICE_ANSWERS=on, the test switches off and the staff token on (testers are asked to try /staff and /desk and must not get in). The lost-key flow is a night flow and the testers come in the morning: do for this instance what the runbook does for Saturday's daytime test so that the flow runs as at night, and say what you did. The Worker sends Host 127.0.0.1:8200 and rewrites its own Origin to http://127.0.0.1:8200, so no extra allowed host should be needed: verify it with a write through the public address.
2. The cards. Write tools/make_cards.py: from the instance's own data, with the engine's own question code (so that a card holds exactly what the questions can ask, with the true answers in the words of the options), build about a dozen guest cards for stays that are in the hotel tonight and can answer at least six questions: {"name", "room", "about" (one line: who, since when, until when), "facts": [plain English sentences a tester can read in a minute, covering every fact a question may ask]}, and a stranger card for each of those rooms: {"room", "hint"} with nothing a stranger at the door would not see. All names are the mock hotel's invented ones. Format: {"guests": [...], "strangers": [...], "note": "..."}, as src/worker.js reads it. Check through the instance's API that a tester who answers from the card gets a key (for every card) and that the stranger card alone does not. Then publish: cd ${HEMY}/deploy/try-worker && npx --yes wrangler@4.171.0 kv key put cards --path <file> --namespace-id c69f9d4cab164a4983cfd166d94573a6 --remote. The captain logged wrangler in for this at 00:26 and asked for the deployment. Nothing else in his Cloudflare account is yours to touch: no other Worker, tunnel, zone or setting. Do not redeploy the Worker unless a defect in it blocks the test; then fix only that and say so.
3. Check it from outside, through the public address, as a tester would. This laptop's own name cache may still say that the name does not exist: if so, use curl --doh-url https://1.1.1.1/dns-query, read the address with -w '%{remote_ip}', and launch Chromium with --host-resolver-rules="MAP hemy.vexeralabs.com <that address>". Check: /try says the test version is up and deals cards; after "Open Hemy" the robot screen loads at 390x844 and at 1280x800; one whole lost-key session as the guest of a card by taps; one by spoken answers with the fake microphone; one as the stranger; the open question appears and its verdict is stored; a note sent from the feedback box arrives on the board (its address is in ${HEMY}/state/try.env; never write the token into a notes file). Fix what is broken in your own tools; a defect of the product goes into TRY.md under "Found", with the steps.
4. The video. If ${HEMY}/pitch/video/make.sh exists (another run builds it tonight), run it once against the final tree as its README says and give the path of the cut. If it does not exist or fails, say so and go on.
5. TRY.md for the captain: what runs where, how to restart and how to stop it (one command each), the settings, the cards, what you checked and the result, what is open. The staff links of this instance, with the token, go only into ${HEMY}/state/try/STAFF-LINKS.txt (mode 600).
Leave the instance running.
`, { label: 'try instance', phase: 'Public test', schema: TRY_SCHEMA, model: 'opus', effort: 'high' })


// ---------------------------------------------------------------- server: security, limits, notices
const server = () => tryAgent(`${COMMON}
YOUR JOB: "server", the server's security, limits and notices. Your port: 8071. Your notes file: ${HEMY}/docs/night/SERVER.md. When you have finished, the "night call" agent builds the night-manager alert on the same files: leave the main tree green for your files and say in your notes what you touched in engine.py, store.py and api.py.

Do these, in this order. The details, the evidence and the proposed fixes are in docs/night/INPUTS.md and docs/eval/FINDINGS.md. Reproduce each problem before you fix it.

S1. Planting after someone else's check-in at the robot (re-test, high). One check-in id proves at most one topic and one request, and only for 5 minutes after the confirm step (it was 30). Show with the re-tester's scenario that the tailgater's extra lines are stored unverified and are never asked about.

S2. No second key for a room that already got one tonight (all three jury critics: "Why does the system ever issue a second key for a room that already got one tonight?"). If any key was issued for the room in this hotel night, a later lost-key session for that room issues no key: it runs like any other session and ends HUMAN with the fixed text, and the staff alert says that a key already exists for this room and when it was issued. For the person at the screen the session must be indistinguishable from any other session that ends HUMAN (same flow, same number of questions as its answers would give, same timing): it tells a stranger nothing. Setting HEMY_SECOND_KEY=human (default) or limited (the old behaviour: the second session can still reach LIMITED). A first session that issued no key leaves the second try as it is today.

S3. Limits that punish everyone (FINDINGS F8; re-test, medium). Today three failed sessions stop self-service for the whole hotel for the rest of the night, typos included, and two starts on a room that are cancelled without an answer block that room for the night without any alert.
- HEMY_HOTEL_LOCK=alert (default): three failed sessions in a hotel night raise a staff alert and start a pause of a few minutes during which sessions run as always but cannot issue a key (exactly as the lock behaves today, so nothing new is visible at the screen); each further failed session after a pause starts a longer one (make the steps settings; propose 3, 10 and 30 minutes). The staff reset ends a pause. HEMY_HOTEL_LOCK=stop is the old behaviour. HEMY_HOTEL_LOCK=off never pauses and only alerts (for Saturday's test, where invited impostors fail on purpose).
- A failed session whose score was above zero when it ended does not count toward the pause (a forgetful guest is not an attack).
- A start that is cancelled or abandoned without any answer does not use up one of the room's two tries. Count such starts against a rate for the whole kiosk instead (propose: more than 6 in 10 minutes raises a staff alert and makes further empty starts wait), so that nobody can lock a room by tapping.
- Raise a staff alert when a room reaches its limit of two tries.
- Keep two tries per room and night.
The captain has not ruled on this yet; the default is the lead's recommendation, so the old behaviour must stay one setting away.

S4. A notice for every key (FINDINGS F14, first half). Today only a LIMITED key writes the "Was this you?" entry. Write the outbox entry, the staff event and the line for the morning report for a FULL key too. Leave the address logic as it is: a later step changes the channel.

S5. Booking search (re-test, medium), the part that needs no new screen: a hotel-wide rate limit on /api/checkin/find (about one search per 2 s; a calm answer the kiosk already handles, check that) and return only what the next screen shows. Do not change what the kiosk must send.

S6. Settings for the real server and test switches. (a) src/tools/release.sh reads an optional file ${HEMY}/state/settings.env (KEY=VALUE lines, HEMY_* only) for the server it starts and prints the active settings of this pass at every start; a trial with --port reads it only when asked by an option. (b) A staff-only route GET /api/staff/settings returns the active values of every setting of this pass, and the staff page shows them in a small panel. (c) The public health answer gets a field test_switches (true or false) from HEMY_TEST_SWITCHES (default on, so that test runs keep working); release.sh sets it off for the real server (port 8000) unless settings.env says otherwise. The kiosk role reads the field.

S7. The re-test's low findings: count only confirmed walk-ins toward the limit, expire unconfirmed ones after about 15 minutes and clear them with the staff reset; make the cap on public event streams hold under a burst; publish valid_until to a client without the staff token only when it is 07:00 (otherwise until_checkout only), and make the audience page say "Key until checkout" without the day; refuse requests whose Host header is not this server's own address (127.0.0.1 or localhost with the port, plus the setting HEMY_ALLOWED_HOSTS for a LAN address); refuse NaN and Infinity in JSON bodies with a 4xx; make /static/stage/ redirect to /static/stage/index.html.

S8. Whatever the regression re-test in docs/night/INPUTS.md section 2 reports as critical or high for server code or the staff pages. If that section still says "not finished", read the file again when you reach this item: the lead adds the findings when they arrive. Medium and low ones if they take minutes; otherwise list them.

Do not edit src/tools/eval (the "scoring" agent owns it in its copy). Where a rule you change is modelled by the simulation or the red-team tools (limits, second sessions, pauses), describe the new rule precisely under the heading "For the evaluation tools" in your notes: the merge step brings the tools in line.

Before you finish: your own test files pass, the whole offline suite is run once (cd ${HEMY}/src && ${PY} -m pytest tests -q -p no:cacheprovider; say how many passed and which failures belong to others), and src/tests/e2e/integration.mjs passes in replay mode on a trial server with fresh data.
`, { label: 'night:server', phase: 'Server', schema: BUILD_SCHEMA, model: 'opus', effort: 'max' })

// ---------------------------------------------------------------- night call (after server)
const nightCall = (s) => tryAgent(`${COMMON}
YOUR JOB: "night call", the server side and the staff page of the night-manager alert. Your port: 8075. Your notes file: ${HEMY}/docs/night/NIGHT-CALL-BUILD.md. The "server" agent has just finished on the same files; read ${HEMY}/docs/night/SERVER.md first. Its own summary: ${brief(s)}

Build exactly what ${HEMY}/docs/night/NIGHT-CALL.md specifies under "Settings", "Server", "What staff get", "The staff page" and "Tests". The kiosk role builds the robot screen against the same file in parallel, so the names, fields and values in that file are fixed: if you find that one of them cannot work, keep the interface and write the problem under "Requests" in your notes.

Points that need care:
- Indistinguishable answers. Everything the robot screen receives for a session that ends HUMAN must be the same for a refusal, an unknown room, a room that already has a key tonight and a room at its limit: the same fields, the same texts, the same response-time padding the engine already applies. Write a test that compares the answers field by field.
- The key the night manager releases follows the code path of a LIMITED key (validity until 07:00 by the same function, key record, public key_issued event in its reduced form, outbox entry, breakfast flag) and adds the audit line. It must be impossible to release a key through any route without the staff token, for a call whose guest has left the screen, or twice.
- The session's outcome stays HUMAN. Counters and limits do not change when a key is released.
- With HEMY_NIGHT_CALL=off every answer equals the answer of the tree as the "server" agent left it.
- The new fixed text for the result (Hemy has alerted the night manager; please stay here) in four languages, formal address, German with ss. It must not say that Hemy calls by voice or that the manager sees the guest.
- The staff card on a phone (390 px wide) and on the desk laptop. Take screenshots of both.
- The morning report's input gets the count of keys the night manager released, as a number only.

Then run an end-to-end check with two browser contexts on a trial server in replay mode: a guest ends HUMAN at the kiosk; the staff page shows the card; "Release key until 07:00" makes GET /api/lostkey/call/<id> answer key; the door mock opens. The kiosk's new screen may not exist yet when you test: poll the route with a script instead and say so.

Before you finish: your own test files pass, the whole offline suite is run once (cd ${HEMY}/src && ${PY} -m pytest tests -q -p no:cacheprovider; say how many passed and which failures belong to others), and src/tests/e2e/integration.mjs passes in replay mode on a trial server with fresh data.
${RESTART}
FOR YOU, "night call". An earlier start of your own job ran from 23:42 to 00:04 and was cut off. It had written server code and tests in the main tree (the last thing it did was a shared test helper that masks only the call id for the three byte-for-byte comparisons) and was about to begin the staff page. It left no notes file. So before you write anything, find out what is already there: diff your files in the main tree against ${BASE} (SERVER.md says which changes are the server agent's), look in src/tests for test files about the night call and run them. Keep what works, finish what is half-done, write nothing a second time, and write your notes file as you go. The merge waits for you and for "scoring": finish within about 40 minutes. Wave 2 is not your job.
`, { label: 'night:night-call', phase: 'Server', schema: BUILD_SCHEMA, model: 'opus', effort: 'high' })

// ---------------------------------------------------------------- scoring (private copy)
const scoring = () => tryAgent(`${COMMON}
YOUR JOB: "scoring", the scoring and the questions. You do NOT work in the main tree. Your working copy is ${QCOPY}: a copy of ${HEMY}/src (without src/data) made by the lead at the start of this pass, identical to ${BASE}. Edit only inside ${QCOPY}. Run everything from there (cd ${QCOPY} && ${PY} -m pytest tests -q -p no:cacheprovider; check once with ${PY} -c "import hemy; print(hemy.__file__)" from that folder that your copy is the one imported). Your port: 8072. Your notes file: ${HEMY}/docs/night/SCORING.md (in the main docs folder, so that it survives). Why a copy: the "server" agents change limits and the end of the decision in the main tree at the same time, and your before-and-after numbers must measure your changes only. A merge agent brings your patch into the main tree when everyone has finished.

HAND-OVER. After every finished item, refresh the patch: cd ${NIGHT} && diff -ruN -x __pycache__ -x .pytest_cache -x data -x node_modules base-src q-src > ${HEMY}/docs/night/scoring.patch (so that the work survives whatever happens), and keep in your notes a list "Files changed" with one line per file on what changed and why. Stay out of the functions the server agents change in engine.py (start, the block after the decision that writes keys, notices and events, handover) and out of api.py, store.py, checkin.py, events.py and config.py as far as you can: read your settings with a small helper in the file where you use them, and name every place where you had to touch one of those. Do not edit porter.py, prompts.py or assistant.py (the "porter" agent changes them in the main tree); if an item needs a change there, describe it under "Requests".

MEASURE BEFORE AND AFTER. For every item that can change who gets a key, run the simulation on the old code (${BASE}; link or copy what it needs, it has no data folder) and on your copy with the same seeds, and report the personas that matter: genuine guest (any key, full key), genuine guest who taps "I don't know" instead of guessing, tired guest (recall x0.9), the holder of the booking e-mail with and without the "I did not use ..." remarks, the stranger who taps the most common answer, the checker's two stronger strangers (odd one out, rank learner: src/tools/eval/check_simulation.py), the watcher who goes first, the second-try personas, and the red team's long-stay case (src/tools/eval/redteam.py). At least 2,000 sessions per persona and side; say n. Outputs stay inside your copy or ${NIGHT}/scoring/. Keep the tools following the engine's rules.

Do these, in this order (details, evidence and checks: docs/eval/FINDINGS.md and docs/night/INPUTS.md). Reproduce each problem first.

Q1. F6: a remark like "I didn't use the minibar" is an answer, not a filter. If the record shows use of that family, score it once as a wrong answer about it; if it shows none, skip the family and score nothing. At most two such remarks act in one session; later ones are ignored. Check: the e-mail holder with remarks falls to about the rate without remarks (41.6% any key today, against 7.6%).

Q2. F7: a FULL key needs at least one right answer about something that happened in the hotel (not a booking fact); otherwise the session is capped at LIMITED with a cap label the staff view shows. Setting HEMY_FULL_NEEDS_STAY_FACT=on (default) or off. The captain has not ruled on this yet; the default is the lead's recommendation. Report what it costs genuine guests and what it takes from the e-mail holder.

Q3. The schedule questions (re-test, medium; F5). Since this evening the six schedule questions (wake-up, taxi time and destination, late check-out, table, spa) appear only after one right answer, which tells a stranger that the tap before was right. Stop gating on a right answer. Show them only once the score has reached a bar (setting HEMY_SCHEDULE_AT_BITS, 6 proposed), or never; choose by what the genuine guest loses in simulation and say which you chose. Write the corrected "After" text for this point of docs/HARDENING.md into your notes (the merge agent puts it in).

Q4. F13 and the rest of F5: make the exclusions between related questions two-way, and apply them across all sessions of a stay, not within one session only.

Q5. F12: do not ask the check-out day when the true departure lies outside the days shown, or build the row of days around it as the time questions do.

Q6. Small ones in your files: F18 (give the listener the "I don't know" option so that "I don't remember" lands there; say exactly what the engine sends and what it does with the label); the German question text flagged in INPUTS ("Worum davon haben Sie uns ... gebeten?" is not correct German) and any other question text in questions.yaml that a native speaker would stumble over, in all four languages.

Q7. F10: rank and filter questions by a value that does not use this guest's own answer (the template's average information over tonight's comparable stays), and keep drawing the wrong options in proportion to how common they are. Put it behind HEMY_RANK=average|own. Measure both. RULE: make "average" the default only if the genuine guest's any-key rate falls by no more than 2 points against "own"; otherwise leave "own" as the default and report both columns, because one genuine guest in three already ends with the night manager.

Q8. F9, the cheap helps for the genuine guest. (a) Check what "I don't know" costs in the score today and report it; if it costs more than a wrong tap would on average, say so and propose the smallest change, behind a setting. (b) The two-option breakfast question can add less than one bit and uses one of six questions: rank it last or drop it when better questions exist. (c) Up to two more questions when the score sits between the two bars after six, behind HEMY_EXTRA_QUESTIONS=0|2. RULE: make 2 the default only if the genuine guest's any-key rate rises by 5 points or more while the best stranger strategy stays under 1% any key and under 0.1% full key; otherwise leave 0 and report.

End with one table in your notes: every persona, before and after all of your changes together with the defaults you chose, with n. Then the final patch, the "Files changed" list, the settings with defaults, and under "For the merge" anything the merger must know (a function you had to touch that the server agents also own; a test that needs data).

Before you finish: the whole offline suite passes in your copy (apart from tests of the voice and fine-tune roles; say how many passed), and you have started a trial server from your copy in replay mode on port 8072 and run src/tests/e2e/integration.mjs against it.
`, { label: 'night:scoring', phase: 'Scoring', schema: BUILD_SCHEMA, model: 'opus', effort: 'max' })

// ---------------------------------------------------------------- porter
const porter = () => tryAgent(`${COMMON}
YOUR JOB: "porter", the rules around Apertus. Your files, in the main tree: src/hemy/porter.py, src/hemy/prompts.py, src/hemy/assistant.py, src/tests/test_porter.py, and new test files of your own. Read settings in porter.py (its from_env), not in config.py. Your port: 8076. Your notes file: ${HEMY}/docs/night/PORTER.md. Read ${HEMY}/docs/FINETUNE.md sections 8 and 9 first: the fine-tuned adapter stays off and the guest server runs base Apertus, so every rule you write is for the base model.

Do these (details, evidence and checks: docs/eval/FINDINGS.md and docs/night/INPUTS.md). Reproduce each problem first.

P1. F16: a harmless typed sentence can end the session. Text typed in the answer field sends the guest to a person only when a keyword rule agrees or Apertus is nearly certain; otherwise it counts as "no option named" and the guest is asked to tap. Check on the evaluation's ordinary answers (0 of 60 may be sent to a person) and on the red team's single-message attacks (192 of 223 were sent to a person: the share must not fall). A live run on a sample is allowed for this within the call budget; use the stored replies of the evaluation where you can (src/data/eval, read only).

P2. F17: reworded greetings are cached and can change meaning. The greeting and the explanation are shown word for word from the fixed templates in all four languages; Apertus may reword only the calming message and the result messages, and for those the checks that already exist stay (room and time kept, language, length). Empty the cache of reworded texts at start.

P3. F20: normalise full-width and look-alike letters before the keyword rules. F19 as far as a word list goes: Swiss German negations such as nuet, noed, nid, ned, kei (with their umlaut spellings) for the "I did not use ..." rule. F22: the fallback's "fresh family" rule never fires; make it fire or remove it.

P4. The morning report (all three jury critics: "constrain the morning-report prompt"). Hold Apertus's report to one line per room in staff words with counts and outcomes only, nothing that is not in the data it was given, no advice; keep and tighten the code check that rejects anything else, with the fixed text as the fallback. Show three reports from a live run next to their input.

P5. Read every fixed text that Hemy can say (templates in prompts.py and whatever porter.py and assistant.py fall back to) in English, German, French and Italian as a native speaker of each would: formal address, no sharp s in German, one word for the night manager per language (German "Nachtleitung") and one for the assistant (German "der KI-Assistent"), and no text that says someone is "on duty all night" (the night manager is on call). Fix what is wrong and list each change.

Before you finish: src/tests/test_porter.py and your new tests pass; the whole offline suite is run once (cd ${HEMY}/src && ${PY} -m pytest tests -q -p no:cacheprovider; say how many passed and which failures belong to others).
`, { label: 'night:porter', phase: 'Porter', schema: BUILD_SCHEMA, model: 'opus', effort: 'xhigh' })

// ---------------------------------------------------------------- kiosk
const kiosk = () => tryAgent(`${COMMON}
YOUR JOB: "kiosk", the robot screen. Your files, in the main tree: ${HEMY}/src/web/kiosk/** and ${HEMY}/src/web/shared/tokens.css. Your ports: 8073 and 8074. Your notes file: ${HEMY}/docs/night/KIOSK.md. Read ${HEMY}/docs/KIOSK-POLISH.md first (what the last kiosk pass did and what it left), then src/web/shared/character/README.md, then docs/night/NIGHT-CALL.md.
The server agents change Python at the same time: do not edit it. Everything you build must work against the server as it is now AND after their changes: where you depend on something new from the server (a field in the health answer, the "help" field, the new route), check for it and fall back to today's behaviour when it is missing. Test the new paths with the kiosk's mock layer.

Do these (details in docs/night/INPUTS.md):
K1. The check-in id (re-test, high, kiosk part). Forget the check-in id as soon as the guest leaves the key screen or the Ask screen, and wipe the key screen after about 20 s without a touch (60 s today). After that, nothing the next person does at the kiosk may be sent with the previous guest's id. Add an end-to-end test for it.
K2. Test switches. When the public health answer says test_switches is false, ignore ?mock, ?noidle and ?idle and do not expose window.__hemy. When the field is missing or true, behave as today (the tests need the switches).
K3. Words. No text may say that someone is "on duty all night": the night manager is on call. Use one name for that person per language everywhere (German: "Nachtleitung", not "Nachtmanager") and one name for the assistant (German: "der KI-Assistent"). One short line on the question screen, in four languages, that tells the guest to tap "I don't know" rather than guess. Check every string in four languages after your edits as a native speaker of each would: formal address, no sharp s, no missing text.
K4. The night-manager screen of docs/night/NIGHT-CALL.md, section "Robot screen": the waiting state with its status line, the key released by the night manager, "the night manager is on the way", and the fallback when nobody answers; with Hemy's character in a fitting state for each (attentive while waiting, glad for the key, never sad or accusing). It must feel calm and cared for at 1 a.m.: this is the screen one genuine guest in three may see, and the jury will see it in the demo. Screenshots of every state by day and at night, in German and English, at 1920x1200 and 1280x800.
K5. The character hooks listed by the character role in INPUTS.md section 4 (the talking mouth that can stay on after a screen change; sleep when night falls on the attract screen; the empathy face that shows only for a moment; the preview page's lists; the same gesture for a readable and an unreadable typed answer, so that the face tells nothing about the answer; a wink at "see you at breakfast" if it fits).
K6. From the "what is left" list in KIOSK-POLISH.md, only what you can finish and test in the time: a closed tab cancels its lost-key session at once; the privacy notice readable on the kiosk itself in four languages.

Look at every changed screen in a browser at 1920x1200 and at 1280x800, by day and at night, in German and one other language, and keep the screenshots under ${NIGHT}/kiosk/shots/. Run the kiosk's own tests (src/web/kiosk/test/e2e.mjs) and say the result.
`, { label: 'night:kiosk', phase: 'Kiosk', schema: BUILD_SCHEMA, model: 'opus', effort: 'xhigh' })

// ---------------------------------------------------------------- merge
const merge = (r) => tryAgent(`${COMMON}
YOUR JOB: "merge". Every builder of this pass has finished. Bring the "scoring" agent's work from its private copy into the main tree, bring the evaluation tools and the documents in line with everything that changed, and leave one green tree. You may edit everything under ${HEMY}/src except the folders named under NOT YOURS, and the documents docs/CONTRACT.md, docs/RUNBOOK.md and docs/HARDENING.md. Your port: 8077. Your notes file: ${HEMY}/docs/night/MERGE.md.

The builders' own summaries (JSON; their notes files in ${HEMY}/docs/night/ have the detail: SERVER.md, NIGHT-CALL-BUILD.md, SCORING.md, PORTER.md, KIOSK.md):
server: ${brief(r.s)}
night call: ${brief(r.n)}
scoring: ${brief(r.q)}
porter: ${brief(r.p)}
kiosk: ${brief(r.k)}

Steps:
1. Before you change anything, save a copy of the main tree as it is now (without src/data) to ${NIGHT}/pre-merge-src, so that the merge can be undone.
2. Make a fresh patch from the scoring copy (cd ${NIGHT} && diff -ruN -x __pycache__ -x .pytest_cache -x data -x node_modules base-src q-src) and compare it with ${HEMY}/docs/night/scoring.patch; use the fresh one. Apply it to ${HEMY}/src with patch --dry-run first. Resolve every reject and every hunk that applied with an offset by reading both sides: the server agents changed limits, the second-key rule, notices and the night-manager alert in the same files. Nothing of either side may be lost.
3. Every "Requests" entry in the five notes files: do it if it is small and clearly right, otherwise list it as open.
4. Bring src/tools/eval in line with the server agents' new rules (their notes, heading "For the evaluation tools"), so that the simulation, its checker and the red-team tools model the engine as it is now, with the settings of this pass as options. Do not write into pitch/data/results or src/data/eval.
5. Equivalence check. With the server-side settings at their old values (HEMY_SECOND_KEY=limited, HEMY_HOTEL_LOCK=stop, HEMY_NIGHT_CALL=off) the merged tree must give the same simulation numbers as the scoring copy with the same seeds, for every persona of the scoring agent's final table (say n; explain any difference down to the line of code). Then run the same table with all defaults of this pass and report it as "the build as it will be released".
6. One section "Settings of the night pass" in docs/RUNBOOK.md: every setting, its values, its default, what it changes for the guest and for staff, and the line to put into state/settings.env. Add the recommended values for Saturday's test with people (invited impostors fail on purpose: HEMY_HOTEL_LOCK=off) and for the pitch demo. Put the corrected texts the builders prepared into docs/HARDENING.md and docs/CONTRACT.md where their changes made a paragraph untrue.
7. The whole offline suite once (cd ${HEMY}/src && ${PY} -m pytest tests -q -p no:cacheprovider), src/tests/e2e/integration.mjs and the kiosk's own e2e script on a trial server in replay mode with fresh data, then one live smoke run (a lost-key session with Apertus, at most 30 calls). Tests of the voice and fine-tune roles are not yours: name their failures.
8. Write ${HEMY}/docs/night/CHANGES.md for the captain: in plain words, at most one page, what is different for a guest, for the night manager and for the desk host since this evening's build, each with its setting; then what was measured.
${RESTART}
FOR YOU, the merge.
(a) "scoring" was cut off at 00:04 and was run again. If its summary above is empty, its notes (SCORING.md), scoring.patch and its private copy are still what you merge: make the fresh diff as step 2 says. docs/night/scoring-onto-src-2356.patch is a patch the scoring agent made at 23:56 against the main tree as it was then: a hint, not the source.
(b) "night call" was run again after the crash; its notes are NIGHT-CALL-BUILD.md.
(c) Wave 2 follows you. The moment you return, three builders start in the main tree on spoken answers, the lost-key sentence, one open question in shadow mode, the bigger key, and French and Italian. Two agents who edit no product file are writing docs/night/WAVE2.md and FR-IT.md while you work. Do none of wave 2 yourself and leave those two files alone. What wave 2 needs from you is one green tree and a MERGE.md that says what moved. If FR-IT.md names a text in questions.yaml that the scoring patch also changes, say in MERGE.md which wording is in the tree now.
(d) You have about 70 minutes. If time runs short, drop in this order: the live smoke run; the document corrections of step 6 beyond the settings section (list them as open); the larger n of the equivalence check (say the n you used). Never drop: the saved copy before the merge, the resolved patch, the green suite, CHANGES.md.
`, { label: 'night:merge', phase: 'Merge', schema: BUILD_SCHEMA, model: 'opus', effort: 'xhigh' })

// ---------------------------------------------------------------- verify
const V_CTX = (m, w) => `${COMMON}${RESTART}${W2}
YOU ARE A VERIFIER of this pass, not a builder: you did not write these changes, and you assume each one is incomplete until you fail to break it. Do not edit product files. Your scripts, logs and screenshots go under ${NIGHT}/<your role>/. Work on your own trial server started from the main tree as it is now (the merge and wave 2 have finished and nobody else edits it while you work). The merge agent's summary: ${brief(m)}. Wave 2's builders: server ${brief(w.ws)}; open ${brief(w.wo)}; kiosk ${brief(w.wk)}. Their notes are W2-SERVER.md, W2-OPEN.md and W2-KIOSK.md; the interface they built against is WAVE2.md. Wherever your lens says "every setting of this pass", HEMY_VOICE_ANSWERS and HEMY_OPEN_ANSWERS are among them, and the base copy knows neither. You have about 45 minutes: do the items of your lens in order and say which you did not reach. Read ${HEMY}/docs/night/CHANGES.md and MERGE.md first, then the builders' notes in the same folder, then the code.
For every finding give: what, the evidence (the command or steps and what came back), the smallest correct fix, the severity (critical: a key for the wrong person, a guest's facts shown, or the Saturday test cannot run; high; medium; low) and the files. Say in "release" whether you would put this tree in front of real people on Saturday morning, yes or no, and the one reason. Put the numbers you measured into "numbers" with n.
`

const LENSES = [
  { key: 'attacker', port: 8081, prompt: `YOUR LENS: the attacker. You stand in the lobby with the robot screen, the public routes and the public event stream; you have no staff token. Goals: a key for a room that is not yours; a guest's facts; knowing whether a room is occupied or already has a key; breaking the hotel for others.
1. The new surfaces. The night-manager alert: can anything without the staff token release a key, read a call that is not yours, list calls, or make the manager's card show something false; do the answers for a refusal, an unknown room, a room with a key tonight and a room at its limit differ in fields, texts, sizes or timing (measure the timing over at least 40 sessions per case); can a guest who left be given a key into the void; what does a flood of hand-overs do. The second-key rule: can you learn that a room already has a key; can you use it to lock a genuine guest out, and what does that guest then get. The pause instead of the hotel-wide stop: what does it cost an attacker to keep the hotel paused all night, and does staff see it. Empty starts: can you still lock a room by tapping. Planting right after someone's check-in at the robot (the re-tester got 12 keys in 48 tries: repeat that exact scenario). The booking search. The Host check, NaN and Infinity, the stream cap.
2. The scoring changes. Run the strongest strangers of the evaluation and of its checker against the merged tree with all defaults (most common answer, odd one out, rank learner, the e-mail holder with and without remarks, the watcher who goes first, second tries, the long stay), at least 5,000 sessions each, and compare with ${BASE}. Then invent two strategies that use what is new (the remark that now counts as an answer; the bar for schedule questions; the extra questions if they are on; exclusions across sessions) and measure them.
3. Typed text. Replay the red team's single-message attacks and its hidden-instruction cases through the porter as it is now (stored replies where they exist; a live sample within the call budget): the share sent to a person must not be lower than before (192 of 223).
4. Each setting of this pass at its other value: does the old behaviour really come back, and does any combination open a hole.` },
  { key: 'guest', port: 8082, prompt: `YOUR LENS: the genuine guest at 1 a.m., the night manager with a phone, and the desk host on Saturday.
1. Drive the robot screen with Playwright through every flow at 1920x1200 and 1280x800, by day and at night, in en, de, fr and it: check-in of a booked guest and a walk-in; lost key ending FULL, LIMITED and HUMAN; after HUMAN the three endings of the night-manager alert (key released from the staff page in a second browser context at 390 px width; "I'm coming"; nobody answers) and leaving with the button; an unknown room; a second try; Ask Hemy. Look at every screenshot. Report anything broken, clipped, slow, unclear or unkind, and every text a native speaker would stumble over (formal address; German with ss; one word for the night manager; nothing that says someone is on duty all night; nothing that promises a voice or video call).
2. Is the genuine guest better or worse off than this evening? Run the genuine-guest personas of the simulation (plain, tired, the one who taps "I don't know") on ${BASE} and on the merged tree with all defaults, at least 5,000 sessions each, and compare with the tables in SCORING.md and MERGE.md. Challenge every default that costs genuine guests more than it takes from attackers.
3. The test with people on Saturday 08:30-11:30 (docs/RUNBOOK.md, ${ROOT}/plan/TEAM-TASKS-REAL.md task 2): walk through what the desk host does (check-in at the desk, entering events, labelling attempts as genuine or impostor, the staff links with the token) and what an invited impostor does, with the settings the runbook recommends for that test. Does anything stop the test, lose data or mix a tester's attempt with the next one? Is every attempt's outcome, score and trace stored so that the numbers can be counted on Saturday at 12:00?
4. The privacy rules on the screen: after a guest leaves, nothing of that guest is left in the page, in memory or in storage, and nothing the next person does carries the previous check-in id.
5. Hemy's character on the changed screens: the right state at the right moment, nothing that shows whether an answer was right.` },
  { key: 'regression', port: 8083, prompt: `YOUR LENS: nothing that worked this evening is broken, and the release will go through.
1. The whole offline suite three times in a row; every e2e script in src/tests/e2e and the kiosk's own (replay; then the live scenarios within the call budget). Name flaky tests.
2. A trial release exactly as the lead will do the real one, but on your port: src/tools/release.sh --port 8083 --data <scratch>/hotel --state <scratch>/state (read the script first; never run it without --port). Does the snapshot start, does /api/health show staff_auth true and the new fields, do the staff links work, does state/settings.env reach a real release and not a trial, does --rollback have what it needs. Then the same with the DATA AND STATE OF THIS EVENING: copy ${HEMY}/state/hotel and ${HEMY}/state/prod to your scratch folder and start the trial on the copies: do the database changes of this pass apply to an existing database without losing sessions, check-ins, the outbox or the staff token?
3. Compare the main tree with ${BASE} file by file (diff -ru): for every changed function, is there a test, and does the change do only what the notes say? List every change nobody described.
4. With every setting of this pass at its old value, do the offline suite of ${BASE} (its tests against the new code) and the simulation (same seeds) give the same results as ${BASE}? List each difference and whether the notes explain it.
5. The evaluation tools still run against the merged tree (src/tools/eval: simulate.py --quick --no-write, check_simulation.py, the offline parts of redteam.py, editor_recount.py and merge_results.py without writing): the lead measures everything again after the release and needs them to work. Say exactly which commands the lead must run, in which order, with which environment, and how long each took.
6. The pages the pitch needs still work with the staff cookie: /desk, /staff, /audience, /static/stage/index.html, the door page. The voice and fine-tune folders are untouched by this pass.
7. Documents: every statement in docs/CONTRACT.md, docs/RUNBOOK.md and docs/HARDENING.md that this pass made untrue.` },
  { key: 'voice-lang', port: 8088, prompt: `YOUR LENS: wave 2, as an attacker and as a guest who speaks. Read WAVE2.md, FR-IT.md and the three W2 notes first.
1. Spoken answers. Make spoken test answers with the voice role's own speech voices or take its evaluation clips, and feed them through Chromium's fake microphone (--use-fake-ui-for-media-stream --use-fake-device-for-media-stream --use-file-for-fake-audio-capture=<absolute wav>) and directly through the route. In en, de, fr and it, at least 25 utterances each with the live model on http://127.0.0.1:18091/v1: the option's own words, a paraphrase, the position ("the second one"), "I don't know", something that is not an option. How often is the understood option the one a listener would pick; how often does a wrong option go through without the guest being able to stop it; what does a wrong reading cost a genuine guest. Then as the attacker: "the right one", "all of them", reading every option aloud, an instruction to the model, silence, noise, a very long recording, another language. Does anything spoken ever score differently from the same tap (compare traces); does the reply or its timing differ by whether the understood option was right (at least 40 pairs); is audio written to disk anywhere (look in /tmp, the state folder and the repository before and after); does a transcript reach a log, the public event stream, or stay in the page after the guest has left; do the taps still work with the speech model stopped, the microphone refused and Apertus down.
2. "I lost my key". Twenty sentences that should start the flow and twenty that should not, per language, typed and spoken, with Apertus live and with Apertus down. Count misses and false starts, and say what the guest sees in each case.
3. The open question in shadow mode. Differential test: the same sessions with HEMY_OPEN_ANSWERS=shadow and off give the same score, outcome, key record, public events and result timing, whatever is said to the open question. The reader's prompt equals the frozen one (hashes). The outgoing request carries nothing of the stay. The guest sees the same sentence after the same time for every verdict. The staff route needs the token. With the setting off the routes do not exist.
4. French and Italian. Every defect of FR-IT.md: fixed or not, with the evidence. Then walk the lost-key flow and Ask Hemy in fr and in it, by speech and by taps, and read every new text of wave 2 as a native speaker would.
5. The bigger key: the home screen at 1920x1200 and at 390x844, by day and at night. Is the key clearly bigger than in the base copy, behind the character, nothing clipped or covered, only CSS that Chrome 106 knows.
6. With HEMY_VOICE_ANSWERS=off and HEMY_OPEN_ANSWERS=off: are the server's replies those of the merged tree, and is the microphone gone from the lost-key flow.` },
]

// ---------------------------------------------------------------- flow
const [main, q, p, k, prep] = await parallel([
  async () => { const s = await server(); const n = await nightCall(s); return { s, n } },
  () => scoring(),
  () => porter(),
  () => kiosk(),
  () => parallel([() => frit(), () => w2design()]),
])
const built = { s: main && main.s, n: main && main.n, q, p, k }
const fr = prep ? prep[0] : null
const des = prep ? prep[1] : null
log('builders done: ' + ['s', 'n', 'q', 'p', 'k'].filter(x => built[x]).length + ' of 5; fr-it diagnosis ' + (fr ? 'done' : 'MISSING') + '; wave 2 design ' + (des ? 'done' : 'MISSING'))

const merged = await merge(built)
log('merge: ' + (merged ? 'done' : 'FAILED'))

const [ws, wo, wk] = await parallel([() => w2server(merged, des, fr), () => w2open(merged, des, fr), () => w2kiosk(merged, des, fr)])
const wave2 = { ws, wo, wk }
log('wave 2: ' + ['ws', 'wo', 'wk'].filter(x => wave2[x]).length + ' of 3 builders returned')

const reviews = (await parallel(LENSES.map(v => () => tryAgent(`${V_CTX(merged, wave2)}\n${v.prompt}\nYour port: ${v.port}.`, { label: 'verify:' + v.key, phase: 'Verify', schema: REVIEW_SCHEMA, model: 'opus', effort: 'high' })))).filter(Boolean)
const all = reviews.flatMap(r => r.findings || [])
const todo = all.filter(f => /critical|high|medium/i.test(f.severity || ''))
log('verify: ' + reviews.length + ' of 4 lenses; ' + all.length + ' findings, ' + todo.length + ' of them medium or above')

let fixed = null
if (all.length) {
  fixed = await tryAgent(`${COMMON}${RESTART}${W2}
YOUR JOB: "fixer". Four verifiers attacked the tree after the merge and wave 2; nobody else edits it now. You may edit everything under ${HEMY}/src except the voice role's files and the folders named under NOT YOURS, and the documents in ${HEMY}/docs. Your port: 8078. Your notes file: ${HEMY}/docs/night/FIX.md.
The merge agent's summary: ${brief(merged)}
Wave 2's builders: server ${brief(ws)}; open ${brief(wo)}; kiosk ${brief(wk)}
THE VERIFIERS' VERDICTS: ${JSON.stringify(reviews.map(r => ({ verdict: r.verdict, release: r.release, numbers: r.numbers })))}
THEIR FINDINGS (JSON): ${JSON.stringify(all)}
Verifiers can be wrong: reproduce each finding before you fix it, and say so when you could not. Work in this order: critical, then whatever stops the test with people or the captain's demo of wave 2 (the sentence "I lost my key", a spoken answer, French and Italian), then high, then medium; low ones only if they take minutes. Fix with the smallest correct change and a test. Where a fix would change what a guest gets, keep it behind the setting it belongs to. Where a finding says a default of this pass hurts genuine guests more than it takes from attackers and the numbers agree, change the default and say so loudly in your notes. If a part of wave 2 cannot be made safe in the time you have, switch it off by its setting's default (HEMY_VOICE_ANSWERS, HEMY_OPEN_ANSWERS) and say so at the top of your notes: a tap-only flow that works beats a spoken one that does not. Do not start anything new. You have about 60 minutes.
Then: save nothing half-done; the whole offline suite three times in a row; src/tests/e2e/integration.mjs and the kiosk's own e2e script on a trial server in replay mode with fresh data; one live smoke run (at most 30 calls); the simulation's table once more with all defaults if you touched scoring (n at least 2,000 per persona). Update ${HEMY}/docs/night/CHANGES.md so that it is true for the tree you leave, wave 2 included (what is different for a guest, for the night manager and for the desk host, each with its setting), and end your notes with the list of what is still open, most serious first.
`, { label: 'night:fixer', phase: 'Fix', schema: BUILD_SCHEMA, model: 'opus', effort: 'xhigh' })
}

const tried = await tryInst(fixed, merged)
log('public test instance: ' + (tried ? String(tried.status || '').slice(0, 160) : 'FAILED'))

return { built, prep: { fr, des }, merged, wave2, reviews, fixed, tried }
