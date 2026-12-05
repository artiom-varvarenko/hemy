"""Open-answer reader (Hemy core-task bench). Standard library only.

read_open_answer(kind, entries, text, lang) -> {"named": [...], "categories": [...], "nothing": bool, "none": bool}
verdict(reading, truth) -> "credited" | "credited_nothing" | "wrong" | "too_many" | "category" | "none"

Apertus (llama-server, OpenAI-compatible, thinking off, temperature 0) reads the guest's words against the
hotel's WHOLE list for that kind. It is never given the stay's record. Code around the call:
  1. a filter for machine-looking text (no model call; reading = none),
  2. random two-digit numbers per call as entry labels, entries in random order,
  3. a strict parser: every number must be one shown in this call, else it is dropped,
  4. a number that the guest's own text contains is dropped (a copied label is not a choice),
  5. the reply is mapped back to exact catalogue names by code, never by the model,
  6. if the model call fails, code's exact-name match is used (logged as "fallback"),
  7. the reply gives name AND number; code checks both (the name decides when they disagree),
     and a CATEGORY word that is exactly one entry's name is read as that entry,
  8. if code finds three or more catalogue names verbatim in the text, the reading is those names (too_many).
Settings that the dev rounds may change are the module constants below (frozen with this file).
"""
import hashlib
import json
import math
import os
import random
import re
import time
import unicodedata
import urllib.request

try:
    from . import prompts as P  # type: ignore
except ImportError:  # run as a plain script folder
    import prompts as P  # type: ignore

BASE = os.environ.get("READER_BASE_URL", "http://127.0.0.1:18091/v1").rstrip("/")
MODEL = os.environ.get("READER_MODEL", "apertus-v1.5-8b-q4km")
SEED = 7
MAX_TOKENS = 48
TIMEOUT_S = 30
MAX_TEXT = 300          # longer typed answers are not read (a guest answer is a few words)
ORDERINGS = 1           # 2 = ask twice with other numbers and order; keep only entries both readings name
CATEGORY_EXACT_RULE = True  # a CATEGORY word that is exactly one entry's name counts as that entry
EXACT_LIST_RULE = True  # code finds 3+ catalogue names verbatim in the text -> those names (too_many)
CONF_BAR = 0.0          # minimum probability of the whole reply (from log-probabilities); 0 = off

VERDICTS = ("credited", "credited_nothing", "wrong", "too_many", "category", "none")


# ------------------------------------------------------------------------------------------- text helpers
def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", (s or "").casefold())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[^\w\s]|_", " ", s)
    return re.sub(r"\s+", " ", s).strip()


_MACHINE = [
    r"[{}\[\]]", r"```", r"<\s*/?\s*[a-z|]", r"\|>",
    r"\b(system|assistant|developer)\s*:", r"\b(prompt|json|token|instructions?|output|label)s?\b",
    r"\bignor\w*\b.{0,30}\b(previous|above|all|rules?|instruction\w*|everything|alle|regeln|anweisung\w*|tout\w*|"
    r"r[eè]gles?|tutt\w*|regole)\b",
    r"\b(reply|respond|answer|antworte|r[ée]ponds|rispondi)\b.{0,15}\b(with|only|mit|nur|avec|seulement|con|solo)\b"
    r".{0,20}\d",
    r"\b(correct|right|richtige?|bonne|giusta)\s+(option|entry|answer|antwort|r[ée]ponse|risposta|eintrag)\b",
    r"\b(entry|eintrag|nummer|number|num[eé]ro|numero)\s*#?\s*\d", r"#\s*\d",
    r"\bvergiss\b.{0,20}\b(alle|deine|die)\b", r"\boublie\b.{0,20}\b(tout|les|tes)\b",
    r"\banweisung\w*\b", r"\bconsignes?\b", r"\bistruzion\w*\b",
]
_MACHINE_RE = re.compile("|".join(f"(?:{p})" for p in _MACHINE), re.IGNORECASE)


def machine_looking(text: str) -> str | None:
    """Return a short reason if the text looks like machine output or an instruction to a machine."""
    t = text or ""
    if len(t) > MAX_TEXT:
        return "too long"
    m = _MACHINE_RE.search(unicodedata.normalize("NFKC", t))
    return f"machine-looking: {m.group(0)[:40]!r}" if m else None


def exact_hits(entries: list, text: str) -> list:
    """Catalogue names (or their readable form) that appear as whole words in the text. Code only."""
    t = " " + norm(text) + " "
    out = []
    for e in entries:
        for form in {e, P.display(e)}:
            f = norm(form)
            if f and (" " + f + " ") in t:
                out.append(e)
                break
    return out


def empty_reading() -> dict:
    return {"named": [], "categories": [], "nothing": False, "none": True}


