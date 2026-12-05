#!/usr/bin/env python3
"""PHRASE data: question template + language -> one polite, friendly question in that language.

All target phrasings below were written by an AI teacher (Claude) during development: several per template and
language, polite form (Sie / vous / Lei), one sentence ending with "?", no option, item, number or time added.
The held-out templates (common.HELD_OUT_TEMPLATES) appear only in the test split, which is scored by automatic
checks (language, polite form, no leak, one question) rather than by matching a reference.
"""
from __future__ import annotations

import argparse
import json
import os
import random

from common import HELD_OUT_TEMPLATES, TEMPLATES

# template id -> lang -> teacher phrasings
TEACHER = {
    "minibar_items": {
        "en": ["Could you tell me what you took from the minibar in your room?", "What did you take from the minibar in your room, if you remember?"],
        "de": ["Können Sie mir sagen, was Sie aus der Minibar in Ihrem Zimmer genommen haben?", "Was haben Sie denn aus der Minibar in Ihrem Zimmer genommen?"],
        "fr": ["Pourriez-vous me dire ce que vous avez pris dans le minibar de votre chambre ?", "Qu'avez-vous pris dans le minibar de votre chambre, si vous vous en souvenez ?"],
        "it": ["Mi può dire che cosa ha preso dal minibar della sua camera?", "Che cosa ha preso dal minibar della sua camera, se se lo ricorda?"],
    },
    "minibar_drink": {
        "en": ["Which drink did you take from the minibar?", "Could you tell me which drink you took from the minibar?"],
        "de": ["Welches Getränk haben Sie aus der Minibar genommen?", "Können Sie mir sagen, welches Getränk Sie aus der Minibar genommen haben?"],
        "fr": ["Quelle boisson avez-vous prise dans le minibar ?", "Pourriez-vous me dire quelle boisson vous avez prise dans le minibar ?"],
        "it": ["Quale bevanda ha preso dal minibar?", "Mi può dire quale bevanda ha preso dal minibar?"],
    },
    "bar_items": {
        "en": ["What did you order at the hotel bar this evening?", "Could you tell me what you ordered at our bar this evening?"],
        "de": ["Was haben Sie heute Abend an der Hotelbar bestellt?", "Können Sie mir sagen, was Sie heute Abend an unserer Bar bestellt haben?"],
        "fr": ["Qu'avez-vous commandé au bar de l'hôtel ce soir ?", "Pourriez-vous me dire ce que vous avez commandé à notre bar ce soir ?"],
        "it": ["Che cosa ha ordinato al bar dell'hotel stasera?", "Mi può dire che cosa ha ordinato al nostro bar stasera?"],
    },
    "bar_first_drink": {
        "en": ["What was the first drink you ordered at the bar?", "Do you remember which drink you ordered first at the bar?"],
        "de": ["Was war das erste Getränk, das Sie an der Bar bestellt haben?", "Wissen Sie noch, welches Getränk Sie an der Bar zuerst bestellt haben?"],
        "fr": ["Quelle a été la première boisson que vous avez commandée au bar ?", "Vous souvenez-vous de la boisson que vous avez commandée en premier au bar ?"],
        "it": ["Qual è stata la prima bevanda che ha ordinato al bar?", "Si ricorda quale bevanda ha ordinato per prima al bar?"],
    },
    "bar_time": {
        "en": ["Roughly what time were you at the bar?", "Could you tell me roughly when you were at the bar?"],
        "de": ["Ungefähr um welche Zeit waren Sie an der Bar?", "Können Sie mir sagen, wann Sie ungefähr an der Bar waren?"],
        "fr": ["Vers quelle heure étiez-vous au bar ?", "Pourriez-vous me dire à peu près quand vous étiez au bar ?"],
        "it": ["Più o meno a che ora era al bar?", "Mi può dire più o meno quando è stato al bar?"],
    },
    "restaurant_dish": {
        "en": ["Which dish did you have in our restaurant?", "Could you tell me which dish you had in our restaurant?"],
        "de": ["Welches Gericht hatten Sie in unserem Restaurant?", "Können Sie mir sagen, welches Gericht Sie in unserem Restaurant gegessen haben?"],
        "fr": ["Quel plat avez-vous pris dans notre restaurant ?", "Pourriez-vous me dire quel plat vous avez mangé dans notre restaurant ?"],
        "it": ["Quale piatto ha preso nel nostro ristorante?", "Mi può dire quale piatto ha mangiato nel nostro ristorante?"],
    },
    "room_service_item": {
        "en": ["What did you order from room service?", "Could you tell me what you ordered from room service?"],
        "de": ["Was haben Sie beim Zimmerservice bestellt?", "Können Sie mir sagen, was Sie beim Zimmerservice bestellt haben?"],
        "fr": ["Qu'avez-vous commandé au service en chambre ?", "Pourriez-vous me dire ce que vous avez commandé au service en chambre ?"],
        "it": ["Che cosa ha ordinato al servizio in camera?", "Mi può dire che cosa ha ordinato al servizio in camera?"],
    },
    "request_kind": {
        "en": ["Which service did you ask the hotel for during your stay?", "Could you tell me which service you requested from the hotel during your stay?"],
        "de": ["Um welchen Service haben Sie das Hotel während Ihres Aufenthalts gebeten?", "Welchen Service haben Sie während Ihres Aufenthalts beim Hotel angefragt?"],
        "fr": ["Quel service avez-vous demandé à l'hôtel pendant votre séjour ?", "Pourriez-vous me dire quel service vous avez demandé à l'hôtel pendant votre séjour ?"],
        "it": ["Quale servizio ha chiesto all'hotel durante il suo soggiorno?", "Mi può dire quale servizio ha richiesto all'hotel durante il soggiorno?"],
    },
    "wakeup_time": {
        "en": ["For what time did you book your wake-up call?", "Could you tell me the time you asked for your wake-up call?"],
        "de": ["Für welche Uhrzeit haben Sie Ihren Weckruf bestellt?", "Können Sie mir sagen, für wann Sie Ihren Weckruf bestellt haben?"],
        "fr": ["Pour quelle heure avez-vous demandé votre appel de réveil ?", "Pourriez-vous me dire à quelle heure vous avez demandé à être réveillé ?"],
        "it": ["Per che ora ha prenotato la sveglia telefonica?", "Mi può dire per che ora ha chiesto la sveglia telefonica?"],
    },
    "taxi_time": {
        "en": ["For what time did you order a taxi?", "Could you tell me what time you booked your taxi for?"],
        "de": ["Für welche Uhrzeit haben Sie ein Taxi bestellt?", "Können Sie mir sagen, für wann Sie ein Taxi bestellt haben?"],
        "fr": ["Pour quelle heure avez-vous commandé un taxi ?", "Pourriez-vous me dire pour quelle heure vous avez réservé votre taxi ?"],
        "it": ["Per che ora ha prenotato un taxi?", "Mi può dire per che ora ha ordinato il taxi?"],
    },
    "hemy_topic": {
        "en": ["What did you ask me about when you checked in?", "Do you remember what you asked me about when you checked in?"],
        "de": ["Wonach haben Sie mich beim Check-in gefragt?", "Wissen Sie noch, wonach Sie mich beim Check-in gefragt haben?"],
        "fr": ["Sur quoi m'avez-vous interrogé lors de votre arrivée ?", "Vous souvenez-vous de ce que vous m'avez demandé lors de votre arrivée ?"],
        "it": ["Che cosa mi ha chiesto al momento del check-in?", "Si ricorda che cosa mi ha chiesto quando ha fatto il check-in?"],
    },
    "price_band": {
        "en": ["In which price range per night was your booking?", "Could you tell me roughly what your room costs per night?"],
        "de": ["In welcher Preisklasse pro Nacht lag Ihre Buchung?", "Können Sie mir sagen, in welcher Preisklasse pro Nacht Ihr Zimmer liegt?"],
        "fr": ["Dans quelle gamme de prix par nuit se situait votre réservation ?", "Pourriez-vous me dire dans quelle gamme de prix par nuit se trouve votre chambre ?"],
        "it": ["In quale fascia di prezzo per notte era la sua prenotazione?", "Mi può dire in quale fascia di prezzo per notte rientra la sua camera?"],
    },
    "breakfast_included": {
        "en": ["Is breakfast included in your booking?", "Could you tell me whether your booking includes breakfast?"],
        "de": ["Ist das Frühstück in Ihrer Buchung inbegriffen?", "Können Sie mir sagen, ob in Ihrer Buchung das Frühstück enthalten ist?"],
        "fr": ["Le petit-déjeuner est-il compris dans votre réservation ?", "Pourriez-vous me dire si votre réservation comprend le petit-déjeuner ?"],
        "it": ["La colazione è inclusa nella sua prenotazione?", "Mi può dire se la sua prenotazione comprende la colazione?"],
    },
    "booking_channel": {
        "en": ["How was your room booked?", "Could you tell me how your room was booked?"],
        "de": ["Wie wurde Ihr Zimmer gebucht?", "Können Sie mir sagen, auf welchem Weg Ihr Zimmer gebucht wurde?"],
        "fr": ["Comment votre chambre a-t-elle été réservée ?", "Pourriez-vous me dire comment votre chambre a été réservée ?"],
        "it": ["Come è stata prenotata la sua camera?", "Mi può dire in che modo è stata prenotata la sua camera?"],
    },
    "special_request": {
        "en": ["Which special request did you add to your booking?", "Could you tell me which special request you made with your booking?"],
        "de": ["Welchen besonderen Wunsch haben Sie bei der Buchung angegeben?", "Können Sie mir sagen, welchen besonderen Wunsch Sie bei der Buchung hatten?"],
        "fr": ["Quelle demande particulière avez-vous ajoutée à votre réservation ?", "Pourriez-vous me dire quelle demande particulière vous avez faite lors de la réservation ?"],
        "it": ["Quale richiesta particolare ha aggiunto alla prenotazione?", "Mi può dire quale richiesta particolare ha fatto con la prenotazione?"],
    },
    "card_type": {
        "en": ["Which card did you leave as a deposit?", "Could you tell me which card you gave us as a deposit?"],
        "de": ["Welche Karte haben Sie als Kaution hinterlegt?", "Können Sie mir sagen, welche Karte Sie als Kaution angegeben haben?"],
        "fr": ["Quelle carte avez-vous laissée en garantie ?", "Pourriez-vous me dire quelle carte vous avez donnée en garantie ?"],
        "it": ["Quale carta ha lasciato come deposito?", "Mi può dire quale carta ci ha lasciato come deposito?"],
    },
    "arrival_window": {
        "en": ["When did you tell us you would arrive?", "Could you tell me what arrival time you gave us?"],
        "de": ["Wann hatten Sie uns Ihre Ankunft angekündigt?", "Können Sie mir sagen, für wann Sie Ihre Ankunft angekündigt hatten?"],
        "fr": ["À quelle heure nous aviez-vous annoncé votre arrivée ?", "Pourriez-vous me dire quelle heure d'arrivée vous nous aviez indiquée ?"],
        "it": ["A che ora ci aveva detto che sarebbe arrivato?", "Mi può dire quale orario di arrivo ci aveva indicato?"],
    },
    "checkout_day": {
        "en": ["On which day do you check out?", "Could you tell me which day you are checking out?"],
        "de": ["An welchem Tag reisen Sie ab?", "Können Sie mir sagen, an welchem Tag Sie abreisen?"],
        "fr": ["Quel jour quittez-vous l'hôtel ?", "Pourriez-vous me dire quel jour vous quittez l'hôtel ?"],
        "it": ["In che giorno lascia l'hotel?", "Mi può dire in che giorno lascia l'hotel?"],
    },
    "nights": {
        "en": ["How many nights are you staying with us?", "Could you tell me how many nights you are staying with us?"],
        "de": ["Wie viele Nächte bleiben Sie bei uns?", "Können Sie mir sagen, wie viele Nächte Sie bei uns bleiben?"],
        "fr": ["Combien de nuits restez-vous chez nous ?", "Pourriez-vous me dire combien de nuits vous restez chez nous ?"],
        "it": ["Quante notti resta da noi?", "Mi può dire quante notti si ferma da noi?"],
    },
    "room_view": {
        "en": ["What does your room look out on?", "Could you tell me what you see from your room window?"],
        "de": ["Worauf blickt Ihr Zimmer?", "Können Sie mir sagen, was Sie aus Ihrem Zimmerfenster sehen?"],
        "fr": ["Sur quoi donne votre chambre ?", "Pourriez-vous me dire ce que vous voyez de la fenêtre de votre chambre ?"],
        "it": ["Su che cosa si affaccia la sua camera?", "Mi può dire che cosa vede dalla finestra della sua camera?"],
    },
    "room_beds": {
        "en": ["What kind of bed is in your room?", "Could you tell me what kind of bed your room has?"],
        "de": ["Was für ein Bett steht in Ihrem Zimmer?", "Können Sie mir sagen, was für ein Bett in Ihrem Zimmer steht?"],
        "fr": ["Quel type de lit y a-t-il dans votre chambre ?", "Pourriez-vous me dire quel type de lit se trouve dans votre chambre ?"],
        "it": ["Che tipo di letto c'è nella sua camera?", "Mi può dire che tipo di letto c'è nella sua camera?"],
    },
    "minibar_snack": {
        "en": ["Which snack from the minibar did you have?", "Could you tell me which snack you took from the minibar?"],
        "de": ["Welchen Snack aus der Minibar hatten Sie?", "Können Sie mir sagen, welchen Snack Sie aus der Minibar genommen haben?"],
        "fr": ["Quel en-cas du minibar avez-vous pris ?", "Pourriez-vous me dire quel en-cas vous avez pris dans le minibar ?"],
        "it": ["Quale snack del minibar ha preso?", "Mi può dire quale snack ha preso dal minibar?"],
    },
    "restaurant_items": {
        "en": ["What was on your restaurant bill tonight?", "Could you tell me what you had at the restaurant tonight?"],
        "de": ["Was stand heute Abend auf Ihrer Restaurantrechnung?", "Können Sie mir sagen, was Sie heute Abend im Restaurant hatten?"],
        "fr": ["Qu'y avait-il sur votre addition du restaurant ce soir ?", "Pourriez-vous me dire ce que vous avez pris au restaurant ce soir ?"],
        "it": ["Che cosa c'era sul suo conto del ristorante stasera?", "Mi può dire che cosa ha preso al ristorante stasera?"],
    },
    "table_time": {
        "en": ["For what time did you book a table?", "Could you tell me what time your table was booked for?"],
        "de": ["Für wann haben Sie einen Tisch reserviert?", "Können Sie mir sagen, für welche Uhrzeit Sie einen Tisch reserviert haben?"],
        "fr": ["Pour quelle heure avez-vous réservé une table ?", "Pourriez-vous me dire pour quelle heure vous avez réservé une table ?"],
        "it": ["Per che ora ha prenotato un tavolo?", "Mi può dire per che ora ha prenotato il tavolo?"],
    },
}

