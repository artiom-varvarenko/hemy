"""Fixed guest-facing texts and option labels in English, Deutsch, Français, Italiano (polite forms).

Code owns every fixed fact (times, numbers, room); Apertus only phrases frames around them.
The HUMAN message is always this fixed text, so an unknown room and a refusal are byte-identical.
"""
from __future__ import annotations

import os
import re
import unicodedata
from datetime import date

from . import i18n_more as _more

# en/de/fr/it live in this file's tables; Russian (5th) and Dutch (6th) live in i18n_more.py (Sat 5 Dec)
LANGS = ("en", "de", "fr", "it") + _more.MORE_LANGS


def lang_or_en(lang: str | None) -> str:
    if not isinstance(lang, str):   # a list or a number in the JSON body: English, not a 500
        return "en"
    lang = (lang or "en").strip().lower()[:2]
    return lang if lang in LANGS else "en"


def t(key: str, lang: str, **slots) -> str:
    table = (TEXT_EVENING if os.environ.get("HEMY_SAY", "").strip().lower() == "evening" else TEXT)[key]
    s = table.get(lang_or_en(lang)) or table["en"]
    return s.format(**slots) if slots else s


def fold(s: str) -> str:
    """Case- and accent-insensitive form for matching names and labels."""
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return s.casefold().replace("ß", "ss").strip()


