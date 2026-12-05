"""Baseline: matching by code alone (catalogue names plus a small translation table). Same interface as reader.py.

read_open_answer(kind, entries, text, lang) -> {"named", "categories", "nothing", "none"}
An entry is named when one of its forms (its catalogue name, its readable form, or a word from the table below,
normalised: lower case, no accents, no punctuation) appears as whole words in the guest's text. No negation, no
corrections. A short table of "nothing", "don't know" and category words is applied in that order when no entry
matched. Standard library only; no model.
"""
try:
    from . import prompts as P  # type: ignore
    from .reader import norm, empty_reading  # type: ignore
except ImportError:
    import prompts as P  # type: ignore
    from reader import norm, empty_reading  # type: ignore

# Translations and everyday words (de, gsw, fr, it, en, a little es/nl). Written by hand for the bench.
FORMS = {
    # bar
    "Espresso": ["espresso", "caffe", "kafi", "cafe", "un cafe", "ein kaffee"],
    "Cappuccino": ["cappuccino", "capuccino", "cappucino", "kapuziner"],
    "Hot chocolate": ["hot chocolate", "heisse schokolade", "chocolat chaud", "cioccolata calda", "ovo",
                      "heissi schoggi", "kakao", "cocoa"],
    "Beer": ["beer", "bier", "bierli", "biere", "birra", "cerveza", "pint", "stange"],
    "Glass of red wine": ["red wine", "rotwein", "vin rouge", "vino rosso", "glass of red", "rote", "rouge", "rosso",
                          "merlot", "pinot noir"],
    "Glass of white wine": ["white wine", "weisswein", "vin blanc", "vino bianco", "glass of white", "wiisse",
                            "blanc", "bianco"],
    "Aperol Spritz": ["aperol", "spritz", "aperol spritz"],
    "Gin tonic": ["gin tonic", "gin and tonic", "gin", "g t"],
    "Whisky": ["whisky", "whiskey", "scotch", "bourbon"],
    "Mineral water": ["mineral water", "water", "wasser", "mineralwasser", "eau", "eau minerale", "acqua",
                      "acqua minerale", "henniez", "sparkling water", "still water"],
    "Apple juice": ["apple juice", "apfelsaft", "jus de pomme", "succo di mela", "suessmost", "apfelschorle"],
    "Ice tea": ["ice tea", "iced tea", "eistee", "the glace", "te freddo", "icetea"],
    "Rivella": ["rivella"],
    # minibar
    "Coca-Cola": ["coca cola", "coke", "cola", "coca"],
    "Orange juice": ["orange juice", "orangensaft", "jus d orange", "succo d arancia", "o saft", "oj"],
    "Beer (Feldschlösschen)": ["beer", "bier", "bierli", "biere", "birra", "feldschlosschen", "feldschloesschen"],
    "White wine (Chasselas)": ["white wine", "weisswein", "vin blanc", "vino bianco", "chasselas", "fendant"],
    "Toblerone": ["toblerone"],
    "Ragusa": ["ragusa"],
    "Lindt chocolate": ["lindt", "lindor"],
    "Salted peanuts": ["peanuts", "erdnusse", "erdnuesse", "cacahuetes", "arachidi", "nuts", "nusse"],
    "Paprika chips": ["chips", "paprika chips", "crisps", "pommes chips", "patatine", "zweifel"],
    "Gummy bears": ["gummy bears", "gummibarchen", "gummibaerchen", "gummibarli", "haribo", "oursons",
                    "orsetti gommosi", "gummies"],
    "Ricola drops": ["ricola", "throat drops", "bonbons", "caramelle", "hustenbonbons", "cough drops"],
    "Basler Läckerli": ["lackerli", "laeckerli", "leckerli", "basler leckerli"],
    # restaurant
    "Zürcher Geschnetzeltes": ["geschnetzeltes", "geschnetzelte", "zurcher", "zuercher", "emince", "zurigo"],
    "Rösti": ["rosti", "roesti", "rösti"],
    "Cheese fondue": ["fondue", "kasefondue", "kaesefondue", "fonduta"],
    "Raclette": ["raclette"],
    "Caesar salad": ["caesar", "caesar salad", "cesar", "salade cesar", "insalata caesar"],
    "Burger": ["burger", "hamburger", "cheeseburger"],
    "Pasta al pomodoro": ["pasta", "pomodoro", "spaghetti", "tomato pasta", "pates", "nudeln", "teigwaren"],
    "Fish of the day": ["fish", "fisch", "poisson", "pesce", "fish of the day", "tagesfisch"],
    "Vegetable curry": ["curry", "gemusecurry", "vegetable curry"],
    "Tiramisu": ["tiramisu"],
    # room_service
    "Club sandwich": ["club sandwich", "sandwich", "clubsandwich"],
    "Pizza Margherita": ["pizza", "margherita", "margarita"],
    "Soup of the day": ["soup", "suppe", "soupe", "zuppa", "minestra", "tagessuppe"],
    "Fruit plate": ["fruit", "fruits", "fruchte", "fruechte", "obst", "fruit plate", "frutta", "obstteller"],
    "Cheese plate": ["cheese plate", "kaseplatte", "kaeseplatte", "plateau de fromages", "formaggi", "cheese"],
    # request_kinds
    "wake_up": ["wake up", "wake up call", "weckruf", "wecken", "geweckt", "reveil", "sveglia", "wakeup"],
    "taxi": ["taxi", "cab", "uber"],
    "extra_towels": ["towels", "towel", "handtuch", "handtucher", "handtuecher", "serviettes", "asciugamani"],
    "extra_pillow": ["pillow", "kissen", "kopfkissen", "oreiller", "cuscino"],
    "luggage_storage": ["luggage", "gepack", "gepaeck", "bagages", "bagagli", "suitcase", "koffer", "bags"],
    "parking": ["parking", "parkplatz", "garage", "parcheggio", "car park"],
    "iron": ["iron", "bugeleisen", "buegeleisen", "fer a repasser", "ferro da stiro"],
    "late_checkout": ["late checkout", "late check out", "spater auschecken", "spaeter auschecken",
                      "depart tardif", "check out tardivo"],
    "table_booking": ["table", "tisch", "reservation", "reservierung", "tavolo"],
    "spa_booking": ["spa", "massage", "massaggio", "wellness", "sauna"],
    # special_requests
    "quiet room": ["quiet", "ruhig", "ruhiges zimmer", "calme", "tranquilla", "silenzio"],
    "high floor": ["high floor", "upper floor", "hohes stockwerk", "oberes stockwerk", "etage eleve",
                   "piano alto"],
    "baby cot": ["cot", "crib", "babybett", "kinderbett", "lit bebe", "culla"],
    "extra bed": ["extra bed", "zusatzbett", "lit supplementaire", "letto aggiuntivo", "rollaway"],
    "early check-in": ["early check in", "fruh einchecken", "frueh einchecken", "fruher check in",
                       "arrivee anticipee", "check in anticipato"],
    "late arrival": ["late arrival", "spate ankunft", "spaete ankunft", "arrivee tardive", "arrivo tardivo",
                     "arrive late"],
    "feather-free pillows": ["feather free", "federfrei", "allergy pillow", "sans plumes", "senza piume",
                             "no feathers"],
    "parking space": ["parking", "parkplatz", "garage", "parcheggio", "car park"],
}