# Templates with slots (the backend may use placeholders); slot values are translated by prompts.fill().
SLOT_TEMPLATES = [
    ({"id": "outlet_items", "family": "bar", "text": {"en": "What did you order at {outlet} {when}?", "de": "Was haben Sie {when} in {outlet} bestellt?"}},
     [{"outlet": "bar", "when": "this evening"}, {"outlet": "bar", "when": "last night"}],
     {"en": ["What did you order at the bar {w}?", "Could you tell me what you ordered at the bar {w}?"],
      "de": ["Was haben Sie {w} an der Bar bestellt?", "Können Sie mir sagen, was Sie {w} an der Bar bestellt haben?"],
      "fr": ["Qu'avez-vous commandé au bar {w} ?", "Pourriez-vous me dire ce que vous avez commandé au bar {w} ?"],
      "it": ["Che cosa ha ordinato al bar {w}?", "Mi può dire che cosa ha ordinato al bar {w}?"]}),
]
WHEN = {"this evening": {"en": "this evening", "de": "heute Abend", "fr": "ce soir", "it": "stasera"},
        "last night": {"en": "last night", "de": "gestern Abend", "fr": "hier soir", "it": "ieri sera"}}


def examples(split: str) -> list[dict]:
    out = []
    for t in TEMPLATES:
        held = t["id"] in HELD_OUT_TEMPLATES
        if split == "valid":  # no separate phrase valid set: every non-held-out phrasing is used for training
            continue
        if (split == "test") != held:
            continue
        for lang in ("en", "de", "fr", "it"):
            refs = TEACHER.get(t["id"], {}).get(lang, [])
            if split == "valid":
                refs = refs[:1]
            elif split == "train":
                pass
            tpl = {"id": t["id"], "family": t["family"], "text": t["text"]}
            if split == "test":
                out.append({"task": "phrase", "template": tpl, "lang": lang, "slots": {}, "target": refs[0] if refs else None,
                            "references": refs, "kind": "held_out_template"})
            else:
                for r in refs:
                    out.append({"task": "phrase", "template": tpl, "lang": lang, "slots": {}, "target": r, "references": refs, "kind": "teacher"})
    if split == "train":
        for tpl, slot_sets, targets in SLOT_TEMPLATES:
            for slots in slot_sets:
                for lang in ("en", "de", "fr", "it"):
                    w = WHEN[slots["when"]][lang]
                    for r in targets[lang]:
                        out.append({"task": "phrase", "template": tpl, "lang": lang, "slots": slots, "target": r.format(w=w),
                                    "references": [x.format(w=w) for x in targets[lang]], "kind": "teacher_slots"})
    if split == "valid":  # valid = first phrasing of train templates (also in train): only a loss monitor
        pass
    return out


# Words that must never appear in a phrased question (option leak check per template field).
def leak_words(template_id: str) -> list[str]:
    from common import TABLES, TEMPLATE_BY_ID
    t = TEMPLATE_BY_ID.get(template_id)
    if not t:
        return []
    words = set()
    own = " ".join(t["text"].values()).casefold()  # words of the question itself are not a leak
    own_words = set(own.replace("?", " ").replace("'", " ").split())
    for key, labs in TABLES[t["field"]].items():
        for lab in labs.values():
            for w in lab.replace("(", " ").replace(")", " ").replace("/", " ").split():
                wl = w.lower()
                if (len(wl) >= 5 or wl[:1].isdigit()) and wl not in own_words and wl not in {"glass", "minibar", "booking", "hotel", "check", "chambre", "camera", "zimmer"}:
                    words.add(wl)
    return sorted(words)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "..", "data", "finetune", "structured"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rng = random.Random("phrase")
    for split in ("train", "valid", "test"):
        rows = examples(split)
        rng.shuffle(rows)
        with open(os.path.join(a.out, f"phrase_{split}.jsonl"), "w") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(split, len(rows))
