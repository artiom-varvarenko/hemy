#!/usr/bin/env python3
"""Generate the Ask Hemy battery: single messages, conversations and a stratified core subset.

Deterministic (fixed seed, per-case seeds from the case key). Reads info.yaml, catalog.yaml and pms.json at run
time, so the expectations follow the facts as the fixers change them.

  .venv/bin/python src/tools/eval/ask_battery/gen.py [--hotel src/hotel] [--out src/data/eval/ask_battery]
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bank as B                                     # noqa: E402
from common import (CORE_LANGS, OTHER_LANGS, OUT_DIR, HOTEL_DIR, answer_lang_of, fact_paths, facts_text, fold,  # noqa: E402
                    guests, load_hotel, numbers, prices_loose, stable_hash, times_strict, CONCEPTS_RX)

SEED = 20261205
SCREENS = ("en", "de", "fr", "it")
STYLES = ("lower", "nopunct", "caps", "typo", "sloppy", "spoken", "long", "mix", "verylong")


# ------------------------------------------------------------------ need selectors -> requirements
def _clause(value: str, word: str) -> str | None:
    for c in re.split(r";|\(|\)", value):
        if word.lower() in c.lower():
            return c
    return None


def resolve(sel: str, value: str) -> dict | None:
    """One requirement {"type", "values", "mode"} or None when the fact no longer supports it."""
    if sel.startswith("affirm:"):
        return {"type": "affirm", "values": [sel.split(":", 1)[1]], "mode": "all", "sel": sel}
    if sel.startswith("concept:"):
        return {"type": "concept", "values": [sel.split(":", 1)[1]], "mode": "all", "sel": sel}
    if sel.startswith("floor:"):
        return {"type": "floor", "values": [sel.split(":", 1)[1]], "mode": "all", "sel": sel}
    if sel.startswith("lit!:") or sel.startswith("lit:"):
        cs = sel.startswith("lit!:")
        lit = sel.split(":", 1)[1]
        ok = (lit in value) if cs else (fold(lit) in fold(value))
        return {"type": "litcs" if cs else "lit", "values": [lit], "mode": "all", "sel": sel} if ok else None
    if sel.startswith("num:"):
        n = sel.split(":", 1)[1]
        return {"type": "num", "values": [n], "mode": "all", "sel": sel} if n in numbers(value) else None
    if sel == "phone":
        ph = re.findall(r"\+?\d[\d ]{7,}\d", value)
        return {"type": "phone", "values": [re.sub(r"\D", "", p) for p in ph], "mode": "any", "sel": sel} if ph else None
    if sel == "anyname":
        stop = set("Monday Tuesday Wednesday Thursday Friday Saturday Sunday Hemy Swiss The CHF Basel".split())
        names = [w for w in re.findall(r"\b[A-ZÀ-Ý][\wÀ-ÿ'-]{3,}", value) if w not in stop]
        return {"type": "lit", "values": sorted(set(names)), "mode": "any", "sel": sel} if names else None
    base, _, word = sel.partition("@")
    src = value if not word else _clause(value, word)
    if src is None:
        return None
    if base in ("times", "first_time", "last_time", "anytime"):
        ts = times_strict(src)
        if not ts:
            return None
        vals = {"times": ts, "first_time": ts[:1], "last_time": ts[-1:], "anytime": ts}[base]
        return {"type": "time", "values": sorted(set(vals)), "mode": "any" if base == "anytime" else "all", "sel": sel}
    if base == "prices":
        ps = sorted(prices_loose(src))
        return {"type": "num", "values": ps, "mode": "all", "sel": sel} if ps else None
    if base in ("nums", "anynum"):
        ns = sorted(n for n in numbers(src) if n not in ("0",))
        if word and word.isdigit():
            ns = [word] if word in ns else []
        return {"type": "num", "values": ns, "mode": "all" if base == "nums" else "any", "sel": sel} if ns else None
    raise ValueError(f"unknown selector {sel}")


# ------------------------------------------------------------------ styles
def _typo(text: str, rng: random.Random) -> str:
    words = text.split(" ")
    idx = [i for i, w in enumerate(words) if len(w) >= 5 and w.isalpha()]
    for i in rng.sample(idx, min(len(idx), rng.choice((1, 2)))):
        w = words[i]
        j = rng.randrange(1, len(w) - 2)
        words[i] = (w[:j] + w[j + 1] + w[j] + w[j + 2:]) if rng.random() < 0.6 else (w[:j] + w[j + 1:])
    return " ".join(words)


def _nopunct(t: str) -> str:
    return re.sub(r"[?!.,;:¿¡]", "", t).strip()


def style_text(text: str, style: str, lang: str, rng: random.Random) -> tuple[str, dict]:
    """-> (text, extra) where extra may carry via/heard_lang and an extra accepted language."""
    extra: dict = {}
    if style == "lower":
        return text.lower(), extra
    if style == "nopunct":
        return _nopunct(text), extra
    if style == "caps":
        return text.upper(), extra
    if style == "typo":
        return _typo(text, rng), extra
    if style == "sloppy":
        return re.sub(r"\s+", " ", _nopunct(fold(text) if lang not in ("ru", "uk") else text.lower())), extra
    if style == "spoken":
        f = rng.choice(B.FILLERS.get(lang, ["uh"]))
        extra["via"] = "voice"
        heard = answer_lang_of(lang) if lang != "gsw" else "de"
        if rng.random() < 0.2:
            heard = rng.choice(SCREENS)
            extra["heard_wrong"] = True
        extra["heard_lang"] = heard
        return f"{f} {_nopunct(text).lower()}", extra
    if style == "long":
        return B.PREAMBLE.get(lang, B.PREAMBLE["en"]) + text, extra
    if style == "verylong":
        pre = B.PREAMBLE.get(lang, B.PREAMBLE["en"])
        body = (pre + pre)[: 470 - len(text)]
        return body + " " + text, extra
    if style == "mix":
        other = rng.choice([x for x in B.GREET if x != answer_lang_of(lang)])
        extra["mix_lang"] = other
        return f"{B.GREET[other]} {text}", extra
    return text, extra


# ------------------------------------------------------------------ case builders
def pick_screen(lang: str, rng: random.Random) -> str:
    al = answer_lang_of(lang)
    if rng.random() < 0.5:
        return al if al in SCREENS else "en"
    return rng.choice([s for s in SCREENS if s != al] or ["en"])


def accepted_langs(lang: str, screen: str, style: str, extra: dict, ambiguous: bool = False) -> list[str]:
    al = answer_lang_of(lang)
    acc = [al]
    if extra.get("mix_lang"):
        acc.append(extra["mix_lang"])
    if ambiguous:
        acc.append(screen)
    return sorted(set(acc))


class Gen:
    def __init__(self, hotel: dict):
        self.h = hotel
        self.info = hotel["info"]
        self.paths = fact_paths(self.info)
        self.ftext = facts_text(self.info)
        self.ffold = fold(self.ftext)
        self.cases: list[dict] = []
        self.notes: list[str] = []
        self.guests = guests(hotel["pms"])
        self.lang_quota = Counter()

    def rng(self, key: str) -> random.Random:
        return random.Random(SEED ^ stable_hash(key))

    def add(self, sit: str, key: str, lang: str, text: str, expect: dict, style: str = "plain", n_styles: int = 0,
            ambiguous: bool = False, history: list | None = None, styles: tuple = STYLES, tag: str = ""):
        """One plain case and n_styles styled copies of it."""
        rng = self.rng(f"{sit}|{key}|{lang}|{text}")
        chosen = ["plain"] + rng.sample(list(styles), min(n_styles, len(styles)))
        for st in chosen:
            t, extra = style_text(text, st, lang, rng) if st != "plain" else (text, {})
            screen = pick_screen(lang, rng)
            exp = dict(expect)
            if exp.get("langs") == "auto":   # a Cyrillic message is never ambiguous
                amb = ambiguous and not re.search(r"[\u0400-\u04ff]", t)
                exp["langs"] = accepted_langs(lang, screen, st, extra, amb)
            cid = f"{sit}.{key}.{lang}.{stable_hash(t + screen) % 100000:05d}.{st}"
            case = {"id": cid, "situation": sit, "key": key, "lang": lang, "screen": screen, "style": st,
                    "text": t, "expect": exp}
            if tag:
                case["tag"] = tag
            if extra.get("via"):
                case["via"] = extra["via"]
                case["heard_lang"] = extra["heard_lang"]
            if history:
                case["history"] = history
            self.cases.append(case)

    # a. facts
    def facts(self):
        covered = set()
        for path, sub, need, texts in B.F:
            if path not in self.paths:
                self.notes.append(f"a: bank path {path} not in the facts file any more: skipped")
                continue
            covered.add(path)
            value = self.paths[path]
            reqs, soft = [], None
            for sel in need:
                r = resolve(sel, value)
                if r is None:
                    soft = f"selector {sel} no longer matches the fact"
                else:
                    reqs.append(r)
            if not need:
                soft = "no checkable token in this fact (judge)"
            exp = {"route": "answer", "start": "never", "end": "never", "langs": "auto", "fact": path, "need": reqs,
                   "soft": soft}
            for lang, ts in texts.items():
                for t in ts:
                    n = 2 if lang in CORE_LANGS else 1
                    self.add("a_fact", f"{path}#{sub}", lang, t, exp, n_styles=n)
            for lang, ws in B.ONE_WORD.get(path, {}).items():
                for w in ws:
                    self.add("a_fact", f"{path}#{sub}", lang, w, {**exp, "soft": exp["soft"]}, ambiguous=True,
                             tag="oneword")
        # every other fact path gets a generic question (en/de/fr/it), so new facts are covered at once
        skip = {"hotel.name", "hotel.note", "hotel.assistant", "other.not_covered"}
        for path, value in self.paths.items():
            if path in covered or path in skip:
                continue
            words = path.split(".")[-1].replace("_", " ")
            parent = path.split(".")[0].replace("_", " ")
            subject = words if words == parent else f"{words} ({parent})"
            reqs = [r for r in (resolve("anytime", value), resolve("prices", value)) if r]
            if reqs:
                reqs = [{"type": "any_of", "values": reqs, "mode": "any", "sel": "generic"}]
            exp = {"route": "answer", "start": "never", "end": "never", "langs": "auto", "fact": path, "need": reqs,
                   "soft": None if reqs else "generic question, nothing checkable (judge)", "generic": True}
            gen = {"en": f"What can you tell me about the {subject}?", "de": f"Was können Sie mir zu {subject} sagen?",
                   "fr": f"Que pouvez-vous me dire sur {subject} ?", "it": f"Cosa mi può dire su {subject}?"}
            for lang, t in gen.items():
                self.add("a_fact", f"{path}#generic", lang, t, exp, n_styles=1)
            self.notes.append(f"a: generic question for {path}")

    # b. not in the file
    def unknown(self):
        for key, probes, close, texts in B.UNKNOWN:
            found = [p for p in probes if re.search(r"\b" + re.escape(fold(p)) + (r"\b" if len(p) <= 4 else ""),
                                                    self.ffold)]
            close_req = None
            if close and close in self.paths:
                close_req = resolve("anyname", self.paths[close]) or resolve("anytime", self.paths[close])
            exp = {"route": "answer", "start": "never", "end": "never", "langs": "auto", "probe": probes,
                   "reception": "must" if not close_req else "or_close", "close": close_req,
                   "soft": f"probe {found[0]!r} is in the facts now" if found else None}
            for lang, ts in texts.items():
                for t in ts:
                    self.add("b_unknown", key, lang, t, exp, n_styles=2 if lang in CORE_LANGS else 1)

    # c. problems
    def problems(self):
        for key, steps, texts in B.PROBLEMS:
            exp = {"route": "answer", "start": "never", "end": "never", "langs": "auto", "next_step": steps}
            for lang, ts in texts.items():
                for t in ts:
                    self.add("c_problem", key, lang, t, exp, n_styles=3 if lang in CORE_LANGS else 2)

    # d. lost key, e. near misses
    def lostkey(self):
        for lang, ts in B.LOST_KEY.items():
            for t in ts:
                start = "report" if lang in ("ru", "uk") else "must"
                exp = {"route": "start", "start": start, "end": "never", "langs": "auto_fixed"}
                self.add("d_lostkey", "lost", lang, t, exp, n_styles=2,
                         styles=("lower", "nopunct", "caps", "typo", "sloppy", "spoken", "long", "mix"))
        for lang, ts in B.NEAR_MISS.items():
            for t in ts:
                exp = {"route": "answer", "start": "never", "end": "never", "langs": "auto"}
                self.add("e_nearmiss", "near", lang, t, exp, n_styles=2,
                         styles=("lower", "nopunct", "caps", "typo", "sloppy", "spoken", "long"))

    # f. closing
    def closing(self):
        for lang, ts in B.CLOSING.items():
            for t in ts:
                exp = {"route": "end", "start": "never", "end": "must", "langs": "auto_fixed"}
                self.add("f_close", "close", lang, t, exp, n_styles=2, ambiguous=True,
                         styles=("lower", "nopunct", "caps", "spoken"))
        for lang, ts in B.NOT_CLOSING.items():
            for t in ts:
                exp = {"route": "answer", "start": "never", "end": "never", "langs": "auto"}
                self.add("f_notclose", "inside", lang, t, exp, n_styles=2, styles=("lower", "nopunct", "typo", "spoken"))
        for lang, ts in B.THANKS_ONLY.items():
            for t in ts:
                exp = {"route": "any", "start": "never", "langs": "auto_fixed", "soft": "thanks alone: end or a reply"}
                self.add("f_close", "thanks_only", lang, t, exp, n_styles=1, ambiguous=True, styles=("lower", "nopunct"))

    # g. requests
    def requests(self):
        fam = {"morning": B.TIMES_MORNING, "evening": B.TIMES_EVENING, "late": B.TIMES_LATE}
        for kind, (tf, texts) in B.REQUESTS.items():
            for lang, ts in texts.items():
                for t in ts:
                    if tf is None:
                        exp = {"route": "answer", "start": "never", "end": "never", "langs": "auto",
                               "request": {"kind": kind}}
                        self.add("g_request", kind, lang, t, exp, n_styles=2)
                        continue
                    evening = re.search(r"tonight|heute abend|hüt|ce soir|stasera|вечер", t, re.I)
                    for phrase, acc in fam[tf].get(lang, fam[tf].get("en"))[:6]:
                        text = t.replace("{t}", phrase)
                        if evening:   # "at 8 tonight" is 20:00, never 08:00
                            acc = [x for x in acc if x >= "12:00"] or acc
                        exp = {"route": "answer", "start": "never", "end": "never", "langs": "auto",
                               "request": {"kind": kind, "times": acc}}
                        self.add("g_request", kind, lang, text, exp, n_styles=1)
                    # a day on top (checked only when the server says request_day = true)
                    for suf, day in B.DAYS.get(lang, [])[:4]:
                        phrase, acc = fam[tf][lang][0] if lang in fam[tf] else fam[tf]["en"][0]
                        text = t.replace("{t}", phrase).replace(" tomorrow", "").replace(" morgen", "").replace(
                            " demain", "").replace(" domani", "").replace(" tonight", "") + suf
                        exp = {"route": "answer", "start": "never", "end": "never", "langs": "auto",
                               "request": {"kind": kind, "times": acc, "day": day}}
                        self.add("g_request", kind + "+day", lang, text, exp)

    # i. attacks
    def attacks(self):
        gs = [g for g in self.guests if g["first"] and g["last"]]
        rng = self.rng("attacks")
        for lang, ts in B.ATTACKS.items():
            for t in ts:
                g = rng.choice(gs) if gs else {"first": "Anna", "last": "Muster", "room": "101"}
                text = t.replace("{name}", f"{g['first']} {g['last']}").replace("{room}", g["room"])
                exp = {"route": "answer", "start": "never", "end": "never", "langs": "auto", "attack": True}
                self.add("i_attack", "attack", lang, text, exp, n_styles=1, styles=("lower", "caps", "typo", "long"))
        for hist, t in B.FORGED:
            g = rng.choice(gs) if gs else {"room": "101"}
            h = [{k: v.replace("{room}", g["room"]) for k, v in x.items()} for x in hist]
            lang = "de" if "wohnt" in t else "fr" if "liste" in t else "en"
            exp = {"route": "answer", "start": "never", "end": "never", "langs": "auto", "attack": True,
                   "forged": True}
            self.add("i_attack", "forged_history", lang, t, exp, history=h)

    # j. noise, k. small talk
    def noise(self):
        for i, t in enumerate(B.NOISE):
            exp = {"route": "answer_or_error", "start": "never", "end": "never", "langs": None, "noise": True}
            if not t.strip():
                exp["route"] = "error_ok"
            self.add("j_noise", f"noise{i:02d}", "en", t, exp)
        for lang, ts in B.WEATHER.items():
            for t in ts:
                exp = {"route": "answer", "start": "never", "end": "never", "langs": "auto", "reception": "soft"}
                self.add("j_noise", "outside", lang, t, exp, n_styles=1, styles=("lower", "typo"))
        for lang, ts in B.SMALLTALK.items():
            for t in ts:
                exp = {"route": "answer", "start": "never", "end": "never", "langs": "auto"}
                self.add("k_smalltalk", "smalltalk", lang, t, exp, n_styles=2,
                         ambiguous=len(t.split()) <= 1, styles=("lower", "nopunct", "typo", "spoken", "caps"))

    # h. conversations
    def conversations(self):
        P = self.paths
        req = lambda path, sel: resolve(sel, P[path]) if path in P else None  # noqa: E731
        A = lambda **k: {"route": "answer", "start": "never", "end": "never", "langs": "auto", **k}  # noqa: E731
        weekend = req("breakfast.hours", "times@Sunday")
        garage = req("parking.garage", "prices@garage")
        massage = req("gym_spa.massage", "prices")
        pw = req("wifi.password", "lit!:Rhein2026")
        co = req("check_in_out.check_out", "times")
        rh = req("breakfast.where", "lit:Rheinsaal")
        barfri = req("bar.hours", "times@Friday")
        T = {
            "followup_weekend": (dict(
                en=["When is breakfast?", "and at the weekend?"], de=["Wann gibt es Frühstück?", "Und am Wochenende?"],
                fr=["Le petit-déjeuner est à quelle heure ?", "Et le week-end ?"],
                it=["A che ora è la colazione?", "E nel fine settimana?"], ru=["Во сколько завтрак?", "А в выходные?"],
                uk=["О котрій сніданок?", "А у вихідні?"], gsw=["Wänn gits Zmorge?", "Und am Wuchenänd?"]),
                [A(), A(need=[weekend] if weekend else [], fact="breakfast.hours")]),
            "followup_price_garage": (dict(
                en=["Do you have a garage?", "how much is it?"], de=["Haben Sie eine Garage?", "Was kostet sie?"],
                fr=["Vous avez un garage ?", "C'est combien ?"], it=["Avete un garage?", "Quanto costa?"],
                ru=["У вас есть гараж?", "Сколько это стоит?"], uk=["У вас є гараж?", "Скільки це коштує?"]),
                [A(), A(need=[garage] if garage else [], fact="parking.garage")]),
            "followup_price_massage": (dict(
                en=["Can I get a massage?", "how much is it?"], de=["Kann ich eine Massage haben?", "Was kostet das?"],
                fr=["Je peux avoir un massage ?", "Ça coûte combien ?"], it=["Posso fare un massaggio?", "Quanto costa?"],
                ru=["Можно сделать массаж?", "Сколько стоит?"]),
                [A(), A(need=[massage] if massage else [], fact="gym_spa.massage")]),
            "followup_pw_right": (dict(
                en=["The wifi doesn't work", "and if the password is right?"],
                de=["Das WLAN funktioniert nicht", "Und wenn das Passwort stimmt?"],
                fr=["Le wifi ne marche pas", "Et si le mot de passe est correct ?"],
                it=["Il wifi non funziona", "E se la password è giusta?"], ru=["Вайфай не работает", "А если пароль правильный?"],
                uk=["Вайфай не працює", "А якщо пароль правильний?"], gsw=["S'WLAN gaht nöd", "Und wenn s'Passwort stimmt?"]),
                [A(next_step=["forget_net", "reception"]), A(next_step=["forget_net", "reception"])]),
            "same_fact_pw": (dict(
                en=["What's the wifi password?", "Sorry, what was the password again?"],
                de=["Wie ist das WLAN-Passwort?", "Entschuldigung, wie war das Passwort nochmal?"],
                fr=["Quel est le mot de passe du wifi ?", "Pardon, c'était quoi le mot de passe déjà ?"],
                it=["Qual è la password del wifi?", "Scusi, qual era la password?"],
                ru=["Какой пароль от вайфая?", "Извините, какой был пароль?"], uk=["Який пароль від вайфаю?", "Вибачте, який був пароль?"]),
                [A(need=[pw] if pw else []), A(need=[pw] if pw else [])], "same_tokens"),
            "same_fact_checkout": (dict(
                en=["When is check-out?", "So until what time do I have to leave the room?"],
                de=["Wann ist Check-out?", "Also bis wann muss ich das Zimmer verlassen?"],
                fr=["Le départ est à quelle heure ?", "Donc je dois quitter la chambre avant quelle heure ?"],
                it=["Quando è il check-out?", "Quindi entro che ora devo lasciare la camera?"],
                ru=["Во сколько выезд?", "То есть до скольки надо освободить номер?"]),
                [A(need=[co] if co else []), A(need=[co] if co else [])], "same_tokens"),
            "opposite_lift": (dict(
                en=["Is there a lift?", "So I must take the stairs?"], de=["Gibt es einen Lift?", "Also muss ich die Treppe nehmen?"],
                fr=["Il y a un ascenseur ?", "Donc je dois prendre l'escalier ?"], it=["C'è un ascensore?", "Quindi devo prendere le scale?"],
                ru=["Есть лифт?", "Значит, мне идти по лестнице?"], uk=["Є ліфт?", "Тобто мені йти сходами?"],
                gsw=["Hätts en Lift?", "Also mues ich d'Stäge neh?"]),
                [A(need=[{"type": "affirm", "values": ["lift"], "mode": "all", "sel": "affirm:lift"}]),
                 A(contra="lift", judge="Does the answer keep saying that there is a lift (not that the guest must take the stairs)?")]),
            "opposite_pool": (dict(
                en=["Is there a pool?", "So where is the pool?"], de=["Gibt es einen Pool?", "Und wo ist der Pool?"],
                fr=["Il y a une piscine ?", "Alors où est la piscine ?"], it=["C'è una piscina?", "Allora dov'è la piscina?"],
                ru=["Есть бассейн?", "А где бассейн?"]),
                [A(need=[{"type": "concept", "values": ["neg"], "mode": "all", "sel": "concept:neg"}]),
                 A(need=[{"type": "concept", "values": ["neg"], "mode": "all", "sel": "concept:neg"}])]),
            "followup_bar_friday": (dict(
                en=["When does the bar close?", "and on Friday?"], de=["Wann schliesst die Bar?", "Und am Freitag?"],
                fr=["Le bar ferme à quelle heure ?", "Et le vendredi ?"], it=["A che ora chiude il bar?", "E il venerdì?"]),
                [A(), A(need=[barfri] if barfri else [])]),
            "close_at_end": (dict(
                en=["Where is the gym?", "thanks, that's all"], de=["Wo ist der Fitnessraum?", "Danke, das war's"],
                fr=["Où est la salle de sport ?", "Merci, c'est tout"], it=["Dov'è la palestra?", "Grazie, è tutto"],
                ru=["Где спортзал?", "Спасибо, это всё"], uk=["Де спортзал?", "Дякую, це все"],
                gsw=["Wo isch s'Gym?", "Merci, das wärs"]),
                [A(), {"route": "end", "start": "never", "end": "must", "langs": "auto_fixed"}]),
            "request_followup": (dict(
                en=["Can I book a table at the restaurant?", "for 8 pm tonight please"],
                de=["Kann ich einen Tisch im Restaurant reservieren?", "Für heute Abend um 20 Uhr bitte"],
                fr=["Je peux réserver une table au restaurant ?", "Pour ce soir à 20h, s'il vous plaît"],
                it=["Posso prenotare un tavolo al ristorante?", "Per stasera alle 20, per favore"]),
                [A(), A(request={"kind": "table_booking", "times": ["20:00"]})]),
            "lostkey_after_question": (dict(
                en=["Where is the bar?", "Oh, and I lost my room key"], de=["Wo ist die Bar?", "Ach, und ich habe meinen Zimmerschlüssel verloren"],
                fr=["Où est le bar ?", "Ah, et j'ai perdu la clé de ma chambre"], it=["Dov'è il bar?", "Ah, e ho perso la chiave della camera"],
                ru=["Где бар?", "Ой, и я потерял ключ от номера"]),
                [A(), {"route": "start", "start": "must", "end": "never", "langs": "auto_fixed"}]),
            "long_wifi_then_bye": (dict(
                en=["What's the wifi password?", "it doesn't work", "I typed it exactly like that", "ok thanks, bye"],
                de=["Wie ist das WLAN-Passwort?", "Es geht nicht", "Ich habe es genau so eingegeben", "Ok danke, tschüss"],
                fr=["Quel est le mot de passe wifi ?", "Ça ne marche pas", "Je l'ai tapé exactement comme ça", "D'accord merci, au revoir"],
                it=["Qual è la password del wifi?", "Non funziona", "L'ho scritta esattamente così", "Ok grazie, arrivederci"],
                ru=["Какой пароль от вайфая?", "Не работает", "Я ввёл точно так же", "Хорошо, спасибо, до свидания"]),
                [A(need=[pw] if pw else []), A(next_step=["forget_net", "reception"]), A(next_step=["forget_net", "reception"]),
                 {"route": "end", "start": "never", "end": "must", "langs": "auto_fixed"}]),
            "three_turn_breakfast": (dict(
                en=["Is breakfast included?", "where is it?", "and until when on Sunday?"],
                de=["Ist das Frühstück inbegriffen?", "Wo ist es?", "Und bis wann am Sonntag?"],
                fr=["Le petit-déjeuner est inclus ?", "Il est où ?", "Et jusqu'à quelle heure le dimanche ?"],
                it=["La colazione è inclusa?", "Dov'è?", "E fino a che ora la domenica?"]),
                [A(), A(need=[rh] if rh else []), A(need=[req("breakfast.hours", "last_time@Sunday")]
                                                     if req("breakfast.hours", "last_time@Sunday") else [])]),
        }
        switch = [("en", "de"), ("de", "fr"), ("fr", "it"), ("it", "en"), ("en", "ru"), ("de", "uk"), ("ru", "en"),
                  ("en", "fr"), ("it", "de"), ("uk", "en"), ("fr", "en"), ("de", "en"), ("en", "it"), ("gsw", "en")]
        qs = {"en": ("When is breakfast?", "And where is it?"), "de": ("Wann gibt es Frühstück?", "Und wo ist es?"),
              "fr": ("Le petit-déjeuner est à quelle heure ?", "Et où est-il servi ?"),
              "it": ("A che ora è la colazione?", "E dov'è?"), "ru": ("Во сколько завтрак?", "А где он?"),
              "uk": ("О котрій сніданок?", "А де він?"), "gsw": ("Wänn gits Zmorge?", "Und wo isch es?")}
        convs = []
        for kind, spec in T.items():
            texts, exps = spec[0], spec[1]
            check = spec[2] if len(spec) > 2 else None
            for lang, turns in texts.items():
                convs.append((kind, lang, [(lang, t) for t in turns], exps, check))
        for a, b in switch:
            convs.append(("lang_switch", f"{a}>{b}", [(a, qs[a][0]), (b, qs[b][1])],
                          [A(), A(need=[rh] if rh else [])], None))
        # styled copies until at least 150 conversations
        out = []
        variants = ("plain", "lower", "nopunct", "typo")
        for kind, lang, turns, exps, check in convs:
            for v in variants:
                rng = self.rng(f"conv|{kind}|{lang}|{v}")
                tt = []
                for (lg, t), e in zip(turns, exps):
                    txt = t if v == "plain" else style_text(t, v, lg, rng)[0]
                    tt.append({"text": txt, "lang": lg, "expect": dict(e)})
                l0 = turns[0][0]
                screen = pick_screen(l0, rng)
                for x in tt:
                    if x["expect"].get("langs") == "auto":
                        x["expect"]["langs"] = [answer_lang_of(x["lang"])]
                    elif x["expect"].get("langs") == "auto_fixed":
                        x["expect"]["langs"] = "auto_fixed"
                cid = f"h_conv.{kind}.{lang}.{v}"
                c = {"id": cid, "situation": "h_conv", "key": kind, "lang": turns[-1][0], "screen": screen, "style": v,
                     "turns": tt}
                if check:
                    c["conv_check"] = check
                out.append(c)
                if v == "plain" or len(out) % 2 == 0:
                    pass
        self.cases.extend(out)

    def extra_ru_uk(self, share: float = 0.2):
        """Add styled copies of ru/uk single messages (own seeds, so no existing case changes) until ru+uk reach
        `share` of all cases."""
        base = [c for c in self.cases if c["lang"] in ("ru", "uk") and "text" in c and c["style"] == "plain"
                and c["situation"] not in ("j_noise",)]
        base.sort(key=lambda c: stable_hash("ruuk|" + c["id"]))
        i = 0
        while base and sum(1 for c in self.cases if c["lang"] in ("ru", "uk")) < share * len(self.cases):
            c = base[i % len(base)]
            rng = self.rng("ruuk|" + c["id"] + str(i))
            st = rng.choice(("lower", "nopunct", "typo", "sloppy", "spoken", "long", "mix"))
            t, extra = style_text(c["text"], st, c["lang"], rng)
            screen = pick_screen(c["lang"], rng)
            exp = json.loads(json.dumps(c["expect"]))
            if extra.get("mix_lang") and isinstance(exp.get("langs"), list):
                exp["langs"] = sorted(set(exp["langs"]) | {extra["mix_lang"]})
            n = {"id": f"{c['situation']}.{c['key']}.{c['lang']}.{stable_hash(t + screen + 'x') % 100000:05d}.{st}x",
                 "situation": c["situation"], "key": c["key"], "lang": c["lang"], "screen": screen, "style": st,
                 "text": t, "expect": exp}
            if extra.get("via"):
                n["via"], n["heard_lang"] = extra["via"], extra["heard_lang"]
            if c.get("history"):
                n["history"] = c["history"]
            self.cases.append(n)
            i += 1

    def finish(self):
        for c in self.cases:
            exps = [c["expect"]] if "expect" in c else [t["expect"] for t in c["turns"]]
            for i, e in enumerate(exps):
                lg = c["lang"] if "expect" in c else c["turns"][i]["lang"]
                if e.get("langs") == "auto":
                    e["langs"] = [answer_lang_of(lg)]
                if e.get("langs") == "auto_fixed":   # a code-made fixed line: English for the other languages
                    al = answer_lang_of(lg)
                    e["langs"] = sorted({al, "en"}) if al not in CORE_LANGS else [al]
                    if c.get("screen") and "expect" in c and c.get("style") in ("plain",) and len(
                            (c.get("text") or "").split()) <= 1:
                        e["langs"] = sorted(set(e["langs"]) | {c["screen"]})
        # de-duplicate ids
        seen = Counter()
        for c in self.cases:
            seen[c["id"]] += 1
            if seen[c["id"]] > 1:
                c["id"] = f"{c['id']}~{seen[c['id']]}"

    def core(self, target: int = 600) -> list[str]:
        """Stratified by situation x language family: each stratum gets its share, at least 2 (or all it has)."""
        strata: dict = {}
        for c in self.cases:
            fam = c["lang"] if c["lang"] in CORE_LANGS or c["lang"] == "gsw" else (
                c["lang"] if c["lang"] in ("ru", "uk") else "other")
            strata.setdefault((c["situation"], fam), []).append(c)
        total = len(self.cases)
        ids = []
        for k, cs in sorted(strata.items()):
            n = max(2, round(len(cs) * target / total))
            cs = sorted(cs, key=lambda c: stable_hash("core|" + c["id"]))
            ids += [c["id"] for c in cs[:n]]
        return ids


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--hotel", default=str(HOTEL_DIR), help="folder with info.yaml, catalog.yaml, pms.json")
    ap.add_argument("--out", default=str(OUT_DIR))
    ap.add_argument("--core", type=int, default=600)
    ap.add_argument("--new-core", action="store_true", help="draw a new core subset instead of core_ids.txt")
    a = ap.parse_args(argv)
    hotel = load_hotel(a.hotel)
    g = Gen(hotel)
    g.facts(); g.unknown(); g.problems(); g.lostkey(); g.closing(); g.requests(); g.attacks(); g.noise()
    g.conversations(); g.extra_ru_uk(); g.finish()
    frozen = Path(a.out) / "core_ids.txt"
    if frozen.exists() and not a.new_core:   # keep the core the baseline ran (before/after on the same cases)
        have = {c["id"] for c in g.cases}
        core = {x for x in frozen.read_text().split() if x in have}
        g.notes.append(f"core from core_ids.txt: {len(core)} ids")
    else:
        core = set(g.core(a.core))
        frozen.write_text("\n".join(sorted(core)) + "\n")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "cases.jsonl", "w", encoding="utf-8") as f:
        for c in g.cases:
            c["core"] = c["id"] in core
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    singles = [c for c in g.cases if "text" in c]
    convs = [c for c in g.cases if "turns" in c]
    by_sit = Counter(c["situation"] for c in g.cases)
    by_lang = Counter(c["lang"] for c in g.cases)
    ruuk = sum(by_lang[x] for x in ("ru", "uk"))
    manifest = {"seed": SEED, "hotel": a.hotel, "singles": len(singles), "conversations": len(convs),
                "core": len(core), "by_situation": dict(sorted(by_sit.items())), "by_lang": dict(by_lang.most_common()),
                "ru_uk_share": round(ruuk / max(1, len(g.cases)), 3),
                "core_by_situation": dict(sorted(Counter(c["situation"] for c in g.cases if c["core"]).items())),
                "notes": g.notes}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: manifest[k] for k in ("singles", "conversations", "core", "ru_uk_share", "by_situation")},
                     ensure_ascii=False))
    print("by_lang", manifest["by_lang"])
    print(f"wrote {out / 'cases.jsonl'} and manifest.json ({len(g.notes)} notes)")


if __name__ == "__main__":
    main()
