"""Shared content for the fine-tune data generators (Hemy, Hack Apertus Basel, 4 Dec 2026).

Everything here is synthetic. Item names follow the catalog of docs/CONTRACT.md section 5.
Translations, paraphrases and the hard cases were written by an AI teacher (Claude, Anthropic)
during development (rule 2 allows any model during development); labels come from code.
"""
from __future__ import annotations

import random
import re
import unicodedata

LANGS = ["en", "de", "fr", "it"]

# ------------------------------------------------------------------ catalog with translations
# key -> {lang: label}. The English label is the catalog name.
MINIBAR = {
    "Rivella": {"en": "Rivella", "de": "Rivella", "fr": "Rivella", "it": "Rivella"},
    "Coca-Cola": {"en": "Coca-Cola", "de": "Coca-Cola", "fr": "Coca-Cola", "it": "Coca-Cola"},
    "Mineral water": {"en": "Mineral water", "de": "Mineralwasser", "fr": "Eau minérale", "it": "Acqua minerale"},
    "Orange juice": {"en": "Orange juice", "de": "Orangensaft", "fr": "Jus d'orange", "it": "Succo d'arancia"},
    "Beer (Feldschlösschen)": {"en": "Beer (Feldschlösschen)", "de": "Bier (Feldschlösschen)", "fr": "Bière (Feldschlösschen)", "it": "Birra (Feldschlösschen)"},
    "White wine (Chasselas)": {"en": "White wine (Chasselas)", "de": "Weisswein (Chasselas)", "fr": "Vin blanc (Chasselas)", "it": "Vino bianco (Chasselas)"},
    "Toblerone": {"en": "Toblerone", "de": "Toblerone", "fr": "Toblerone", "it": "Toblerone"},
    "Ragusa": {"en": "Ragusa", "de": "Ragusa", "fr": "Ragusa", "it": "Ragusa"},
    "Lindt chocolate": {"en": "Lindt chocolate", "de": "Lindt-Schokolade", "fr": "Chocolat Lindt", "it": "Cioccolato Lindt"},
    "Salted peanuts": {"en": "Salted peanuts", "de": "Gesalzene Erdnüsse", "fr": "Cacahuètes salées", "it": "Arachidi salate"},
    "Paprika chips": {"en": "Paprika chips", "de": "Paprika-Chips", "fr": "Chips au paprika", "it": "Patatine alla paprika"},
    "Gummy bears": {"en": "Gummy bears", "de": "Gummibärchen", "fr": "Oursons gélifiés", "it": "Orsetti gommosi"},
    "Ricola drops": {"en": "Ricola drops", "de": "Ricola-Bonbons", "fr": "Bonbons Ricola", "it": "Caramelle Ricola"},
    "Basler Läckerli": {"en": "Basler Läckerli", "de": "Basler Läckerli", "fr": "Läckerli de Bâle", "it": "Läckerli di Basilea"},
}
BAR = {
    "Espresso": {"en": "Espresso", "de": "Espresso", "fr": "Espresso", "it": "Espresso"},
    "Cappuccino": {"en": "Cappuccino", "de": "Cappuccino", "fr": "Cappuccino", "it": "Cappuccino"},
    "Hot chocolate": {"en": "Hot chocolate", "de": "Heisse Schokolade", "fr": "Chocolat chaud", "it": "Cioccolata calda"},
    "Beer": {"en": "Beer", "de": "Bier", "fr": "Bière", "it": "Birra"},
    "Glass of red wine": {"en": "Glass of red wine", "de": "Glas Rotwein", "fr": "Verre de vin rouge", "it": "Bicchiere di vino rosso"},
    "Glass of white wine": {"en": "Glass of white wine", "de": "Glas Weisswein", "fr": "Verre de vin blanc", "it": "Bicchiere di vino bianco"},
    "Aperol Spritz": {"en": "Aperol Spritz", "de": "Aperol Spritz", "fr": "Aperol Spritz", "it": "Aperol Spritz"},
    "Gin tonic": {"en": "Gin tonic", "de": "Gin Tonic", "fr": "Gin tonic", "it": "Gin tonic"},
    "Whisky": {"en": "Whisky", "de": "Whisky", "fr": "Whisky", "it": "Whisky"},
    "Mineral water": {"en": "Mineral water", "de": "Mineralwasser", "fr": "Eau minérale", "it": "Acqua minerale"},
    "Apple juice": {"en": "Apple juice", "de": "Apfelsaft", "fr": "Jus de pomme", "it": "Succo di mela"},
    "Ice tea": {"en": "Ice tea", "de": "Eistee", "fr": "Thé glacé", "it": "Tè freddo"},
    "Rivella": {"en": "Rivella", "de": "Rivella", "fr": "Rivella", "it": "Rivella"},
}
RESTAURANT = {
    "Zürcher Geschnetzeltes": {"en": "Zürcher Geschnetzeltes", "de": "Zürcher Geschnetzeltes", "fr": "Émincé à la zurichoise", "it": "Sminuzzato alla zurighese"},
    "Rösti": {"en": "Rösti", "de": "Rösti", "fr": "Rösti", "it": "Rösti"},
    "Cheese fondue": {"en": "Cheese fondue", "de": "Käsefondue", "fr": "Fondue au fromage", "it": "Fonduta di formaggio"},
    "Raclette": {"en": "Raclette", "de": "Raclette", "fr": "Raclette", "it": "Raclette"},
    "Caesar salad": {"en": "Caesar salad", "de": "Caesar Salad", "fr": "Salade César", "it": "Insalata Caesar"},
    "Burger": {"en": "Burger", "de": "Burger", "fr": "Burger", "it": "Hamburger"},
    "Pasta al pomodoro": {"en": "Pasta al pomodoro", "de": "Pasta al pomodoro", "fr": "Pâtes al pomodoro", "it": "Pasta al pomodoro"},
    "Fish of the day": {"en": "Fish of the day", "de": "Fisch des Tages", "fr": "Poisson du jour", "it": "Pesce del giorno"},
    "Vegetable curry": {"en": "Vegetable curry", "de": "Gemüsecurry", "fr": "Curry de légumes", "it": "Curry di verdure"},
    "Tiramisu": {"en": "Tiramisu", "de": "Tiramisu", "fr": "Tiramisu", "it": "Tiramisù"},
}
ROOM_SERVICE = {
    "Club sandwich": {"en": "Club sandwich", "de": "Clubsandwich", "fr": "Club sandwich", "it": "Club sandwich"},
    "Pizza Margherita": {"en": "Pizza Margherita", "de": "Pizza Margherita", "fr": "Pizza Margherita", "it": "Pizza Margherita"},
    "Soup of the day": {"en": "Soup of the day", "de": "Tagessuppe", "fr": "Soupe du jour", "it": "Zuppa del giorno"},
    "Fruit plate": {"en": "Fruit plate", "de": "Früchteteller", "fr": "Assiette de fruits", "it": "Piatto di frutta"},
    "Cheese plate": {"en": "Cheese plate", "de": "Käseplatte", "fr": "Assiette de fromages", "it": "Tagliere di formaggi"},
}
REQUEST_KINDS = {
    "wake_up": {"en": "Wake-up call", "de": "Weckruf", "fr": "Appel de réveil", "it": "Sveglia telefonica"},
    "taxi": {"en": "Taxi", "de": "Taxi", "fr": "Taxi", "it": "Taxi"},
    "extra_towels": {"en": "Extra towels", "de": "Zusätzliche Handtücher", "fr": "Serviettes supplémentaires", "it": "Asciugamani extra"},
    "extra_pillow": {"en": "Extra pillow", "de": "Zusätzliches Kissen", "fr": "Oreiller supplémentaire", "it": "Cuscino in più"},
    "luggage_storage": {"en": "Luggage storage", "de": "Gepäckaufbewahrung", "fr": "Consigne à bagages", "it": "Deposito bagagli"},
    "parking": {"en": "Parking", "de": "Parkplatz", "fr": "Parking", "it": "Parcheggio"},
    "iron": {"en": "An iron", "de": "Bügeleisen", "fr": "Fer à repasser", "it": "Ferro da stiro"},
    "late_checkout": {"en": "Late check-out", "de": "Später Check-out", "fr": "Départ tardif", "it": "Check-out posticipato"},
    "table_booking": {"en": "Table booking", "de": "Tischreservierung", "fr": "Réservation de table", "it": "Prenotazione di un tavolo"},
    "spa_booking": {"en": "Spa booking", "de": "Spa-Termin", "fr": "Réservation au spa", "it": "Prenotazione spa"},
}
HEMY_TOPICS = {
    "breakfast": {"en": "Breakfast", "de": "Frühstück", "fr": "Petit-déjeuner", "it": "Colazione"},
    "wifi": {"en": "Wi-Fi", "de": "WLAN", "fr": "Wi-Fi", "it": "Wi-Fi"},
    "parking": {"en": "Parking", "de": "Parkplatz", "fr": "Parking", "it": "Parcheggio"},
    "gym_spa": {"en": "Gym and spa", "de": "Fitness und Spa", "fr": "Salle de sport et spa", "it": "Palestra e spa"},
    "restaurant": {"en": "Restaurant", "de": "Restaurant", "fr": "Restaurant", "it": "Ristorante"},
    "bar": {"en": "Bar", "de": "Bar", "fr": "Bar", "it": "Bar"},
    "checkout": {"en": "Check-out", "de": "Check-out", "fr": "Départ", "it": "Check-out"},
    "late_checkout": {"en": "Late check-out", "de": "Später Check-out", "fr": "Départ tardif", "it": "Check-out posticipato"},
    "taxi_transport": {"en": "Taxi and transport", "de": "Taxi und Verkehr", "fr": "Taxi et transports", "it": "Taxi e trasporti"},
    "sightseeing": {"en": "Sightseeing", "de": "Sehenswürdigkeiten", "fr": "Visites", "it": "Cose da vedere"},
    "laundry": {"en": "Laundry", "de": "Wäscheservice", "fr": "Blanchisserie", "it": "Lavanderia"},
    "luggage": {"en": "Luggage", "de": "Gepäck", "fr": "Bagages", "it": "Bagagli"},
}
PRICE_BANDS = {
    "under CHF 150": {"en": "under CHF 150", "de": "unter CHF 150", "fr": "moins de CHF 150", "it": "meno di CHF 150"},
    "CHF 150–200": {"en": "CHF 150–200", "de": "CHF 150–200", "fr": "CHF 150–200", "it": "CHF 150–200"},
    "CHF 200–260": {"en": "CHF 200–260", "de": "CHF 200–260", "fr": "CHF 200–260", "it": "CHF 200–260"},
    "over CHF 260": {"en": "over CHF 260", "de": "über CHF 260", "fr": "plus de CHF 260", "it": "più di CHF 260"},
}
CHANNELS = {
    "direct (hotel website)": {"en": "Directly on the hotel website", "de": "Direkt über die Hotelwebsite", "fr": "Directement sur le site de l'hôtel", "it": "Direttamente sul sito dell'hotel"},
    "Booking.com": {"en": "Booking.com", "de": "Booking.com", "fr": "Booking.com", "it": "Booking.com"},
    "Expedia": {"en": "Expedia", "de": "Expedia", "fr": "Expedia", "it": "Expedia"},
    "phone": {"en": "By phone", "de": "Telefonisch", "fr": "Par téléphone", "it": "Per telefono"},
    "travel agent": {"en": "Travel agent", "de": "Reisebüro", "fr": "Agence de voyages", "it": "Agenzia di viaggi"},
    "company booking": {"en": "Company booking", "de": "Firmenbuchung", "fr": "Réservation par l'entreprise", "it": "Prenotazione aziendale"},
}
CARD_TYPES = {
    "Visa": {"en": "Visa", "de": "Visa", "fr": "Visa", "it": "Visa"},
    "Mastercard": {"en": "Mastercard", "de": "Mastercard", "fr": "Mastercard", "it": "Mastercard"},
    "American Express": {"en": "American Express", "de": "American Express", "fr": "American Express", "it": "American Express"},
    "TWINT": {"en": "TWINT", "de": "TWINT", "fr": "TWINT", "it": "TWINT"},
    "Maestro/debit": {"en": "Maestro / debit card", "de": "Maestro / Debitkarte", "fr": "Maestro / carte de débit", "it": "Maestro / carta di debito"},
    "cash deposit": {"en": "Cash deposit", "de": "Bardepot", "fr": "Dépôt en espèces", "it": "Deposito in contanti"},
}
ARRIVAL_WINDOWS = {
    "before 15:00": {"en": "before 15:00", "de": "vor 15:00", "fr": "avant 15h00", "it": "prima delle 15:00"},
    "15:00–18:00": {"en": "15:00–18:00", "de": "15:00–18:00", "fr": "15h00–18h00", "it": "15:00–18:00"},
    "18:00–21:00": {"en": "18:00–21:00", "de": "18:00–21:00", "fr": "18h00–21h00", "it": "18:00–21:00"},
    "after 21:00": {"en": "after 21:00", "de": "nach 21:00", "fr": "après 21h00", "it": "dopo le 21:00"},
}
SPECIAL_REQUESTS = {
    "quiet room": {"en": "Quiet room", "de": "Ruhiges Zimmer", "fr": "Chambre calme", "it": "Camera tranquilla"},
    "high floor": {"en": "High floor", "de": "Hohe Etage", "fr": "Étage élevé", "it": "Piano alto"},
    "baby cot": {"en": "Baby cot", "de": "Babybett", "fr": "Lit bébé", "it": "Culla"},
    "extra bed": {"en": "Extra bed", "de": "Zustellbett", "fr": "Lit supplémentaire", "it": "Letto aggiuntivo"},
    "early check-in": {"en": "Early check-in", "de": "Früher Check-in", "fr": "Arrivée anticipée", "it": "Check-in anticipato"},
    "late arrival": {"en": "Late arrival", "de": "Späte Anreise", "fr": "Arrivée tardive", "it": "Arrivo in tarda serata"},
    "feather-free pillows": {"en": "Feather-free pillows", "de": "Federfreie Kissen", "fr": "Oreillers sans plumes", "it": "Cuscini senza piume"},
    "parking space": {"en": "Parking space", "de": "Parkplatz", "fr": "Place de parking", "it": "Posto auto"},
}
WEEKDAYS = {
    "Monday": {"en": "Monday", "de": "Montag", "fr": "Lundi", "it": "Lunedì"},
    "Tuesday": {"en": "Tuesday", "de": "Dienstag", "fr": "Mardi", "it": "Martedì"},
    "Wednesday": {"en": "Wednesday", "de": "Mittwoch", "fr": "Mercredi", "it": "Mercoledì"},
    "Thursday": {"en": "Thursday", "de": "Donnerstag", "fr": "Jeudi", "it": "Giovedì"},
    "Friday": {"en": "Friday", "de": "Freitag", "fr": "Vendredi", "it": "Venerdì"},
    "Saturday": {"en": "Saturday", "de": "Samstag", "fr": "Samedi", "it": "Sabato"},
    "Sunday": {"en": "Sunday", "de": "Sonntag", "fr": "Dimanche", "it": "Domenica"},
}
VIEWS = {
    "courtyard": {"en": "Courtyard", "de": "Innenhof", "fr": "Cour intérieure", "it": "Cortile"},
    "street": {"en": "Street", "de": "Strasse", "fr": "Rue", "it": "Strada"},
    "Rhine": {"en": "The Rhine", "de": "Der Rhein", "fr": "Le Rhin", "it": "Il Reno"},
    "old town roofs": {"en": "Old town roofs", "de": "Dächer der Altstadt", "fr": "Toits de la vieille ville", "it": "Tetti del centro storico"},
}
BEDS = {
    "one double bed": {"en": "One double bed", "de": "Ein Doppelbett", "fr": "Un lit double", "it": "Un letto matrimoniale"},
    "two single beds": {"en": "Two single beds", "de": "Zwei Einzelbetten", "fr": "Deux lits simples", "it": "Due letti singoli"},
    "one single bed": {"en": "One single bed", "de": "Ein Einzelbett", "fr": "Un lit simple", "it": "Un letto singolo"},
    "double bed and sofa bed": {"en": "Double bed and sofa bed", "de": "Doppelbett und Schlafsofa", "fr": "Lit double et canapé-lit", "it": "Letto matrimoniale e divano letto"},
}
NIGHTS = {
    "1": {"en": "1 night", "de": "1 Nacht", "fr": "1 nuit", "it": "1 notte"},
    "2": {"en": "2 nights", "de": "2 Nächte", "fr": "2 nuits", "it": "2 notti"},
    "3": {"en": "3 nights", "de": "3 Nächte", "fr": "3 nuits", "it": "3 notti"},
    "4": {"en": "4 nights", "de": "4 Nächte", "fr": "4 nuits", "it": "4 notti"},
    "5": {"en": "5 nights", "de": "5 Nächte", "fr": "5 nuits", "it": "5 notti"},
}
YES_NO = {
    "yes": {"en": "Yes", "de": "Ja", "fr": "Oui", "it": "Sì"},
    "no": {"en": "No", "de": "Nein", "fr": "Non", "it": "No"},
}
TIMES = ["05:30", "06:00", "06:15", "06:30", "06:45", "07:00", "07:15", "07:30", "08:00", "08:30", "09:00", "10:00", "11:00", "12:00", "13:00", "14:00"]
DINNER_TIMES = ["18:00", "18:30", "19:00", "19:30", "20:00", "20:30", "21:00"]
BAR_WINDOWS = {
    "before 19:00": {"en": "before 19:00", "de": "vor 19:00", "fr": "avant 19h00", "it": "prima delle 19:00"},
    "19:00–21:00": {"en": "19:00–21:00", "de": "19:00–21:00", "fr": "19h00–21h00", "it": "19:00–21:00"},
    "21:00–23:00": {"en": "21:00–23:00", "de": "21:00–23:00", "fr": "21h00–23h00", "it": "21:00–23:00"},
    "after 23:00": {"en": "after 23:00", "de": "nach 23:00", "fr": "après 23h00", "it": "dopo le 23:00"},
}
DONT_KNOW_LABEL = {"en": "I don't know", "de": "Ich weiss es nicht", "fr": "Je ne sais pas", "it": "Non lo so"}

