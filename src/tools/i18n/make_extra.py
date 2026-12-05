#!/usr/bin/env python3
"""Build the robot page's extra screen languages: src/web/kiosk/strings.extra.js

    src/tools/i18n/make_extra.py            # from tools/i18n/kiosk.<lang>.json (and ask.<lang>.json when there)

Written Sat 5 Dec 2026 (the captain: "make the translation to all other languages ... and automatically translate
UI to the language"). These languages have no button in the language picker and are not in LANGS: the screen
changes to one when Hemy hears it or the guest picks it from the language list (the globe). A key that is missing
in a table is shown in English. A language whose file is missing, is not valid JSON or fails tools/i18n/check.py
(a missing key, different {placeholders}) is left out, and the screen then stays as it was for that language.

Sources of the translations: tools/i18n/extract_sources.sh writes source.kiosk.json; one translator per language
wrote kiosk.<lang>.json (AI translations, not read by a native speaker).
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / "web" / "kiosk" / "strings.extra.js"
SLOT = re.compile(r"\{(\w*)\}")

NAMES = {"es": "Español", "pt": "Português", "pl": "Polski", "tr": "Türkçe", "uk": "Українська"}
# wd / wds start with Sunday (JavaScript's getUTCDay). mo is only ever shown after a day number ("6 de diciembre",
# "6 grudnia", "6 грудня"), hence "de" in Spanish and Portuguese and the genitive in Polish and Ukrainian.
DATES = {
    "es": {"wd": ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"],
           "wds": ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"],
           "mo": ["de enero", "de febrero", "de marzo", "de abril", "de mayo", "de junio", "de julio", "de agosto",
                  "de septiembre", "de octubre", "de noviembre", "de diciembre"],
           "mos": ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sept", "oct", "nov", "dic"]},
    "pt": {"wd": ["domingo", "segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado"],
           "wds": ["dom", "seg", "ter", "qua", "qui", "sex", "sáb"],
           "mo": ["de janeiro", "de fevereiro", "de março", "de abril", "de maio", "de junho", "de julho", "de agosto",
                  "de setembro", "de outubro", "de novembro", "de dezembro"],
           "mos": ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]},
    "pl": {"wd": ["niedziela", "poniedziałek", "wtorek", "środa", "czwartek", "piątek", "sobota"],
           "wds": ["niedz.", "pon.", "wt.", "śr.", "czw.", "pt.", "sob."],
           "mo": ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września",
                  "października", "listopada", "grudnia"],
           "mos": ["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź", "lis", "gru"]},
    "tr": {"wd": ["Pazar", "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi"],
           "wds": ["Paz", "Pzt", "Sal", "Çar", "Per", "Cum", "Cmt"],
           "mo": ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım",
                  "Aralık"],
           "mos": ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]},
    "uk": {"wd": ["неділя", "понеділок", "вівторок", "середа", "четвер", "п’ятниця", "субота"],
           "wds": ["нд", "пн", "вт", "ср", "чт", "пт", "сб"],
           "mo": ["січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня", "жовтня",
                  "листопада", "грудня"],
           "mos": ["січ.", "лют.", "бер.", "квіт.", "трав.", "черв.", "лип.", "серп.", "вер.", "жовт.", "лист.", "груд."]},
}


def table(lang: str, name: str, src: dict) -> tuple[dict, list[str]]:
    """The checked table of one language for one source file: texts that fail a check are dropped (English then)."""
    f = HERE / f"{name}.{lang}.json"
    got = json.loads(f.read_text(encoding="utf-8"))
    out, dropped = {}, []
    for key, s in src.items():
        en = s["en"] if isinstance(s, dict) else s
        v = got.get(key)
        if not isinstance(v, str) or not v.strip() or sorted(SLOT.findall(en)) != sorted(SLOT.findall(v)):
            dropped.append(key)
            continue
        out[key] = v
    return out, dropped


def main() -> int:
    src = json.loads((HERE / "source.kiosk.json").read_text(encoding="utf-8"))
    ask_src = HERE / "source.ask.json"
    ask = json.loads(ask_src.read_text(encoding="utf-8")) if ask_src.exists() else {}
    tables, report = {}, []
    for lang in NAMES:
        if not (HERE / f"kiosk.{lang}.json").exists():
            report.append(f"{lang}: no kiosk.{lang}.json, left out")
            continue
        try:
            t, dropped = table(lang, "kiosk", src)
            if ask and (HERE / f"ask.{lang}.json").exists():
                t2, d2 = table(lang, "ask", ask)
                t.update(t2)
                dropped += d2
        except ValueError as e:
            report.append(f"{lang}: not valid JSON ({e}), left out")
            continue
        if len(t) < 0.9 * len(src):
            report.append(f"{lang}: only {len(t)} of {len(src)} texts pass the check, left out")
            continue
        tables[lang] = t
        report.append(f"{lang}: {len(t)} texts" + (f", in English: {', '.join(dropped)}" if dropped else ""))
    js = lambda v: json.dumps(v, ensure_ascii=False)   # noqa: E731
    lines = [
        "// GENERATED by src/tools/i18n/make_extra.py from src/tools/i18n/kiosk.<lang>.json: do not edit by hand.",
        "// Extra screen languages (AI translations, not read by a native speaker). No button in the language picker:",
        "// the screen changes to one when Hemy hears it or the guest picks it from the language list (the globe).",
        "// A key that is missing in a table is shown in English (strings.js t()).",
        f"export const EXTRA_LANGS = {js(list(tables))};",
        f"export const EXTRA_NAMES = {js({k: NAMES[k] for k in tables})};",
        "export const EXTRA_DATES = {",
        *[f"  {lang}: {js(DATES[lang])}," for lang in tables],
        "};",
        "export const EXTRA = {",
    ]
    for lang, t in tables.items():
        lines.append(f"  {lang}: {{")
        lines += [f"    {js(k)}: {js(v)}," for k, v in t.items()]
        lines.append("  },")
    lines.append("};")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(report))
    print(f"wrote {OUT} ({len(tables)} language(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