TEXT: dict[str, dict[str, str]] = {
    "dont_know": {"en": "I don't know", "de": "Ich weiss es nicht", "fr": "Je ne sais pas", "it": "Non lo so"},
    "confirm": {"en": "Did you mean “{label}”?", "de": "Meinten Sie „{label}“?",
                "fr": "Vouliez-vous dire « {label} » ?", "it": "Intendeva «{label}»?"},
    "retry": {"en": "Sorry, I did not quite understand. Please tap one of the answers.",
              "de": "Entschuldigung, das habe ich nicht ganz verstanden. Bitte tippen Sie auf eine der Antworten.",
              "fr": "Pardon, je n'ai pas bien compris. Veuillez toucher l'une des réponses.",
              "it": "Mi scusi, non ho capito bene. Tocchi una delle risposte, per favore."},
    # ---- wave 2 (docs/night/WAVE2.md 3.2, 4.1): a spoken answer, and "I lost my key" in Ask Hemy
    "heard": {"en": "I understood: “{label}”.", "de": "Ich habe verstanden: „{label}“.",
              "fr": "J'ai compris : « {label} ».", "it": "Ho capito: «{label}»."},
    "heard_none": {"en": "Sorry, I didn't catch that. Please say it again or tap your answer.",
                   "de": "Entschuldigung, das habe ich nicht verstanden. Bitte sagen Sie es nochmals oder tippen Sie auf Ihre Antwort.",
                   "fr": "Pardon, je n'ai pas compris. Veuillez le redire ou toucher votre réponse.",
                   "it": "Mi scusi, non ho capito. Lo ripeta, per favore, o tocchi la Sua risposta."},
    "heard_taps": {"en": "Sorry, I still didn't understand. Please tap your answer.",
                   "de": "Entschuldigung, ich habe es wieder nicht verstanden. Bitte tippen Sie auf Ihre Antwort.",
                   "fr": "Pardon, je n'ai toujours pas compris. Veuillez toucher votre réponse.",
                   "it": "Mi scusi, non ho ancora capito. Tocchi la Sua risposta, per favore."},
    "lostkey_tap": {"en": "I can let you back into your room: tap “Lost key” on the start screen and answer a few questions about your stay.",
                    "de": "Ich kann Sie wieder ins Zimmer lassen: Tippen Sie auf dem Startbildschirm auf «Schlüssel verloren» und beantworten Sie ein paar Fragen zu Ihrem Aufenthalt.",
                    "fr": "Je peux vous laisser rentrer dans votre chambre : touchez « Clé perdue » sur l’écran d’accueil et répondez à quelques questions sur votre séjour.",
                    "it": "Posso farLa rientrare in camera: tocchi «Chiave persa» nella schermata iniziale e risponda ad alcune domande sul Suo soggiorno."},
    # ---- porter 'say' kinds (replay / fallback texts)
    "greet": {"en": "Good evening, I am Hemy, the hotel's AI assistant. I am sorry about your key. I will ask you a few short questions about your stay, then I can help you.",
              "de": "Guten Abend, ich bin Hemy, die KI-Assistenz des Hotels. Das mit Ihrem Schlüssel tut mir leid. Ich stelle Ihnen ein paar kurze Fragen zu Ihrem Aufenthalt, dann kann ich Ihnen helfen.",
              "fr": "Bonsoir, je suis Hemy, l'assistant IA de l'hôtel. Je suis désolé pour votre clé. Je vais vous poser quelques courtes questions sur votre séjour, puis je pourrai vous aider.",
              "it": "Buonasera, sono Hemy, l'assistente IA dell'hotel. Mi dispiace per la Sua chiave. Le farò alcune brevi domande sul Suo soggiorno, poi potrò aiutarLa."},
    "explain": {"en": "I only ask about your own stay with us. I take no photo and make no recording; I keep one line per try, without your answers. If you are not sure, tap “I don't know”.",
                "de": "Ich frage nur nach Ihrem eigenen Aufenthalt bei uns. Ich mache kein Foto und keine Aufnahme; ich speichere eine Zeile pro Versuch, ohne Ihre Antworten. Wenn Sie unsicher sind, tippen Sie auf „Ich weiss es nicht“.",
                "fr": "Je ne pose des questions que sur votre propre séjour chez nous. Je ne prends aucune photo et ne fais aucun enregistrement ; je garde une ligne par essai, sans vos réponses. En cas de doute, touchez « Je ne sais pas ».",
                "it": "Le chiedo solo del Suo soggiorno da noi. Non scatto foto e non faccio registrazioni; conservo una riga per tentativo, senza le Sue risposte. In caso di dubbio, tocchi «Non lo so»."},
    "calm": {"en": "No problem, take your time. There is no rush.",
             "de": "Kein Problem, lassen Sie sich Zeit. Es eilt nicht.",
             "fr": "Aucun problème, prenez votre temps. Rien ne presse.",
             "it": "Nessun problema, faccia con calma. Non c'è fretta."},
    "granted_full": {"en": "Thank you. Your new key card for room {room} is ready. It works until {until}. Good night!",
                     "de": "Vielen Dank. Ihre neue Schlüsselkarte für Zimmer {room} ist bereit. Sie gilt bis {until}. Gute Nacht!",
                     "fr": "Merci. Votre nouvelle carte-clé pour la chambre {room} est prête. Elle est valable jusqu'à {until}. Bonne nuit !",
                     "it": "Grazie. La Sua nuova chiave per la camera {room} è pronta. È valida fino a {until}. Buona notte!"},
    "granted_limited": {"en": "Thank you. Your key card for room {room} is ready and works until {until}. For your security we have sent a short message to the e-mail address of your booking, and we will kindly ask for your ID at breakfast.",
                        "de": "Vielen Dank. Ihre Schlüsselkarte für Zimmer {room} ist bereit und gilt bis {until}. Zu Ihrer Sicherheit haben wir eine kurze Nachricht an die E-Mail-Adresse Ihrer Buchung geschickt, und wir bitten Sie beim Frühstück freundlich um Ihren Ausweis.",
                        "fr": "Merci. Votre carte-clé pour la chambre {room} est prête et valable jusqu'à {until}. Pour votre sécurité, nous avons envoyé un court message à l'adresse e-mail de votre réservation, et nous vous demanderons aimablement une pièce d'identité au petit-déjeuner.",
                        "it": "Grazie. La Sua chiave per la camera {room} è pronta ed è valida stanotte fino alle {until}. Per la Sua sicurezza abbiamo inviato un breve messaggio all'indirizzo e-mail della prenotazione e a colazione Le chiederemo gentilmente un documento d'identità."},
    "handover": {"en": "For your security I cannot issue a key on my own this time. Our manager will help you right away: please call {night_number} or use the phone next to the reception. Thank you for your patience.",
                 "de": "Zu Ihrer Sicherheit kann ich diesmal nicht selbst einen Schlüssel ausgeben. Unsere Hotelleitung hilft Ihnen sofort: Bitte rufen Sie {night_number} an oder benutzen Sie das Telefon neben der Rezeption. Vielen Dank für Ihre Geduld.",
                 "fr": "Pour votre sécurité, je ne peux pas émettre de clé moi-même cette fois-ci. Notre responsable va vous aider tout de suite : veuillez appeler le {night_number} ou utiliser le téléphone à côté de la réception. Merci de votre patience.",
                 "it": "Per la Sua sicurezza questa volta non posso emettere una chiave da solo. Il nostro responsabile La aiuterà subito: chiami il {night_number} o usi il telefono accanto alla reception. Grazie per la pazienza."},
    # night call (docs/night/NIGHT-CALL.md, HEMY_NIGHT_CALL=on): the HUMAN result's fixed text instead of "handover".
    # Hemy has alerted the manager (no voice or video link: never "calls you" or "sees you"); the night number
    # stays in the result's night_number field for the robot screen's fallback.
    "handover_call": {"en": "For your security I cannot issue a key on my own this time. I have alerted our manager. Please stay here with me.",
                      "de": "Zu Ihrer Sicherheit kann ich diesmal nicht selbst einen Schlüssel ausgeben. Ich habe unsere Hotelleitung benachrichtigt. Bitte bleiben Sie hier bei mir.",
                      "fr": "Pour votre sécurité, je ne peux pas délivrer de clé moi-même cette fois. J’ai prévenu notre responsable. Restez ici avec moi, s’il vous plaît.",
                      "it": "Per la Sua sicurezza questa volta non posso rilasciare una chiave da solo. Ho avvisato il nostro responsabile. Rimanga qui con me, per favore."},
    "checkin_welcome": {"en": "Welcome to Hotel Apertus Basel! I am Hemy. I will check you in in a few steps.",
                        "de": "Willkommen im Hotel Apertus Basel! Ich bin Hemy. Ich checke Sie in wenigen Schritten ein.",
                        "fr": "Bienvenue à l'Hotel Apertus Basel ! Je suis Hemy. Je vais faire votre enregistrement en quelques étapes.",
                        "it": "Le do il benvenuto all'Hotel Apertus Basel! Sono Hemy. Faccio il Suo check-in in pochi passi."},
    "checkin_done": {"en": "You are checked in. Your room is {room} on floor {floor}. Breakfast is served {hours}. Enjoy your stay!",
                     "de": "Sie sind eingecheckt. Ihr Zimmer ist {room} im {floor}. Stock. Frühstück gibt es {hours}. Einen schönen Aufenthalt!",
                     "fr": "Votre enregistrement est terminé. Votre chambre est la {room}, à l'étage {floor}. Le petit-déjeuner est servi {hours}. Bon séjour !",
                     "it": "Il check-in è completato. La Sua camera è la {room}, al {floor}° piano. La colazione è servita {hours}. Buon soggiorno!"},
    # ---- result titles
    "title_full": {"en": "Your key is ready", "de": "Ihr Schlüssel ist bereit", "fr": "Votre clé est prête", "it": "La Sua chiave è pronta"},
    "title_limited": {"en": "Your key is ready for tonight", "de": "Ihr Schlüssel ist für heute Nacht bereit",
                      "fr": "Votre clé est prête pour cette nuit", "it": "La Sua chiave è pronta per questa notte"},
    "title_human": {"en": "Our manager will help you", "de": "Unsere Hotelleitung hilft Ihnen",
                    "fr": "Notre responsable va vous aider", "it": "Il nostro responsabile La aiuterà"},
    # ---- notices
    "was_this_you": {"en": "Was this you? A key card for room {room} was issued at {time} tonight at Hemy. If this was not you, tap here to block it.",
                     "de": "Waren Sie das? Heute Nacht um {time} wurde bei Hemy eine Schlüsselkarte für Zimmer {room} ausgegeben. Wenn Sie das nicht waren, tippen Sie hier, um sie zu sperren.",
                     "fr": "Était-ce vous ? Une carte-clé pour la chambre {room} a été émise cette nuit à {time} par Hemy. Si ce n'était pas vous, touchez ici pour la bloquer.",
                     "it": "Era Lei? Questa notte alle {time} Hemy ha emesso una chiave per la camera {room}. Se non era Lei, tocchi qui per bloccarla."},
    # night call: the line added to that notice when the manager released the key from the staff page
    "was_this_you_released": {"en": "Our manager released this key after Hemy had alerted them.",
                              "de": "Unsere Hotelleitung hat diesen Schlüssel freigegeben, nachdem Hemy sie benachrichtigt hatte.",
                              "fr": "Notre responsable a délivré cette clé après avoir été prévenu par Hemy.",
                              "it": "Il nostro responsabile ha rilasciato questa chiave dopo essere stato avvisato da Hemy."},
    # ---- request confirmations
    # added to a request typed at the kiosk without proof of the room (it is stored as unverified)
    "req_unverified": {"en": "The reception will confirm it with you.", "de": "Die Rezeption bestätigt es Ihnen noch.",
                       "fr": "La réception vous le confirmera.", "it": "La reception Glielo confermerà."},
    "req_wake_up": {"en": "Your wake-up call is booked for {detail}.", "de": "Ihr Weckruf ist für {detail} gebucht.",
                    "fr": "Votre appel de réveil est prévu à {detail}.", "it": "La Sua sveglia telefonica è prenotata per le {detail}."},
    "req_taxi": {"en": "Your taxi is booked ({detail}).", "de": "Ihr Taxi ist bestellt ({detail}).",
                 "fr": "Votre taxi est réservé ({detail}).", "it": "Il Suo taxi è prenotato ({detail})."},
    "req_extra_towels": {"en": "Extra towels are on their way to your room.", "de": "Zusätzliche Handtücher sind unterwegs zu Ihrem Zimmer.",
                         "fr": "Des serviettes supplémentaires arrivent dans votre chambre.", "it": "Gli asciugamani in più stanno arrivando in camera."},
    "req_extra_pillow": {"en": "An extra pillow is on its way to your room.", "de": "Ein zusätzliches Kissen ist unterwegs zu Ihrem Zimmer.",
                         "fr": "Un oreiller supplémentaire arrive dans votre chambre.", "it": "Un cuscino in più sta arrivando in camera."},
    "req_luggage_storage": {"en": "We will gladly keep your luggage at the reception.", "de": "Wir bewahren Ihr Gepäck gerne an der Rezeption auf.",
                            "fr": "Nous gardons volontiers vos bagages à la réception.", "it": "Custodiamo volentieri i Suoi bagagli alla reception."},
    "req_parking": {"en": "A parking space is reserved for you.", "de": "Ein Parkplatz ist für Sie reserviert.",
                    "fr": "Une place de parking vous est réservée.", "it": "Un posto auto è riservato per Lei."},
    "req_iron": {"en": "An iron is on its way to your room.", "de": "Ein Bügeleisen ist unterwegs zu Ihrem Zimmer.",
                 "fr": "Un fer à repasser arrive dans votre chambre.", "it": "Un ferro da stiro sta arrivando in camera."},
    "req_late_checkout": {"en": "Late check-out is noted until {detail}.", "de": "Später Check-out ist bis {detail} vermerkt.",
                          "fr": "Le départ tardif est noté jusqu'à {detail}.", "it": "Il check-out posticipato è annotato fino alle {detail}."},
    "req_table_booking": {"en": "Your table is reserved for {detail}.", "de": "Ihr Tisch ist für {detail} reserviert.",
                          "fr": "Votre table est réservée pour {detail}.", "it": "Il Suo tavolo è prenotato per le {detail}."},
    "req_spa_booking": {"en": "Your spa time is booked for {detail}.", "de": "Ihr Spa-Termin ist für {detail} gebucht.",
                        "fr": "Votre créneau au spa est réservé pour {detail}.", "it": "Il Suo turno alla spa è prenotato per le {detail}."},
}

