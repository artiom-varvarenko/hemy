#!/usr/bin/env bash
# Builds deploy/try-worker/deck-site/: the pitch deck as static files for the Worker (wrangler.jsonc "assets"),
# served by Cloudflare at https://hemy.vexeralabs.com/deck without the team machine.
#   deploy/try-worker/tools/deck_site.sh        then: (cd deploy/try-worker && npx wrangler deploy)
# The three folders keep their places next to each other (guide/, stage/, shared/), because the deck's files name
# each other by relative paths (../stage/deck.css, ../shared/character.js).
set -euo pipefail
H="$(cd "$(dirname "$0")/../../.." && pwd)"
OUT="$H/deploy/try-worker/deck-site"
rm -rf "$OUT"; mkdir -p "$OUT/deck"
rsync -a --delete "$H/src/web/guide/"  "$OUT/deck/guide/"
rsync -a --delete --exclude '*.mjs' "$H/src/web/stage/"  "$OUT/deck/stage/"
rsync -a --delete "$H/src/web/shared/" "$OUT/deck/shared/"
# shared/character.js asks for its drawing at the fixed address /static/shared/character/ (not beside itself): the same
# files are put there too, so that Hemy is drawn on the deck page without the team machine.
mkdir -p "$OUT/static/shared"
rsync -a --delete "$H/src/web/shared/character/" "$OUT/static/shared/character/"
# The results files quote the commands that produced them, with this machine's folder: the public copy names the
# project folder only.
find "$OUT/deck" -name '*.json' -print0 | xargs -0 sed -i -E "s#/home/[A-Za-z0-9._-]+/projects/hack-apertus-basel/hemy/#hemy/#g; s#/home/[A-Za-z0-9._-]+/#~/#g"
# The two-minute film (the hand-in's video link): https://hemy.vexeralabs.com/film plays it without a login.
if [ -r "$H/pitch/video/hemy-film.mp4" ]; then mkdir -p "$OUT/film"; cp -p "$H/pitch/video/hemy-film.mp4" "$OUT/film/hemy-film.mp4"; fi
cat > "$OUT/_headers" <<'HDR'
/deck/*
  X-Robots-Tag: noindex, nofollow
/static/shared/character/*
  X-Robots-Tag: noindex, nofollow
/film/*
  X-Robots-Tag: noindex, nofollow
HDR
echo "deck-site: $(find "$OUT" -type f | wc -l) files, $(du -sh "$OUT" | cut -f1); largest: $(find "$OUT" -type f -printf '%s %P\n' | sort -n | tail -1 | awk '{printf "%.1f MB %s", $1/1048576, $2}')"
if grep -rIl -E "/home/[A-Za-z0-9._-]+/" "$OUT" >/dev/null 2>&1; then echo "WARNING: a home folder path is still in:"; grep -rIl -E "/home/[A-Za-z0-9._-]+/" "$OUT" | head -5; fi