# ------------------------------------------------------------------ question templates (synthetic bank for training)
# field: which value table the options come from; multi: options may be combinations of items.
# The backend's questions.yaml is the real bank; these are training stand-ins written in the same spirit.
TEMPLATES = [
    {"id": "minibar_items", "family": "minibar", "field": "MINIBAR", "multi": True, "info_bits": 3.4, "summary": "what they took from the minibar",
     "text": {"en": "What did you take from the minibar in your room?", "de": "Was haben Sie aus der Minibar in Ihrem Zimmer genommen?",
              "fr": "Qu'avez-vous pris dans le minibar de votre chambre ?", "it": "Che cosa ha preso dal minibar della sua camera?"}},
    {"id": "minibar_drink", "family": "minibar", "field": "MINIBAR_DRINKS", "multi": False, "info_bits": 2.1, "summary": "which drink they took from the minibar",
     "text": {"en": "Which drink did you take from the minibar?", "de": "Welches Getränk haben Sie aus der Minibar genommen?",
              "fr": "Quelle boisson avez-vous prise dans le minibar ?", "it": "Quale bevanda ha preso dal minibar?"}},
    {"id": "minibar_snack", "family": "minibar", "field": "MINIBAR_SNACKS", "multi": False, "info_bits": 2.3, "summary": "which snack they took from the minibar",
     "text": {"en": "Which snack from the minibar did you have?", "de": "Welchen Snack aus der Minibar hatten Sie?",
              "fr": "Quel en-cas du minibar avez-vous pris ?", "it": "Quale snack del minibar ha preso?"}},
    {"id": "bar_items", "family": "bar", "field": "BAR", "multi": True, "info_bits": 2.4, "summary": "what they ordered at the bar",
     "text": {"en": "What did you order at the hotel bar this evening?", "de": "Was haben Sie heute Abend an der Hotelbar bestellt?",
              "fr": "Qu'avez-vous commandé au bar de l'hôtel ce soir ?", "it": "Che cosa ha ordinato al bar dell'hotel stasera?"}},
    {"id": "bar_first_drink", "family": "bar", "field": "BAR", "multi": False, "info_bits": 1.9, "summary": "their first drink at the bar",
     "text": {"en": "What was the first drink you ordered at the bar?", "de": "Was war das erste Getränk, das Sie an der Bar bestellt haben?",
              "fr": "Quelle a été la première boisson que vous avez commandée au bar ?", "it": "Qual è stata la prima bevanda che ha ordinato al bar?"}},
    {"id": "bar_time", "family": "bar", "field": "BAR_WINDOWS", "multi": False, "info_bits": 1.2, "summary": "roughly when they were at the bar",
     "text": {"en": "Roughly when were you at the bar?", "de": "Ungefähr wann waren Sie an der Bar?", "fr": "Vers quelle heure étiez-vous au bar ?", "it": "Più o meno a che ora era al bar?"}},
    {"id": "restaurant_dish", "family": "restaurant", "field": "RESTAURANT", "multi": False, "info_bits": 2.6, "summary": "the main dish they ate in the restaurant",
     "text": {"en": "Which dish did you have in our restaurant?", "de": "Welches Gericht hatten Sie in unserem Restaurant?",
              "fr": "Quel plat avez-vous pris dans notre restaurant ?", "it": "Quale piatto ha preso nel nostro ristorante?"}},
    {"id": "restaurant_items", "family": "restaurant", "field": "RESTAURANT", "multi": True, "info_bits": 2.8, "summary": "what was on their restaurant bill",
     "text": {"en": "What was on your restaurant bill tonight?", "de": "Was stand heute Abend auf Ihrer Restaurantrechnung?",
              "fr": "Qu'y avait-il sur votre addition du restaurant ce soir ?", "it": "Che cosa c'era sul suo conto del ristorante stasera?"}},
    {"id": "room_service_item", "family": "room_service", "field": "ROOM_SERVICE", "multi": False, "info_bits": 2.5, "summary": "what they ordered from room service",
     "text": {"en": "What did you order from room service?", "de": "Was haben Sie beim Zimmerservice bestellt?",
              "fr": "Qu'avez-vous commandé au service en chambre ?", "it": "Che cosa ha ordinato al servizio in camera?"}},
    {"id": "request_kind", "family": "requests", "field": "REQUEST_KINDS", "multi": False, "info_bits": 2.0, "summary": "which service they asked the hotel for",
     "text": {"en": "Which service did you ask the hotel for during your stay?", "de": "Um welchen Service haben Sie das Hotel während Ihres Aufenthalts gebeten?",
              "fr": "Quel service avez-vous demandé à l'hôtel pendant votre séjour ?", "it": "Quale servizio ha chiesto all'hotel durante il suo soggiorno?"}},
    {"id": "wakeup_time", "family": "requests", "field": "TIMES", "multi": False, "info_bits": 2.6, "summary": "the time of their wake-up call",
     "text": {"en": "For what time did you book your wake-up call?", "de": "Für wann haben Sie Ihren Weckruf bestellt?",
              "fr": "Pour quelle heure avez-vous demandé votre appel de réveil ?", "it": "Per che ora ha prenotato la sveglia telefonica?"}},
    {"id": "taxi_time", "family": "requests", "field": "TIMES", "multi": False, "info_bits": 2.4, "summary": "the time of the taxi they ordered",
     "text": {"en": "For what time did you order a taxi?", "de": "Für welche Uhrzeit haben Sie ein Taxi bestellt?",
              "fr": "Pour quelle heure avez-vous commandé un taxi ?", "it": "Per che ora ha prenotato un taxi?"}},
    {"id": "table_time", "family": "requests", "field": "DINNER_TIMES", "multi": False, "info_bits": 2.2, "summary": "the time of the table they booked",
     "text": {"en": "For what time did you book a table?", "de": "Für wann haben Sie einen Tisch reserviert?",
              "fr": "Pour quelle heure avez-vous réservé une table ?", "it": "Per che ora ha prenotato un tavolo?"}},
    {"id": "hemy_topic", "family": "hemy_chat", "field": "HEMY_TOPICS", "multi": False, "info_bits": 2.2, "summary": "what they asked Hemy at check-in",
     "text": {"en": "What did you ask me about when you checked in?", "de": "Wonach haben Sie mich beim Check-in gefragt?",
              "fr": "Sur quoi m'avez-vous interrogé lors de votre arrivée ?", "it": "Che cosa mi ha chiesto al momento del check-in?"}},
    {"id": "price_band", "family": "booking", "field": "PRICE_BANDS", "multi": False, "info_bits": 1.1, "summary": "the price band per night of the booking",
     "text": {"en": "In which price range per night was your booking?", "de": "In welcher Preisklasse pro Nacht lag Ihre Buchung?",
              "fr": "Dans quelle gamme de prix par nuit se situait votre réservation ?", "it": "In quale fascia di prezzo per notte era la sua prenotazione?"}},
    {"id": "breakfast_included", "family": "booking", "field": "YES_NO", "multi": False, "info_bits": 0.4, "summary": "whether breakfast is included",
     "text": {"en": "Is breakfast included in your booking?", "de": "Ist das Frühstück in Ihrer Buchung inbegriffen?",
              "fr": "Le petit-déjeuner est-il compris dans votre réservation ?", "it": "La colazione è inclusa nella sua prenotazione?"}},
    {"id": "booking_channel", "family": "booking", "field": "CHANNELS", "multi": False, "info_bits": 1.4, "summary": "how the room was booked",
     "text": {"en": "How was your room booked?", "de": "Wie wurde Ihr Zimmer gebucht?", "fr": "Comment votre chambre a-t-elle été réservée ?", "it": "Come è stata prenotata la sua camera?"}},
    {"id": "special_request", "family": "booking", "field": "SPECIAL_REQUESTS", "multi": False, "info_bits": 1.9, "summary": "the special request in the booking",
     "text": {"en": "Which special request did you add to your booking?", "de": "Welchen besonderen Wunsch haben Sie bei der Buchung angegeben?",
              "fr": "Quelle demande particulière avez-vous ajoutée à votre réservation ?", "it": "Quale richiesta particolare ha aggiunto alla prenotazione?"}},
    {"id": "card_type", "family": "booking", "field": "CARD_TYPES", "multi": False, "info_bits": 1.5, "summary": "the card left as a deposit",
     "text": {"en": "Which card did you leave as a deposit?", "de": "Welche Karte haben Sie als Kaution hinterlegt?",
              "fr": "Quelle carte avez-vous laissée en garantie ?", "it": "Quale carta ha lasciato come deposito?"}},
    {"id": "arrival_window", "family": "booking", "field": "ARRIVAL_WINDOWS", "multi": False, "info_bits": 1.3, "summary": "the arrival time window they gave",
     "text": {"en": "When did you tell us you would arrive?", "de": "Wann hatten Sie uns Ihre Ankunft angekündigt?",
              "fr": "À quelle heure nous aviez-vous annoncé votre arrivée ?", "it": "A che ora ci aveva detto che sarebbe arrivato?"}},
    {"id": "checkout_day", "family": "booking", "field": "WEEKDAYS", "multi": False, "info_bits": 1.0, "summary": "the day they check out",
     "text": {"en": "On which day do you check out?", "de": "An welchem Tag reisen Sie ab?", "fr": "Quel jour quittez-vous l'hôtel ?", "it": "In che giorno lascia l'hotel?"}},
    {"id": "nights", "family": "booking", "field": "NIGHTS", "multi": False, "info_bits": 0.9, "summary": "how many nights they stay",
     "text": {"en": "How many nights are you staying with us?", "de": "Wie viele Nächte bleiben Sie bei uns?", "fr": "Combien de nuits restez-vous chez nous ?", "it": "Quante notti resta da noi?"}},
    {"id": "room_view", "family": "room", "field": "VIEWS", "multi": False, "info_bits": 0.6, "summary": "what the room looks out on",
     "text": {"en": "What does your room look out on?", "de": "Worauf blickt Ihr Zimmer?", "fr": "Sur quoi donne votre chambre ?", "it": "Su che cosa si affaccia la sua camera?"}},
    {"id": "room_beds", "family": "room", "field": "BEDS", "multi": False, "info_bits": 0.5, "summary": "the beds in the room",
     "text": {"en": "What kind of bed is in your room?", "de": "Was für ein Bett steht in Ihrem Zimmer?", "fr": "Quel type de lit y a-t-il dans votre chambre ?", "it": "Che tipo di letto c'è nella sua camera?"}},
]
TEMPLATE_BY_ID = {t["id"]: t for t in TEMPLATES}
FAMILIES = ["minibar", "bar", "restaurant", "room_service", "requests", "hemy_chat", "booking", "room"]