# ---------------------------------------------------------------- option labels
# Catalog values (English names from catalog.yaml) -> de / fr / it. English is the catalog name itself.
VALUE_LABELS: dict[str, tuple[str, str, str]] = {
    # minibar
    "Mineral water": ("Mineralwasser", "Eau minérale", "Acqua minerale"),
    "Orange juice": ("Orangensaft", "Jus d'orange", "Succo d'arancia"),
    "Beer (Feldschlösschen)": ("Bier (Feldschlösschen)", "Bière (Feldschlösschen)", "Birra (Feldschlösschen)"),
    "White wine (Chasselas)": ("Weisswein (Chasselas)", "Vin blanc (Chasselas)", "Vino bianco (Chasselas)"),
    "Lindt chocolate": ("Lindt-Schokolade", "Chocolat Lindt", "Cioccolato Lindt"),
    "Salted peanuts": ("Gesalzene Erdnüsse", "Cacahuètes salées", "Arachidi salate"),
    "Paprika chips": ("Paprika-Chips", "Chips au paprika", "Patatine alla paprika"),
    "Gummy bears": ("Gummibärchen", "Oursons en gomme", "Orsetti gommosi"),
    "Ricola drops": ("Ricola-Bonbons", "Bonbons Ricola", "Caramelle Ricola"),
    "Basler Läckerli": ("Basler Läckerli", "Läckerli de Bâle", "Läckerli di Basilea"),
    # bar
    "Hot chocolate": ("Heisse Schokolade", "Chocolat chaud", "Cioccolata calda"),
    "Beer": ("Bier", "Bière", "Birra"),
    "Glass of red wine": ("Glas Rotwein", "Verre de vin rouge", "Bicchiere di vino rosso"),
    "Glass of white wine": ("Glas Weisswein", "Verre de vin blanc", "Bicchiere di vino bianco"),
    "Gin tonic": ("Gin Tonic", "Gin tonic", "Gin tonic"),
    "Apple juice": ("Apfelsaft", "Jus de pomme", "Succo di mela"),
    "Ice tea": ("Eistee", "Thé froid", "Tè freddo"),
    # restaurant
    "Zürcher Geschnetzeltes": ("Zürcher Geschnetzeltes", "Émincé à la zurichoise", "Sminuzzato alla zurighese"),
    "Cheese fondue": ("Käsefondue", "Fondue au fromage", "Fonduta di formaggio"),
    "Caesar salad": ("Caesar Salad", "Salade César", "Insalata Caesar"),
    "Fish of the day": ("Fisch des Tages", "Poisson du jour", "Pesce del giorno"),
    "Vegetable curry": ("Gemüsecurry", "Curry de légumes", "Curry di verdure"),
    # room service
    "Club sandwich": ("Club-Sandwich", "Club sandwich", "Club sandwich"),
    "Soup of the day": ("Tagessuppe", "Soupe du jour", "Zuppa del giorno"),
    "Fruit plate": ("Früchteteller", "Assiette de fruits", "Piatto di frutta"),
    "Cheese plate": ("Käseteller", "Assiette de fromages", "Piatto di formaggi"),
    # price bands
    "under CHF 150": ("unter CHF 150", "moins de CHF 150", "meno di CHF 150"),
    "over CHF 260": ("über CHF 260", "plus de CHF 260", "oltre CHF 260"),
    # channels
    "direct (hotel website)": ("Direkt (Hotel-Website)", "En direct (site de l'hôtel)", "Direttamente (sito dell'hotel)"),
    "phone": ("Telefonisch", "Par téléphone", "Per telefono"),
    "travel agent": ("Reisebüro", "Agence de voyages", "Agenzia di viaggi"),
    "company booking": ("Über meine Firma", "Par mon entreprise", "Tramite la mia azienda"),
    # card types
    "Maestro/debit": ("Maestro/Debitkarte", "Maestro/carte de débit", "Maestro/carta di debito"),
    "cash deposit": ("Bardepot", "Dépôt en espèces", "Deposito in contanti"),
    # special requests
    "quiet room": ("Ruhiges Zimmer", "Chambre calme", "Camera tranquilla"),
    "high floor": ("Hohe Etage", "Étage élevé", "Piano alto"),
    "baby cot": ("Babybett", "Lit bébé", "Culla"),
    "extra bed": ("Zusatzbett", "Lit supplémentaire", "Letto aggiuntivo"),
    "early check-in": ("Früher Check-in", "Arrivée anticipée", "Check-in anticipato"),
    "late arrival": ("Späte Ankunft", "Arrivée tardive", "Arrivo in tarda serata"),
    "feather-free pillows": ("Federfreie Kissen", "Oreillers sans plumes", "Cuscini senza piume"),
    "parking space": ("Parkplatz", "Place de parking", "Posto auto"),
}