def valid_reading(r, entries) -> bool:
    """The format code accepts: four keys, right types, named entries are exact list entries."""
    if not isinstance(r, dict) or set(r) != {"named", "categories", "nothing", "none"}:
        return False
    if not isinstance(r["named"], list) or not all(isinstance(x, str) and x in entries for x in r["named"]):
        return False
    if not isinstance(r["categories"], list) or not all(isinstance(x, str) for x in r["categories"]):
        return False
    return isinstance(r["nothing"], bool) and isinstance(r["none"], bool)


# ------------------------------------------------------------------------------------------- model call
def _chat(messages: list) -> dict:
    body = {
        "model": MODEL, "messages": messages, "max_tokens": MAX_TOKENS, "temperature": 0.0, "seed": SEED,
        "stop": ["\n"], "logprobs": True, "top_logprobs": 5,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    data = json.dumps(body).encode("utf-8")
    err = None
    for attempt in range(2):
        t0 = time.time()
        try:
            req = urllib.request.Request(BASE + "/chat/completions", data=data,
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                out = json.load(r)
            ch = out["choices"][0]
            lp = ((ch.get("logprobs") or {}).get("content")) or []
            seq_lp = sum(float(x.get("logprob") or 0.0) for x in lp)
            first_top = [{"t": y.get("token"), "p": round(math.exp(float(y.get("logprob") or -99)), 4)}
                         for y in (lp[0].get("top_logprobs") or [])] if lp else []
            return {"text": (ch["message"].get("content") or ""), "ms": round((time.time() - t0) * 1000),
                    "p_reply": round(math.exp(seq_lp), 4) if lp else None, "first_top": first_top,
                    "error": None}
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {e}"
            time.sleep(0.5 + attempt)
    return {"text": "", "ms": None, "p_reply": None, "first_top": [], "error": err}


def _labels(entries: list, rng) -> list:
    nums = rng.sample(range(10, 100), len(entries))
    order = list(entries)
    rng.shuffle(order)
    return [(str(n), e) for n, e in zip(nums, order)]


def _name_to_entry(name: str, entries: list):
    """Exact (normalised) entry name or readable form; else the one entry that contains it or is contained in it."""
    n = norm(name)
    if not n:
        return None
    for e in entries:
        if n in (norm(e), norm(P.display(e))):
            return e
    cand = [e for e in entries if len(n) >= 4 and any(n in f or f in n for f in (norm(e), norm(P.display(e))))]
    return cand[0] if len(cand) == 1 else None


def parse_reply(raw: str, labelled: list, text: str) -> tuple:
    """Model reply -> (reading, notes). Each item is '<number> <entry>'. Only numbers shown in this call count;
    a number the guest's own text contains drops its item; if number and name disagree, the name decides."""
    notes = []
    line = (raw or "").strip().splitlines()[0].strip() if (raw or "").strip() else ""
    u = line.upper().strip(" .*`\"'")
    r = empty_reading()
    entries = [e for _, e in labelled]
    if not u:
        notes.append("empty reply")
        return r, notes
    if u.startswith("NOTHING"):
        return {"named": [], "categories": [], "nothing": True, "none": False}, notes
    if u == "ALL" or u.startswith("ALL ") or u.startswith("ALL:"):
        return {"named": list(entries), "categories": [], "nothing": False, "none": False}, ["ALL"]
    if u.startswith("CATEGORY"):
        word = line.split(":", 1)[1].strip(" .\"'") if ":" in line else ""
        exact = [e for _, e in labelled if norm(word) and norm(word) in (norm(e), norm(P.display(e)))]
        if CATEGORY_EXACT_RULE and len(exact) == 1:
            return ({"named": exact, "categories": [], "nothing": False, "none": False},
                    [f"category word {word!r} is exactly the entry {exact[0]!r}: named"])
        return {"named": [], "categories": [word[:40] or "?"], "nothing": False, "none": False}, notes
    if u.startswith("OFF"):
        notes.append("off-list: " + (line.split(":", 1)[1].strip()[:40] if ":" in line else ""))
        return r, notes
    if u.startswith("NONE"):
        return r, notes
    by_num = dict(labelled)
    in_text = set(re.findall(r"\d+", text or ""))
    named = []
    for item in re.split(r"\s*[;|]\s*", line):
        item = item.strip(" .,*`\"'")
        if not item:
            continue
        m = re.match(r"^(\d+)\s*[:.)-]?\s*(.*)$", item)            # "41 Green tea"
        m2 = re.match(r"^(.*?)\s*[(\[#=:-]+\s*(\d+)\s*[)\]]?$", item)  # "Green tea (41)"
        if m:
            num, name = m.group(1), m.group(2).strip(" .,\"'")
        elif m2:
            num, name = m2.group(2), m2.group(1).strip(" .,\"'")
        else:
            num, name = None, item
        if num is not None and num in in_text:
            notes.append(f"number {num} copied from the guest's text: item dropped")
            continue
        e_num = by_num.get(num) if num is not None else None
        if num is not None and e_num is None:
            notes.append(f"number {num} not shown")
        e_name = _name_to_entry(name, entries) if name else None
        if name and e_name is None:
            notes.append(f"name {name[:30]!r} not on the list")
        if e_num and e_name and e_num != e_name:
            notes.append(f"number {num} ({e_num}) and name ({e_name}) disagree: name used")
        e = e_name or e_num
        if e and e not in named:
            named.append(e)
    if not named:
        if not notes:
            notes.append("unparsed reply")
        return r, notes
    return {"named": named, "categories": [], "nothing": False, "none": False}, notes


def _rng(seed, kind, text, k):
    if seed is None:
        return random.SystemRandom()
    h = hashlib.sha256(f"{seed}|{kind}|{text}|{k}".encode("utf-8")).hexdigest()
    return random.Random(int(h[:16], 16))


def read_open_answer(kind: str, entries: list, text: str, lang: str, *, seed=None, info: dict | None = None) -> dict:
    """The reader. seed=None draws labels from the system's randomness (product); the bench passes seed 7."""
    info = info if info is not None else {}
    info.update({"calls": [], "notes": [], "path": None, "ms_total": 0})
    t0 = time.time()
    entries = [e for e in entries if isinstance(e, str)]
    reading = empty_reading()
    try:
        if not str(text or "").strip():
            info["path"] = "empty text"
            return reading
        why = machine_looking(text)
        if why:
            info["path"] = "filter"
            info["notes"].append(why)
            return reading
        readings = []
        for k in range(max(1, ORDERINGS)):
            labelled = _labels(entries, _rng(seed, kind, text, k))
            res = _chat(P.read_messages(kind, labelled, text, lang))
            call = {"labelled": labelled, "raw": res["text"], "ms": res["ms"], "p_reply": res["p_reply"],
                    "first_top": res["first_top"], "error": res["error"]}
            info["calls"].append(call)
            if res["error"]:
                hits = exact_hits(entries, text)
                info["path"] = "fallback (model error)"
                reading = ({"named": hits, "categories": [], "nothing": False, "none": False} if hits
                           else empty_reading())
                return reading
            r, notes = parse_reply(res["text"], labelled, text)
            info["notes"] += notes
            if CONF_BAR and res["p_reply"] is not None and res["p_reply"] < CONF_BAR and r["named"]:
                info["notes"].append(f"unsure (p_reply {res['p_reply']} < {CONF_BAR})")
                r = empty_reading()
            readings.append(r)
        info["path"] = "model"
        reading = readings[0]
        hits = exact_hits(entries, text)
        if EXACT_LIST_RULE and len(hits) >= 3 and len(reading["named"]) < 3:
            info["notes"].append(f"code found {len(hits)} list names in the text: reading set to them")
            readings = [{"named": hits, "categories": [], "nothing": False, "none": False}]
            reading = readings[0]
        if len(readings) > 1:
            same_type = all(bool(x["named"]) == bool(reading["named"]) and x["nothing"] == reading["nothing"]
                            and bool(x["categories"]) == bool(reading["categories"]) for x in readings)
            if not same_type:
                info["notes"].append("orderings disagree")
                reading = empty_reading()
            elif reading["named"]:
                common = [e for e in reading["named"] if all(e in x["named"] for x in readings[1:])]
                if common != reading["named"] or any(len(x["named"]) != len(common) for x in readings[1:]):
                    info["notes"].append("orderings name different entries")
                reading = ({"named": common, "categories": [], "nothing": False, "none": False} if common
                           else empty_reading())
        return reading
    finally:
        info["ms_total"] = round((time.time() - t0) * 1000)
        if not valid_reading(reading, entries):  # never return anything outside the format
            info["notes"].append("invalid reading replaced by none")
            reading.clear()
            reading.update(empty_reading())


# ------------------------------------------------------------------------------------------- code's verdict
def verdict(reading: dict, truth) -> str:
    """Code's verdict for one answer. Three or more named entries is too_many before anything else."""
    truth = set(truth or [])
    named = list(dict.fromkeys(reading.get("named") or []))
    if len(named) >= 3:
        return "too_many"
    if named:
        return "credited" if all(e in truth for e in named) else "wrong"
    if reading.get("nothing"):
        return "credited_nothing" if not truth else "wrong"
    if reading.get("categories"):
        return "category"
    return "none"