NOTHING = ["nothing", "nichts", "nix", "nuet", "nut", "rien", "niente", "nulla", "nada", "none", "didn t",
           "did not", "never went", "keine", "kein", "pas alle", "non sono"]
DONT_KNOW = ["don t know", "dont know", "don t remember", "dont remember", "not sure", "weiss nicht",
             "weiss es nicht", "keine ahnung", "erinnere mich nicht", "weiss nume", "ka ahnig", "sais pas",
             "sais plus", "souviens pas", "non so", "non ricordo", "no se", "forgot", "vergessen"]
CATEGORIES = ["wine", "wein", "vin", "vino", "chocolate", "schokolade", "schoggi", "chocolat", "cioccolato",
              "drink", "getrank", "boisson", "bevanda", "something sweet", "snack", "snacks", "soft drink",
              "juice", "saft", "jus", "succo", "food", "essen", "cocktail", "alcohol", "coffee", "kaffee",
              "dessert", "salad", "salat", "meat", "fleisch", "cheese", "kase", "fromage", "formaggio", "sweets",
              "susses", "candy"]


def _has(t: str, phrase: str) -> bool:
    p = norm(phrase)
    return bool(p) and (" " + p + " ") in t


def read_open_answer(kind: str, entries: list, text: str, lang: str, *, seed=None, info=None) -> dict:
    t = " " + norm(text) + " "
    named = []
    for e in entries:
        forms = [e, P.display(e)] + FORMS.get(e, [])
        if any(_has(t, f) for f in forms):
            named.append(e)
    if named:
        return {"named": named, "categories": [], "nothing": False, "none": False}
    if any(_has(t, w) for w in DONT_KNOW):
        return empty_reading()
    if any(_has(t, w) for w in NOTHING):
        return {"named": [], "categories": [], "nothing": True, "none": False}
    cats = [w for w in CATEGORIES if _has(t, w)]
    if cats:
        return {"named": [], "categories": cats[:3], "nothing": False, "none": False}
    return empty_reading()