# English labels that differ from the raw value (ids, lower-case catalog values)
EN_LABELS = {
    "direct (hotel website)": "Directly (hotel website)", "phone": "By phone", "travel agent": "Travel agent",
    "company booking": "Through my company", "cash deposit": "Cash deposit",
    "quiet room": "Quiet room", "high floor": "High floor", "baby cot": "Baby cot", "extra bed": "Extra bed",
    "early check-in": "Early check-in", "late arrival": "Late arrival", "feather-free pillows": "Feather-free pillows",
    "parking space": "Parking space", "under CHF 150": "Under CHF 150", "over CHF 260": "Over CHF 260",
}

# id-like values -> (en, de, fr, it)
ID_LABELS: dict[str, tuple[str, str, str, str]] = {
    # request kinds
    "wake_up": ("Wake-up call", "Weckruf", "Appel de réveil", "Sveglia telefonica"),
    "taxi": ("Taxi", "Taxi", "Taxi", "Taxi"),
    "extra_towels": ("Extra towels", "Zusätzliche Handtücher", "Serviettes supplémentaires", "Asciugamani in più"),
    "extra_pillow": ("Extra pillow", "Zusätzliches Kissen", "Oreiller supplémentaire", "Cuscino in più"),
    "luggage_storage": ("Luggage storage", "Gepäckaufbewahrung", "Consigne à bagages", "Deposito bagagli"),
    "parking": ("Parking", "Parkplatz", "Parking", "Parcheggio"),
    "iron": ("Iron", "Bügeleisen", "Fer à repasser", "Ferro da stiro"),
    "late_checkout": ("Late check-out", "Später Check-out", "Départ tardif", "Check-out posticipato"),
    "table_booking": ("Table reservation", "Tischreservierung", "Réservation de table", "Prenotazione del tavolo"),
    "spa_booking": ("Spa booking", "Spa-Reservierung", "Réservation au spa", "Prenotazione spa"),
    # hemy topics
    "breakfast": ("Breakfast", "Frühstück", "Petit-déjeuner", "Colazione"),
    "wifi": ("Wi-Fi", "WLAN", "Wi-Fi", "Wi-Fi"),
    "gym_spa": ("Gym and spa", "Fitness und Spa", "Salle de sport et spa", "Palestra e spa"),
    "restaurant": ("Restaurant", "Restaurant", "Restaurant", "Ristorante"),
    "bar": ("Bar", "Bar", "Bar", "Bar"),
    "checkout": ("Check-out", "Check-out", "Départ", "Check-out"),
    "taxi_transport": ("Taxi and transport", "Taxi und Verkehr", "Taxi et transports", "Taxi e trasporti"),
    "sightseeing": ("Sightseeing", "Sehenswürdigkeiten", "Visites", "Cose da vedere"),
    "laundry": ("Laundry", "Wäscheservice", "Blanchisserie", "Lavanderia"),
    "luggage": ("Luggage", "Gepäck", "Bagages", "Bagagli"),
    "other": ("Something else", "Etwas anderes", "Autre chose", "Altro"),
    # minibar categories
    "mb:nothing": ("Nothing", "Nichts", "Rien", "Niente"),
    "mb:drinks": ("Only drinks", "Nur Getränke", "Seulement des boissons", "Solo bevande"),
    "mb:snacks": ("Only snacks", "Nur Snacks", "Seulement des en-cas", "Solo snack"),
    "mb:both": ("Drinks and snacks", "Getränke und Snacks", "Des boissons et des en-cas", "Bevande e snack"),
    # outlets (charges)
    "ch:none": ("Nothing charged to my room", "Nichts aufs Zimmer gebucht", "Rien sur la note de la chambre", "Nulla addebitato alla camera"),
    "ch:bar": ("The bar", "Die Bar", "Le bar", "Il bar"),
    "ch:restaurant": ("The restaurant", "Das Restaurant", "Le restaurant", "Il ristorante"),
    "ch:room_service": ("Room service", "Zimmerservice", "Le service en chambre", "Il servizio in camera"),
    # taxi destinations
    "dest:airport": ("The airport (EuroAirport)", "Zum Flughafen (EuroAirport)", "À l'aéroport (EuroAirport)", "All'aeroporto (EuroAirport)"),
    "dest:station": ("Basel SBB railway station", "Zum Bahnhof Basel SBB", "À la gare de Bâle CFF", "Alla stazione di Basilea FFS"),
    "dest:badischer": ("Basel Badischer Bahnhof", "Zum Badischen Bahnhof", "À la gare badoise", "Alla stazione badese"),
    "dest:city_centre": ("The city centre", "In die Innenstadt", "Au centre-ville", "In centro"),
    "dest:messe": ("Messe Basel (exhibition centre)", "Zur Messe Basel", "À la Foire de Bâle (Messe)", "Alla Fiera di Basilea (Messe)"),
    # views and beds
    "view:courtyard": ("The courtyard", "Auf den Innenhof", "Sur la cour", "Sul cortile"),
    "view:street": ("The street", "Auf die Strasse", "Sur la rue", "Sulla strada"),
    "view:rhine": ("The Rhine", "Auf den Rhein", "Sur le Rhin", "Sul Reno"),
    "view:garden": ("The garden", "Auf den Garten", "Sur le jardin", "Sul giardino"),
    "beds:one_single": ("One single bed", "Ein Einzelbett", "Un lit simple", "Un letto singolo"),
    "beds:one_double": ("One double bed", "Ein Doppelbett", "Un lit double", "Un letto matrimoniale"),
    "beds:two_single": ("Two single beds", "Zwei Einzelbetten", "Deux lits simples", "Due letti singoli"),
    "beds:double_sofa": ("A double bed and a sofa bed", "Ein Doppelbett und ein Schlafsofa", "Un lit double et un canapé-lit", "Un letto matrimoniale e un divano letto"),
    # yes / no
    "yes": ("Yes", "Ja", "Oui", "Sì"),
    "no": ("No", "Nein", "Non", "No"),
    "bf:yes": ("Yes, breakfast is included", "Ja, Frühstück ist inbegriffen", "Oui, le petit-déjeuner est inclus", "Sì, la colazione è inclusa"),
    "bf:no": ("No, breakfast is not included", "Nein, ohne Frühstück", "Non, sans petit-déjeuner", "No, senza colazione"),
    # counts
    "n:1": ("1", "1", "1", "1"), "n:2": ("2", "2", "2", "2"), "n:3": ("3", "3", "3", "3"),
    "n:4+": ("4 or more", "4 oder mehr", "4 ou plus", "4 o più"),
}

