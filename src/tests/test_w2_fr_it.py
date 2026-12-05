"""Wave 2 E, server part (docs/night/FR-IT.md defects 4 and 5; defect 3 is B, tests/test_w2_lostkey_intent.py)."""
from __future__ import annotations

from hemy.i18n import t
from hemy.porter import Porter


def test_italian_lower_case_courtesy_rejected():
    p = Porter(mode="replay")
    tpl = {"text": {"en": "Which of these services did you ask us for during your stay?",
                    "it": "Quale di questi servizi ci ha chiesto durante il soggiorno?"}}
    bad = "Quale di questi servizi ha richiesto durante il suo soggiorno?"
    good = "Quale di questi servizi ha richiesto durante il Suo soggiorno?"
    assert p.phrase_ok(bad, tpl, "it", {}) == (False, "it_courtesy_case")
    assert p.phrase_ok(good, tpl, "it", {})[1] != "it_courtesy_case"


def test_italian_and_french_fixed_texts():
    assert "stanotte fino alle 07:00" in t("granted_limited", "it", room="214", until="07:00")
    assert "fino a 07:00" not in t("granted_limited", "it", room="214", until="07:00")
    assert "à l'étage 1." in t("checkin_done", "fr", room="104", floor=1, hours="de 07:00 à 10:00")
    assert "1e étage" not in t("checkin_done", "fr", room="104", floor=1, hours="x")
    assert t("checkin_welcome", "it").startswith("Le do il benvenuto")
    assert "Se non è sicuro" not in t("explain", "it") and "In caso di dubbio" in t("explain", "it")
