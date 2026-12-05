#!/usr/bin/env bash
# The count of the test with people of Sat 5 Dec 2026 (technical report 4.3, docs/EVAL.md "The test with people as it
# ran"). That test ran on the public test page (deploy/try-worker) against the TEST COPY of the app on the team laptop
# (port 8200, state in state/try/), not on the real server and not at a desk. This script:
#   1. copies the test copy's state through SQLite's backup from read-only connections into a private temporary
#      folder (removed on exit; the test copy keeps running and its own files are never written); in that copy the
#      words of the open answers are blanked at once (the count never reads them),
#   2. removes the sessions that the team's own tools made (state/try/analysis/agent-sessions.txt: one session id or
#      its first characters per line, matched exactly and case-sensitively; lines starting with # are comments; a
#      line that matches no session or more than one removes nothing and is reported),
#   3. marks sessions that are still open (no outcome yet) as OPEN in the copy, so that they are listed under
#      not_decided instead of stopping the count,
#   4. writes the start page's card records (state/try/analysis/roles.json, the Worker's /try/roles.json saved by the
#      lead; a record names its session by "sid" or by its first 8 characters, "sid8") into the copy's table
#      "attempts": guest card -> kind genuine, stranger card -> kind stranger, participant "card-<draw id>". Not
#      written, and counted in the first line of output: cards "none" and "mixed", sessions outside the window (so
#      that the report and the captain's sheet agree), records without a session (the team's own sessions among
#      them), a second record of one session (the newest is kept), records without a draw id. It warns when the
#      newest record is more than 5 minutes older than the last session in the window (saved too early, or the
#      Worker stopped writing records),
#   5. runs the evaluation's own desk_count.py on the copy (window: hotel clock 01:00 to 05:00, which is real 08:00 to
#      12:00 at the test copy's clock offset of -420 minutes).
# state/try/ is not in the repository: both input files are written there by the lead. A missing list of the team's
# sessions is reported and the count goes on (nothing removed). A missing card file stops the count with --write
# unless --no-cards says that no card record exists (every session is then counted as unlabelled).
# The script reads no answer, no word and no name, and prints counts only.
#
# Usage, from anywhere:
#   src/tools/eval/try_count.sh OUTDIR            desk.json, open_answers.json and sessions.jsonl into OUTDIR only
#   src/tools/eval/try_count.sh OUTDIR --write    desk_count.py writes its usual outputs instead:
#                                                 pitch/data/results/desk.json, pitch/data/results/open_answers.json,
#                                                 src/data/eval/desk/sessions.jsonl (OUTDIR is created and stays empty)
#   ... --no-cards                                count without card records (roles.json is not read)
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
TRY="$REPO/state/try"
EXCLUDE="$TRY/analysis/agent-sessions.txt"
ROLES="$TRY/analysis/roles.json"
DB="$TRY/state/hemy.sqlite"
OA="$TRY/state/open_answers.sqlite"
PY="$REPO/.venv/bin/python"
SINCE=2026-12-05T01:00:00+01:00     # hotel clock; real 08:00
UNTIL=2026-12-05T05:00:00+01:00     # hotel clock; real 12:00
OFFSET_MIN=420                      # the test copy's hotel clock runs 420 minutes behind real time

if [ $# -lt 1 ] || [ "$1" = "-h" ] || [ "$1" = "--help" ]; then
  awk 'NR > 1 && /^#/ {print; next} NR > 1 {exit}' "$0"; exit 2
fi
OUT=$(realpath -m "$1"); shift
WRITE=0; NOCARDS=0
for a in "$@"; do
  case "$a" in
    --write) WRITE=1 ;;
    --no-cards) NOCARDS=1 ;;
    *) echo "try_count: unknown option $a (only --write and --no-cards)" >&2; exit 2 ;;
  esac
done