_AND = {"en": " and ", "de": " und ", "fr": " et ", "it": " e "}
_OUTLET_LOWER = {"bar": ("the bar", "die Bar", "le bar", "il bar"),
                 "restaurant": ("the restaurant", "das Restaurant", "le restaurant", "il ristorante"),
                 "room_service": ("room service", "der Zimmerservice", "le service en chambre", "il servizio in camera")}
_WEEKDAYS = {
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "de": ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"],
    "fr": ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"],
    "it": ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"],
}
_MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    "de": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"],
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
    "it": ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"],
}
_MEAL = {
    "lunch": ("lunch", "Mittagessen", "déjeuner", "pranzo"),
    "dinner": ("dinner", "Abendessen", "dîner", "cena"),
}
_DAYREL = {
    0: ("Today", "Heute", "Aujourd'hui", "Oggi"),
    1: ("Yesterday", "Gestern", "Hier", "Ieri"),
    2: ("Two days ago", "Vorgestern", "Avant-hier", "L'altro ieri"),
    3: ("Three days ago", "Vor drei Tagen", "Il y a trois jours", "Tre giorni fa"),
}
_IDX = {"en": 0, "de": 1, "fr": 2, "it": 3}


def date_label(d: date, lang: str) -> str:
    lang = lang_or_en(lang)
    if lang in _more.MORE_LANGS:
        return _more.date_label(d, lang)
    wd, mo = _WEEKDAYS[lang][d.weekday()], _MONTHS[lang][d.month - 1]
    if lang == "en":
        s = f"{wd}, {d.day} {mo}"
    elif lang == "de":
        s = f"{wd}, {d.day}. {mo}"
    else:
        s = f"{wd} {d.day} {mo}"
    return s[:1].upper() + s[1:]