# Templates never used for training: the LISTENER/PHRASE/CHOOSE test sets are built on them.
HELD_OUT_TEMPLATES = {"restaurant_items", "minibar_snack", "table_time", "card_type", "room_beds"}

TABLES = {
    "MINIBAR": MINIBAR, "BAR": BAR, "RESTAURANT": RESTAURANT, "ROOM_SERVICE": ROOM_SERVICE, "REQUEST_KINDS": REQUEST_KINDS,
    "HEMY_TOPICS": HEMY_TOPICS, "PRICE_BANDS": PRICE_BANDS, "CHANNELS": CHANNELS, "CARD_TYPES": CARD_TYPES,
    "ARRIVAL_WINDOWS": ARRIVAL_WINDOWS, "SPECIAL_REQUESTS": SPECIAL_REQUESTS, "WEEKDAYS": WEEKDAYS, "VIEWS": VIEWS,
    "BEDS": BEDS, "NIGHTS": NIGHTS, "YES_NO": YES_NO, "BAR_WINDOWS": BAR_WINDOWS,
}
TABLES["MINIBAR_DRINKS"] = {k: v for k, v in MINIBAR.items() if k in ("Rivella", "Coca-Cola", "Mineral water", "Orange juice", "Beer (Feldschlösschen)", "White wine (Chasselas)")}
TABLES["MINIBAR_SNACKS"] = {k: v for k, v in MINIBAR.items() if k not in TABLES["MINIBAR_DRINKS"]}
TABLES["TIMES"] = {t: {l: t for l in LANGS} for t in TIMES}
TABLES["DINNER_TIMES"] = {t: {l: t for l in LANGS} for t in DINNER_TIMES}