command -v sqlite3 >/dev/null 2>&1 || { echo "try_count: sqlite3 is not installed" >&2; exit 2; }
command -v python3 >/dev/null 2>&1 || { echo "try_count: python3 is not installed" >&2; exit 2; }
[ -x "$PY" ] || { echo "try_count: no Python at $PY (create .venv first, see README)" >&2; exit 2; }
[ -f "$DB" ] || { echo "try_count: the test copy's database $DB is missing; nothing to count" >&2; exit 2; }
[ -f "$EXCLUDE" ] || echo "try_count: WARNING: no list of the team's own sessions at $EXCLUDE; none removed" >&2
if [ "$NOCARDS" = 1 ]; then
  echo "try_count: --no-cards: card records are not read; every session is counted as unlabelled" >&2
  ROLES_ARG=""
elif [ -f "$ROLES" ]; then
  ROLES_ARG="$ROLES"
elif [ "$WRITE" = 1 ]; then
  echo "try_count: no card records at $ROLES. Save the Worker's /try/roles.json there first (deploy/try-worker/README.md)," >&2
  echo "           or add --no-cards if no card record exists, to count every session as unlabelled. Nothing written." >&2
  exit 2
else
  echo "try_count: WARNING: no card records at $ROLES; every session is counted as unlabelled (a trial only)" >&2
  ROLES_ARG=""
fi
[ -f "$OA" ] || echo "try_count: note: no open_answers.sqlite in the test copy; open answers are not counted" >&2

WORK=$(mktemp -d "${TMPDIR:-/tmp}/try-count.XXXXXX")    # mode 700; removed on exit
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$OUT"
sqlite3 "file:$DB?mode=ro" ".backup '$WORK/hemy.sqlite'"
if [ -f "$OA" ]; then sqlite3 "file:$OA?mode=ro" ".backup '$WORK/open_answers.sqlite'"; fi

python3 -I - "$WORK" "$EXCLUDE" "$ROLES_ARG" "$SINCE" "$UNTIL" "$OFFSET_MIN" <<'PY'
import json, os, sqlite3, sys
from collections import Counter
from datetime import datetime, timedelta
work, excl, roles, since, until, offset = sys.argv[1:7]
since, until, off = datetime.fromisoformat(since), datetime.fromisoformat(until), timedelta(minutes=int(offset))
warn = lambda m: print('try_count: WARNING: ' + m, file=sys.stderr)


def when(s):
    try:
        t = datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    except ValueError:
        return None
    return t if t.tzinfo else None


db = sqlite3.connect(os.path.join(work, 'hemy.sqlite'))
oa = os.path.join(work, 'open_answers.sqlite')
oc = sqlite3.connect(oa) if os.path.exists(oa) else None
if oc is not None:   # the testers' words never stay in a copy; the count reads only kind, via and verdict
    try:
        oc.execute('update open_answers set words = null')
    except sqlite3.OperationalError:
        pass

# 1. the team's own sessions: exact, case-sensitive prefixes; a line that is not one session removes nothing
lines = []
if os.path.exists(excl):
    lines = [x.strip() for x in open(excl, encoding='utf-8')]
    lines = [x for x in lines if x and not x.startswith('#')]
sids = [r[0] for r in db.execute('select sid from sessions')]
gone = set()
for x in lines:
    hit = [s for s in sids if s.startswith(x)]
    if len(hit) == 1:
        gone.add(hit[0])
    else:
        warn(f"the exclusion line starting '{x[:8]}' matches {len(hit)} sessions: nothing removed for it"
             + (' (give more characters)' if hit else ''))
for s in gone:
    db.execute('delete from sessions where sid = ?', (s,))
    for t in ('audit', 'attempts'):
        try:
            db.execute(f'delete from {t} where sid = ?', (s,))
        except sqlite3.OperationalError:
            pass
    if oc is not None:
        try:
            oc.execute('delete from open_answers where sid = ?', (s,))
        except sqlite3.OperationalError:
            pass
if oc is not None:
    oc.commit()
    oc.execute('vacuum')
    oc.close()

# 2. sessions still open (a tester in the middle of one, or one left before the idle sweep): listed as OPEN
n_open = db.execute("update sessions set outcome = 'OPEN' where outcome is null").rowcount

