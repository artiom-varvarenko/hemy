#!/usr/bin/env bash
# Writes the English (and German, as a second reference) source texts that the extra screen languages are
# translated from: tools/i18n/source.kiosk.json (the robot page, web/kiosk/strings.js) and
# tools/i18n/source.server.json (hemy/i18n.py tables and questions.yaml). Run from anywhere; rerun after texts change.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."     # src/
node -e '
const fs = require("fs"); const s = fs.readFileSync("web/kiosk/strings.js", "utf8");
const a = s.indexOf("const T = {"), b = s.indexOf("const IDX");
const T = eval("(" + s.slice(a + "const T = ".length, s.lastIndexOf("};", b) + 1) + ")");
const out = {}; for (const k of Object.keys(T)) out[k] = { en: T[k][0], de: T[k][1] };
fs.writeFileSync("tools/i18n/source.kiosk.json", JSON.stringify(out, null, 1) + "\n");
console.log("kiosk rows:", Object.keys(out).length);
'
../.venv/bin/python - <<'PY'
import importlib, json, pathlib, yaml
i = importlib.import_module("hemy.i18n")
out = {"text": {k: {"en": v["en"], "de": v.get("de")} for k, v in i.TEXT.items()},
       "text_evening": {k: {"en": v["en"], "de": v.get("de")} for k, v in i.TEXT_EVENING.items() if v != i.TEXT.get(k)},
       "id_labels": {k: {"en": v[0], "de": v[1]} for k, v in i.ID_LABELS.items()},
       "value_labels": {k: {"en": k, "de": v[0]} for k, v in i.VALUE_LABELS.items()},
       "en_labels": dict(i.EN_LABELS),
       "months": i._MONTHS["en"], "weekdays": i._WEEKDAYS["en"],
       "dayrel": {str(k): v[0] for k, v in i._DAYREL.items()}, "meal": {k: v[0] for k, v in i._MEAL.items()},
       "outlet_lower": {k: v[0] for k, v in i._OUTLET_LOWER.items()}, "and": i._AND["en"]}
q = yaml.safe_load(pathlib.Path("questions.yaml").read_text(encoding="utf-8"))
out["questions"] = {t["id"]: {"en": t["text"]["en"], "de": t["text"].get("de")} for t in q["templates"]}
pathlib.Path("tools/i18n/source.server.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("server:", {k: (len(v) if hasattr(v, "__len__") else 1) for k, v in out.items()})
PY