def until_text(dt, lang: str, with_date: bool) -> str:
    """Key validity inside a sentence: '07:00' or '11:00 on Sunday, 6 December' (per language)."""
    lang = lang_or_en(lang)
    if lang in _more.MORE_LANGS:
        return _more.until_text(dt, lang, with_date)
    hm = dt.strftime("%H:%M")
    if not with_date:
        return f"{hm} Uhr" if lang == "de" else hm
    d = dt.date()
    wd, mo = _WEEKDAYS[lang][d.weekday()], _MONTHS[lang][d.month - 1]
    return {"en": f"{hm} on {wd}, {d.day} {mo}", "de": f"{wd}, {d.day}. {mo}, {hm} Uhr",
            "fr": f"{wd} {d.day} {mo} à {hm}", "it": f"{wd} {d.day} {mo} alle {hm}"}[lang]


def window_label(value: str, lang: str) -> str:
    """'before 15:00' / '15:00–18:00' / 'after 21:00' in the guest's language."""
    lang = lang_or_en(lang)
    if lang in _more.MORE_LANGS:
        return _more.window_label(value, lang)
    if value.startswith("before "):
        hh = value[7:]
        return {"en": f"Before {hh}", "de": f"Vor {hh}", "fr": f"Avant {hh}", "it": f"Prima delle {hh}"}[lang]
    if value.startswith("after "):
        hh = value[6:]
        return {"en": f"After {hh}", "de": f"Nach {hh}", "fr": f"Après {hh}", "it": f"Dopo le {hh}"}[lang]
    return value