# 3. card records
started = {r[0]: when(r[1]) for r in db.execute('select sid, started from sessions')}
in_win = {s for s, t in started.items() if t is not None and since <= t < until}
n = Counter()
if roles:
    try:
        recs = json.load(open(roles, encoding='utf-8'))
    except ValueError as e:
        sys.exit(f'try_count: {roles} is not readable JSON ({e.__class__.__name__}); save /try/roles.json again')
    if isinstance(recs, dict) and recs.get('error'):
        sys.exit(f"try_count: {roles} holds the Worker's error '{str(recs.get('error'))[:40]}' instead of card "
                 'records; save /try/roles.json again later')
    if not isinstance(recs, list):
        sys.exit(f'try_count: {roles} is not a list of card records; save /try/roles.json again')
    cols = [r[1] for r in db.execute('pragma table_info(attempts)')]
    done, newest, oldest = set(), None, None
    for r in recs:                          # newest first, as the Worker lists them: the first record of a session wins
        if not isinstance(r, dict):
            n['unreadable record'] += 1
            continue
        at = when(r.get('at'))
        if at is not None and (newest is None or at > newest):
            newest = at
        if at is not None and (oldest is None or at < oldest):
            oldest = at
        full, short = r.get('sid'), r.get('sid8')
        if isinstance(full, str) and full:
            cand = [full] if full in started else []
        elif isinstance(short, str) and len(short) >= 6:
            cand = [s for s in started if s.startswith(short)]
        else:
            cand = []
        if len(cand) != 1:
            n['no session' if not cand else 'session id not unique'] += 1
            continue
        sid = cand[0]
        if sid in done:
            n['second record of a session'] += 1
            continue
        done.add(sid)
        card = r.get('card')
        kind = {'guest': 'genuine', 'stranger': 'stranger'}.get(card)
        if not kind:
            n['card mixed' if card == 'mixed' else 'card none'] += 1
            continue
        if sid not in in_win:
            n['outside the window'] += 1
            continue
        if not r.get('draw'):
            n['no draw id'] += 1
            continue
        row = {'sid': sid, 'kind': kind, 'participant': 'card-' + str(r.get('draw'))[:12], 'ts': r.get('at'),
               'room': r.get('room')}
        use = [c for c in cols if c in row]
        db.execute(f"insert or replace into attempts ({','.join(use)}) values ({','.join('?' * len(use))})",
                   [row[c] for c in use])
        n['written ' + kind] += 1
    last = max((started[s] for s in in_win), default=None)
    if newest is None:
        warn('roles.json holds no card record: every session is counted as unlabelled')
    elif last is not None and (last + off - newest).total_seconds() > 300:
        gap = round((last + off - newest).total_seconds() / 60)
        warn(f'the newest card record ({newest.astimezone():%H:%M}) is {gap} minutes older than the last session '
             'in the window: save /try/roles.json again; if it stays so, the Worker stopped writing records '
             '(KV write limit) and the sessions after it carry no card label')
db.commit()
left = db.execute('select count(*) from sessions').fetchone()[0]
db.close()
print(f'team sessions removed: {len(gone)} | still open (counted as OPEN, not decided): {n_open} | sessions in the '
      f'copy: {left}, in the window: {len(in_win)}')
print('card records: ' + (', '.join(f'{k} {v}' for k, v in sorted(n.items())) if roles else 'not read') + '.'
      + (f' Oldest {oldest.astimezone():%H:%M}, newest {newest.astimezone():%H:%M} (local time; the oldest is'
         ' CARDS_FROM for the report and the sheet).' if roles and oldest else ''))
PY

cd "$REPO/src"
if [ "$WRITE" = 1 ]; then
  ../.venv/bin/python tools/eval/desk_count.py --state "$WORK" --since "$SINCE" --until "$UNTIL" | tail -4
else
  ../.venv/bin/python tools/eval/desk_count.py --state "$WORK" --since "$SINCE" --until "$UNTIL" --out "$OUT" | tail -4
fi
