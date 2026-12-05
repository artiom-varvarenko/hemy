#!/usr/bin/env python3
"""Smoke test of GlotLID (text language ID) on short hotel sentences, open set and closed candidate set.

This is a smoke test, not an evaluation: 19 sentences written by the research role (the Swiss German and
Romansh lines are not checked by a native speaker). It shows whether the model separates Swiss German (gsw)
from Standard German (deu) on typed or transcribed text, and how fast it is on one CPU thread.

Model files (Apache-2.0 plus notices, cis-lmu/glotlid revision e9592e0a9bc3), kept outside the repo:
  ~/models/hemy-voice/glotlid/model_v4.ftz        101,204,412 bytes, sha256 42039e8e...2eab3
  ~/models/hemy-voice/glotlid/model_v4_small.ftz   35,345,340 bytes, sha256 27fa708e...d1d85
Needs the fasttext-turbo package (MIT; drop-in for fasttext). Run, for example:
  python -I src/tools/voice/glotlid_smoke.py ~/models/hemy-voice/glotlid/model_v4.ftz
"""
from __future__ import annotations

import sys
import time

import fasttext  # provided by fasttext-turbo

# GlotLID label -> reply language family used by Hemy
CANDIDATES = {
    "gsw_Latn": "de", "deu_Latn": "de", "bar_Latn": "de", "ltz_Latn": "de",
    "fra_Latn": "fr", "ita_Latn": "it", "eng_Latn": "en", "spa_Latn": "es",
    "por_Latn": "pt", "nld_Latn": "nl", "roh_Latn": "rm",
}

TESTS = [  # (expected GlotLID label, text)
    ("gsw_Latn", "Grüezi mitenand, ich ha min Zimmerschlüssel verlore."),
    ("gsw_Latn", "Chönd Sie mir bitte säge, wänn s Zmorge isch?"),
    ("gsw_Latn", "Ich bi geschter am Abig i de Bar gsi und ha zwei Bier gha."),
    ("gsw_Latn", "Merci vilmal, das isch super."),
    ("gsw_Latn", "Grüezi"),
    ("gsw_Latn", "Hoi zäme"),
    ("deu_Latn", "Guten Abend, ich habe meinen Zimmerschlüssel verloren."),
    ("deu_Latn", "Können Sie mir bitte sagen, wann es Frühstück gibt?"),
    ("deu_Latn", "Grüß Gott, ich hätte gern ein Taxi um sieben Uhr."),
    ("deu_Latn", "Guten Tag"),
    ("fra_Latn", "Bonsoir, j'ai perdu la clé de ma chambre."),
    ("fra_Latn", "Le petit-déjeuner est servi jusqu'à quelle heure ? Septante-cinq francs, c'est ça ?"),
    ("fra_Latn", "Bonjour"),
    ("ita_Latn", "Buonasera, ho perso la chiave della mia camera."),
    ("ita_Latn", "Ciao"),
    ("eng_Latn", "Good evening, I lost my room key."),
    ("eng_Latn", "Hello"),
    ("spa_Latn", "Buenas noches, he perdido la llave de mi habitación."),
    ("roh_Latn", "Bun di, jau hai pers la clav da mia stanza."),
]


def closed_set(model, text: str, k: int = 100) -> tuple[str, float]:
    """Best label among CANDIDATES, probabilities renormalised over the candidates found in the top k."""
    labels, probs = model.predict(text, k=k)
    cand = {l[9:]: float(p) for l, p in zip(labels, probs) if l[9:] in CANDIDATES}
    if not cand:
        return "none", 0.0
    z = sum(cand.values())
    best = max(cand, key=cand.get)
    return best, cand[best] / z


def main() -> None:
    model = fasttext.load_model(sys.argv[1])
    open_ok = closed_ok = family_ok = 0
    t0 = time.perf_counter()
    for want, text in TESTS:
        labels, probs = model.predict(text, k=1)
        top, p = labels[0][9:], float(probs[0])
        best, q = closed_set(model, text)
        open_ok += top == want
        closed_ok += best == want
        family_ok += CANDIDATES.get(best) == CANDIDATES[want]
        print(f"{want:9s} open={top:9s} {p:.2f}  closed={best:9s} {q:.2f}  | {text}")
    ms = (time.perf_counter() - t0) * 1000
    n = len(TESTS)
    print(f"\nopen-set top-1 correct {open_ok}/{n}; closed-set correct {closed_ok}/{n}; "
          f"reply family correct {family_ok}/{n}; {ms:.1f} ms for {n} texts (two predictions each, one thread)")


if __name__ == "__main__":
    main()