def party_label(adults: int, children: int, lang: str) -> str:
    lang = lang_or_en(lang)
    if lang in _more.MORE_LANGS:
        return _more.party_label(adults, children, lang)
    if lang == "en":
        a = f"{adults} adult" + ("s" if adults != 1 else "")
        c = f"{children} child" + ("ren" if children != 1 else "")
    elif lang == "de":
        a = "1 erwachsene Person" if adults == 1 else f"{adults} Erwachsene"
        c = f"{children} Kind" + ("er" if children != 1 else "")
    elif lang == "fr":
        a = f"{adults} adulte" + ("s" if adults != 1 else "")
        c = f"{children} enfant" + ("s" if children != 1 else "")
    else:
        a = f"{adults} adult" + ("o" if adults == 1 else "i")
        c = f"{children} bambin" + ("o" if children == 1 else "i")
    return a if children == 0 else a + _AND[lang] + c


def value_label(value: str, lang: str) -> str:
    """Label of one option value. Values are catalog names, ids ('wake_up', 'view:rhine'),
    combined ids ('ch:bar+restaurant'), dates ('date:2026-12-06'), meals ('meal:dinner|1'),
    parties ('party:2|1'), windows ('before 18:00') or times ('06:30')."""
    lang = lang_or_en(lang)
    if lang in _more.MORE_LANGS:
        return _more.value_label(value, lang, lambda v: value_label(v, "en"))
    i = _IDX[lang]
    if value.startswith("date:"):
        return date_label(date.fromisoformat(value[5:]), lang)
    if value.startswith("meal:"):
        meal, rel = value[5:].split("|")
        day = _DAYREL.get(int(rel), _DAYREL[3])[i]
        return f"{day}, {_MEAL[meal][i]}"
    if value.startswith("party:"):
        a, c = value[6:].split("|")
        return party_label(int(a), int(c), lang)
    if value.startswith("ch:") and "+" in value:
        parts = [_OUTLET_LOWER[p][i] for p in value[3:].split("+")]
        s = ", ".join(parts[:-1]) + _AND[lang] + parts[-1]
        return s[:1].upper() + s[1:]
    if value in ID_LABELS:
        return ID_LABELS[value][i]
    if value.startswith(("before ", "after ")):
        return window_label(value, lang)
    if lang == "en":
        return EN_LABELS.get(value, value)
    tr = VALUE_LABELS.get(value)
    return tr[i - 1] if tr else value


