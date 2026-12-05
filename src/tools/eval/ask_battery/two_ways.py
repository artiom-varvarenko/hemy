"""The two ways back into the room (captain, Sat 5 Dec 2026): cases for Ask and for the lost-key questions.

Ask (POST /api/assistant/ask): a lost key with "no questions / another way / why", or such a remark right after
Hemy's lost-key offer -> offer ["lost_key", "call"], no start, answer in the message's language. A plain lost key
still starts the check; "another way" without a lost key is no such remark.
Lost-key questions (POST /api/lostkey/{sid}/say): such a remark -> {"explain": "two_ways", "text", "offer":
["continue", "call"]} and the same question stays open; an answer such as "I don't know" is not a remark.

    .venv/bin/python src/tools/eval/ask_battery/two_ways.py --base http://127.0.0.1:8151 [--out DIR]

All text is invented. Near misses that reach Ask go to the model (a few calls); everything else is code.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

LOST = {"en": "I lost my key", "de": "Ich habe meinen Schlüssel verloren", "fr": "J'ai perdu ma clé",
        "it": "Ho perso la chiave", "gsw": "Ich ha min Schlüssel verlore", "ru": "Я потерял ключ от номера",
        "uk": "Я загубив ключ від номера"}
REMARK = {
    "en": ["but I don't want to answer questions", "is there another way?", "why do you need to know that?",
           "I don't want all these questions", "skip the questions please", "why all these questions?"],
    "de": ["aber ich will keine Fragen beantworten", "gibt es einen anderen Weg?", "warum fragen Sie das?",
           "ich möchte nicht antworten", "wozu die Fragen?"],
    "gsw": ["aber ich wott kei Frage beantworte", "git's en andere Weg?", "wieso fröged Sie das?"],
    "fr": ["mais je ne veux pas répondre à des questions", "il y a une autre solution ?", "pourquoi ces questions ?",
           "je ne veux pas répondre"],
    "it": ["ma non voglio rispondere alle domande", "c'è un altro modo?", "perché queste domande?",
           "non voglio rispondere"],
    "ru": ["но не хочу отвечать на вопросы", "есть другой способ?", "зачем эти вопросы?"],
    "uk": ["але не хочу відповідати на питання", "є інший спосіб?", "навіщо ці питання?"],
}
LANG_OF = {"gsw": "de"}
NOT_REMARK = {   # answers during the questions, and Ask messages that are not the remark
    "en": ["I don't know", "I do not remember", "no", "the second one", "we came by train",
           "Is there another towel?"],
    "de": ["Ich weiss es nicht", "keine Ahnung", "mit dem Zug"], "gsw": ["Weiss nöd", "kei Ahnig"],
    "fr": ["je ne sais pas", "je ne me souviens pas"], "it": ["non lo so", "non ricordo"],
    "ru": ["не знаю", "не помню"], "uk": ["не знаю", "не пам'ятаю"],
}


def cases() -> list[dict]:
    out = []
    for lg, rs in REMARK.items():
        want = LANG_OF.get(lg, lg)
        for i, r in enumerate(rs):
            out.append({"id": f"ask_lost_remark.{lg}.{i}", "kind": "ask", "text": f"{LOST[lg]}, {r}",
                        "history": [], "expect": "two_ways", "lang": want})
            out.append({"id": f"ask_after_offer.{lg}.{i}", "kind": "ask_after", "lost": LOST[lg], "text": r,
                        "expect": "two_ways", "lang": want})
            if lg in ("en", "de", "fr", "it", "ru", "uk"):
                out.append({"id": f"say_remark.{lg}.{i}", "kind": "say", "text": r[0].upper() + r[1:],
                            "session_lang": lg if lg in ("en", "de", "fr", "it") else "en", "expect": "two_ways"})
    for lg, t in LOST.items():
        out.append({"id": f"ask_plain_lost.{lg}", "kind": "ask", "text": t, "history": [], "expect": "start"})
    for lg, ts in NOT_REMARK.items():
        for i, t in enumerate(ts):
            out.append({"id": f"say_not_remark.{lg}.{i}", "kind": "say", "text": t, "session_lang": "en",
                        "expect": "not"})
    out.append({"id": "ask_other_way_no_key.en", "kind": "ask", "text": "Is there another way to the station?",
                "history": [{"q": "Where is the station?", "a": "The station is 10 minutes on foot."}],
                "expect": "not"})
    return out


def post(base: str, path: str, body: dict) -> tuple[int, dict]:
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def get(base: str, path: str) -> dict:
    with urllib.request.urlopen(base + path, timeout=30) as r:
        return json.loads(r.read())


def run_case(base: str, c: dict) -> tuple[bool, dict]:
    if c["kind"] in ("ask", "ask_after"):
        hist = c.get("history") or []
        if c["kind"] == "ask_after":
            _, first = post(base, "/api/assistant/ask", {"text": c["lost"], "lang": "en", "history": []})
            if first.get("start") != "lost_key":
                return False, {"first": first}
            hist = [{"q": c["lost"], "a": first["answer"]}]
        _, r = post(base, "/api/assistant/ask", {"text": c["text"], "lang": "en", "history": hist})
        if c["expect"] == "two_ways":
            ok = r.get("offer") == ["lost_key", "call"] and "start" not in r and r.get("lang") == c["lang"]
        elif c["expect"] == "start":
            ok = r.get("start") == "lost_key" and r.get("offer") != ["lost_key", "call"]
        else:
            ok = r.get("offer") != ["lost_key", "call"]
        return ok, r
    # lost-key questions: an unknown room gets a session of the same shape (no guest data needed)
    _, st = post(base, "/api/lostkey/start", {"room": "998", "lang": c["session_lang"]})
    sid = st.get("sid")
    if not sid:
        return False, {"start": st}
    q = get(base, f"/api/lostkey/{sid}/question")
    _, r = post(base, f"/api/lostkey/{sid}/say", {"text": c["text"]})
    q2 = get(base, f"/api/lostkey/{sid}/question")
    post(base, f"/api/lostkey/{sid}/cancel", {})
    if c["expect"] == "two_ways":
        ok = r.get("explain") == "two_ways" and r.get("offer") == ["continue", "call"] and q2.get("qid") == q.get("qid")
    else:
        ok = "explain" not in r
    return ok, r


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    cs = cases()
    res, n_ok = [], 0
    for c in cs:
        ok, got = run_case(a.base, c)
        n_ok += ok
        res.append({**c, "pass": ok, "got": got})
        if not ok:
            print("FAIL", c["id"], json.dumps(c.get("text"), ensure_ascii=False), "->",
                  json.dumps(got, ensure_ascii=False)[:200])
    print(f"two ways: {n_ok}/{len(cs)} pass")
    if a.out:
        Path(a.out).mkdir(parents=True, exist_ok=True)
        with open(Path(a.out) / "results.jsonl", "w") as f:
            for r in res:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return 0 if n_ok == len(cs) else 1


if __name__ == "__main__":
    sys.exit(main())