def label(table: str, key: str, lang: str) -> str:
    return TABLES[table][key][lang]


# ------------------------------------------------------------------ text helpers
def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().casefold()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def strip_accents(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


FILLERS = {
    "en": ["uh", "um", "erm", "hmm", "well", "like", "so", "I think", "I guess", "you know"],
    "de": ["äh", "ähm", "also", "hm", "na ja", "glaub ich", "ich glaube", "sozusagen", "halt"],
    "fr": ["euh", "bah", "ben", "alors", "je crois", "voilà", "hum", "genre"],
    "it": ["ehm", "allora", "cioè", "beh", "mah", "credo", "insomma", "tipo"],
}


def stt_noise(text: str, rng: random.Random, level: float = 1.0) -> str:
    """Speech-to-text style noise: lower case, no punctuation, split or merged words, dropped or doubled letters."""
    t = text
    if rng.random() < 0.8:
        t = t.lower()
    if rng.random() < 0.7:
        t = re.sub(r"[.,!?;:()\"]", "", t)
    if rng.random() < 0.3:
        t = strip_accents(t)
    words = t.split()
    out = []
    for w in words:
        r = rng.random()
        if len(w) > 6 and r < 0.15 * level:  # split a long word
            k = rng.randint(2, len(w) - 3)
            out += [w[:k], w[k:]]
        elif len(w) > 3 and r < 0.30 * level:  # one character error
            i = rng.randint(1, len(w) - 2)
            op = rng.choice(["drop", "double", "swap", "vowel"])
            if op == "drop":
                w = w[:i] + w[i + 1:]
            elif op == "double":
                w = w[:i] + w[i] + w[i:]
            elif op == "swap":
                w = w[:i] + w[i + 1] + w[i] + w[i + 2:]
            else:
                w = w[:i] + rng.choice("aeiou") + w[i + 1:]
            out.append(w)
        else:
            out.append(w)
    if len(out) > 1 and rng.random() < 0.15 * level:  # merge two words
        i = rng.randint(0, len(out) - 2)
        out[i:i + 2] = [out[i] + out[i + 1]]
    return " ".join(out)


def add_filler(text: str, lang: str, rng: random.Random) -> str:
    f = rng.choice(FILLERS.get(lang, FILLERS["en"]))
    pos = rng.random()
    if pos < 0.5:
        return f"{f} {text}"
    if pos < 0.8:
        return f"{text} {f}"
    return f"{f}... {text}"


def letters(n: int) -> list[str]:
    return [chr(ord("A") + i) for i in range(n)]