# Words that must never appear in a question or an option (health, intimacy, religion, diet).
# Matched at the start of a word ("allerg" catches "allergy"); a trailing "$" means the whole word only
# ("gebet$" is prayer, but "gebeten" = asked must pass).
BANNED_TERMS = [
    # en
    "health", "doctor", "medic", "hospital", "pharmac", "allerg", "pregnan", "illness", "sick", "disab",
    "wheelchair", "religio", "church", "mosque", "synagogue", "pray", "halal", "kosher", "vegetarian", "vegan",
    "gluten", "lactose", "diet", "sexual", "intimate", "boyfriend", "girlfriend", "wife", "husband",
    # de
    "gesundheit", "arzt$", "medikament", "krank", "allergie", "schwanger", "kirche", "gebet$", "diät", "intim",
    # fr
    "santé", "médecin", "médicament", "malad", "enceinte", "église", "prière", "régime", "végétarien", "intime",
    # it
    "salute$", "medico", "farmac", "malat", "incinta", "chiesa", "preghiera", "dieta", "vegetarian", "intimo",
]
_BANNED_RE = [(w, re.compile(r"(?<![0-9a-z])" + re.escape(fold(w.rstrip("$"))) + (r"(?![0-9a-z])" if w.endswith("$") else "")))
              for w in BANNED_TERMS]


def banned_terms_in(text: str) -> list[str]:
    f = fold(text)
    return [w for w, rx in _BANNED_RE if rx.search(f)]


# Night pass (PORTER.md R3, docs/night/MERGE.md): the fixed texts read as a native speaker would, the same words as the
# porter's night templates (prompts.SAY_FIXES_NIGHT): "der KI-Assistent", Swiss quotes, and the manager "is on
# call" instead of a promise of speed nobody guarantees. HEMY_SAY=evening gives the evening's texts (TEXT_EVENING).
# An edit whose old words are gone (a later change of the text) is skipped, never an error at import.
NIGHT_EDITS = {
    ("greet", "de"): ("die KI-Assistenz des Hotels", "der KI-Assistent des Hotels"),
    ("explain", "de"): ("„Ich weiss es nicht“", "«Ich weiss es nicht»"),
    ("handover", "en"): ("Our manager will help you right away:", "Our manager is on call and will help you:"),
    ("handover", "de"): ("Unsere Hotelleitung hilft Ihnen sofort:",
                         "Unsere Hotelleitung ist auf Abruf erreichbar und hilft Ihnen weiter:"),
    ("handover", "fr"): ("Notre responsable va vous aider tout de suite :",
                         "Notre responsable est d'astreinte et va vous aider :"),
    ("handover", "it"): ("Il nostro responsabile La aiuterà subito:",
                         "Il nostro responsabile è reperibile e La aiuterà:"),
    # Saturday 5 Dec (lead's ruling R7, no documents): Hemy never tells a guest to show an ID
    ("granted_limited", "en"): (", and we will kindly ask for your ID at breakfast.",
                                ", and the reception will confirm your stay with you at breakfast."),
    ("granted_limited", "de"): (", und wir bitten Sie beim Frühstück freundlich um Ihren Ausweis.",
                                ", und die Rezeption bestätigt Ihren Aufenthalt beim Frühstück kurz mit Ihnen."),
    ("granted_limited", "fr"): (", et nous vous demanderons aimablement une pièce d'identité au petit-déjeuner.",
                                ", et la réception confirmera votre séjour avec vous au petit-déjeuner."),
    ("granted_limited", "it"): (" e a colazione Le chiederemo gentilmente un documento d'identità.",
                                " e a colazione la reception confermerà con Lei il soggiorno."),
}
TEXT_EVENING: dict[str, dict[str, str]] = {k: dict(v) for k, v in TEXT.items()}
for (_key, _lg), (_old, _new) in NIGHT_EDITS.items():
    if _old in TEXT.get(_key, {}).get(_lg, ""):
        TEXT[_key][_lg] = TEXT[_key][_lg].replace(_old, _new)

# Russian and Dutch: one more entry per key (i18n_more.py); a key without one stays English in t()
for _lg, _rows in _more.TEXT_MORE.items():
    for _key, _s in _rows.items():
        if _key in TEXT:
            TEXT[_key][_lg] = _s
            TEXT_EVENING[_key][_lg] = _s
_AND.update(_more.AND)
_WEEKDAYS.update(_more.WEEKDAYS)
_MONTHS.update(_more.MONTHS)
