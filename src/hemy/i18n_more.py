"""Russian (5th) and Dutch (6th) guest language: the fixed texts and option labels of hemy/i18n.py.

Saturday 5 Dec (captain: "add Russian as a 5th language and Dutch as 6th to the entire system"). i18n.py keeps its
four-column tables; this module holds the two extra languages and i18n.py asks it for anything in MORE_LANGS. A text
or label missing here falls back to English, never to an error.

Polite forms: Russian "вы", Dutch "u". Russian texts avoid first-person past-tense verbs, so nothing fixes Hemy's
gender. The texts are the night wording (the manager "is on call", no ID at breakfast), as in i18n.NIGHT_EDITS.
In live mode Apertus does not rephrase these two languages (engine._porter): what Hemy says and asks is this text;
Apertus still chooses the question and reads the answer.
"""
from __future__ import annotations

from datetime import date

MORE_LANGS = ("ru", "nl")

TEXT_MORE: dict[str, dict[str, str]] = {
    "ru": {
        "dont_know": "Не знаю",
        "confirm": "Вы имели в виду «{label}»?",
        "retry": "Извините, мне не удалось понять. Пожалуйста, нажмите на один из ответов.",
        "heard": "Я понимаю вас так: «{label}».",
        "heard_none": "Извините, не удалось расслышать. Пожалуйста, повторите или нажмите на свой ответ.",
        "heard_taps": "Извините, снова не удалось понять. Пожалуйста, нажмите на свой ответ.",
        "lostkey_tap": "Я могу помочь вам вернуться в номер: нажмите «Потерян ключ» на главном экране и ответьте на несколько вопросов о вашем проживании.",
        "greet": "Добрый вечер, я Hemy, ИИ-ассистент отеля. Сочувствую по поводу ключа. Я задам вам несколько коротких вопросов о вашем проживании, а затем смогу помочь.",
        "explain": "Я спрашиваю только о вашем собственном проживании у нас. Я не делаю ни фото, ни записи; сохраняется одна строка на каждую попытку, без ваших ответов. Если не уверены, нажмите «Не знаю».",
        "calm": "Ничего страшного, не торопитесь. Спешить некуда.",
        "granted_full": "Спасибо. Ваша новая ключ-карта от номера {room} готова. Она действует до {until}. Спокойной ночи!",
        "granted_limited": "Спасибо. Ваша ключ-карта от номера {room} готова и действует до {until}. Для вашей безопасности мы отправили короткое сообщение на адрес электронной почты из вашего бронирования, а за завтраком стойка регистрации коротко подтвердит с вами ваше проживание.",
        "handover": "Ради вашей безопасности в этот раз я не могу выдать ключ самостоятельно. Наш менеджер на связи и поможет вам: позвоните, пожалуйста, по номеру {night_number} или воспользуйтесь телефоном рядом со стойкой регистрации. Спасибо за терпение.",
        "handover_call": "Ради вашей безопасности в этот раз я не могу выдать ключ самостоятельно. Наш менеджер уже оповещён. Пожалуйста, оставайтесь здесь, рядом со мной.",
        "checkin_welcome": "Добро пожаловать в Hotel Apertus Basel! Я Hemy. Я зарегистрирую вас за несколько шагов.",
        "checkin_done": "Регистрация завершена. Ваш номер {room}, этаж {floor}. Завтрак подаётся {hours}. Приятного отдыха!",
        "title_full": "Ваш ключ готов",
        "title_limited": "Ваш ключ готов на эту ночь",
        "title_human": "Вам поможет наш менеджер",
        "was_this_you": "Это были вы? Сегодня ночью в {time} через Hemy была выдана ключ-карта от номера {room}. Если это были не вы, нажмите здесь, чтобы заблокировать её.",
        "was_this_you_released": "Наш менеджер разрешил выдать этот ключ после оповещения от Hemy.",
        "req_unverified": "Стойка регистрации ещё подтвердит это с вами.",
        "req_wake_up": "Звонок-будильник заказан на {detail}.",
        "req_taxi": "Такси заказано ({detail}).",
        "req_extra_towels": "Дополнительные полотенца уже несут в ваш номер.",
        "req_extra_pillow": "Дополнительную подушку уже несут в ваш номер.",
        "req_luggage_storage": "Мы с удовольствием сохраним ваш багаж на стойке регистрации.",
        "req_parking": "Парковочное место для вас забронировано.",
        "req_iron": "Утюг уже несут в ваш номер.",
        "req_late_checkout": "Поздний выезд отмечен до {detail}.",
        "req_table_booking": "Ваш столик забронирован на {detail}.",
        "req_spa_booking": "Ваше время в спа забронировано на {detail}.",
    },
    "nl": {
        "dont_know": "Ik weet het niet",
        "confirm": "Bedoelde u “{label}”?",
        "retry": "Sorry, dat heb ik niet goed begrepen. Tik alstublieft op een van de antwoorden.",
        "heard": "Ik heb begrepen: “{label}”.",
        "heard_none": "Sorry, dat heb ik niet verstaan. Zeg het alstublieft nog een keer of tik op uw antwoord.",
        "heard_taps": "Sorry, ik heb het weer niet verstaan. Tik alstublieft op uw antwoord.",
        "lostkey_tap": "Ik kan u weer in uw kamer laten: tik op het startscherm op “Sleutel kwijt” en beantwoord een paar vragen over uw verblijf.",
        "greet": "Goedenavond, ik ben Hemy, de AI-assistent van het hotel. Vervelend van uw sleutel. Ik stel u een paar korte vragen over uw verblijf, daarna kan ik u helpen.",
        "explain": "Ik vraag alleen naar uw eigen verblijf bij ons. Ik maak geen foto en geen opname; ik bewaar één regel per poging, zonder uw antwoorden. Twijfelt u, tik dan op “Ik weet het niet”.",
        "calm": "Geen probleem, neem rustig de tijd. Er is geen haast.",
        "granted_full": "Dank u wel. Uw nieuwe sleutelkaart voor kamer {room} ligt klaar. Hij is geldig tot {until}. Goedenacht!",
        "granted_limited": "Dank u wel. Uw sleutelkaart voor kamer {room} ligt klaar en is geldig tot {until}. Voor uw veiligheid hebben we een kort bericht gestuurd naar het e-mailadres van uw boeking, en de receptie bevestigt uw verblijf kort met u bij het ontbijt.",
        "handover": "Voor uw veiligheid kan ik deze keer niet zelf een sleutel uitgeven. Onze manager is bereikbaar en helpt u verder: bel alstublieft {night_number} of gebruik de telefoon naast de receptie. Dank u voor uw geduld.",
        "handover_call": "Voor uw veiligheid kan ik deze keer niet zelf een sleutel uitgeven. Ik heb onze manager gewaarschuwd. Blijf alstublieft hier bij mij.",
        "checkin_welcome": "Welkom in Hotel Apertus Basel! Ik ben Hemy. Ik check u in een paar stappen in.",
        "checkin_done": "U bent ingecheckt. Uw kamer is {room} op verdieping {floor}. Het ontbijt wordt geserveerd {hours}. Een prettig verblijf!",
        "title_full": "Uw sleutel ligt klaar",
        "title_limited": "Uw sleutel ligt klaar voor vannacht",
        "title_human": "Onze manager helpt u",
        "was_this_you": "Was u dit? Vannacht om {time} is bij Hemy een sleutelkaart voor kamer {room} uitgegeven. Was u dit niet, tik dan hier om hem te blokkeren.",
        "was_this_you_released": "Onze manager heeft deze sleutel vrijgegeven nadat Hemy een melding had gestuurd.",
        "req_unverified": "De receptie bevestigt het nog met u.",
        "req_wake_up": "Uw wekoproep is geboekt voor {detail}.",
        "req_taxi": "Uw taxi is besteld ({detail}).",
        "req_extra_towels": "Extra handdoeken zijn onderweg naar uw kamer.",
        "req_extra_pillow": "Een extra kussen is onderweg naar uw kamer.",
        "req_luggage_storage": "Wij bewaren uw bagage graag bij de receptie.",
        "req_parking": "Er is een parkeerplaats voor u gereserveerd.",
        "req_iron": "Een strijkijzer is onderweg naar uw kamer.",
        "req_late_checkout": "Late check-out is genoteerd tot {detail}.",
        "req_table_booking": "Uw tafel is gereserveerd voor {detail}.",
        "req_spa_booking": "Uw spa-tijd is geboekt voor {detail}.",
    },
}

# option value (catalog name or id) -> (ru, nl)
LABELS_MORE: dict[str, tuple[str, str]] = {
    # minibar
    "Mineral water": ("Минеральная вода", "Mineraalwater"),
    "Orange juice": ("Апельсиновый сок", "Sinaasappelsap"),
    "Beer (Feldschlösschen)": ("Пиво (Feldschlösschen)", "Bier (Feldschlösschen)"),
    "White wine (Chasselas)": ("Белое вино (Chasselas)", "Witte wijn (Chasselas)"),
    "Lindt chocolate": ("Шоколад Lindt", "Lindt-chocolade"),
    "Salted peanuts": ("Солёный арахис", "Gezouten pinda's"),
    "Paprika chips": ("Чипсы с паприкой", "Paprikachips"),
    "Gummy bears": ("Мармеладные мишки", "Gummibeertjes"),
    "Ricola drops": ("Леденцы Ricola", "Ricola-snoepjes"),
    "Basler Läckerli": ("Basler Läckerli (базельские пряники)", "Basler Läckerli"),
    # bar
    "Hot chocolate": ("Горячий шоколад", "Warme chocolademelk"),
    "Beer": ("Пиво", "Bier"),
    "Glass of red wine": ("Бокал красного вина", "Glas rode wijn"),
    "Glass of white wine": ("Бокал белого вина", "Glas witte wijn"),
    "Gin tonic": ("Джин-тоник", "Gin-tonic"),
    "Apple juice": ("Яблочный сок", "Appelsap"),
    "Ice tea": ("Холодный чай", "IJsthee"),
    # restaurant
    "Zürcher Geschnetzeltes": ("Телятина по-цюрихски (Zürcher Geschnetzeltes)", "Zürcher Geschnetzeltes"),
    "Cheese fondue": ("Сырное фондю", "Kaasfondue"),
    "Caesar salad": ("Салат «Цезарь»", "Caesarsalade"),
    "Fish of the day": ("Рыба дня", "Vis van de dag"),
    "Vegetable curry": ("Овощное карри", "Groentecurry"),
    # room service
    "Club sandwich": ("Клубный сэндвич", "Clubsandwich"),
    "Soup of the day": ("Суп дня", "Soep van de dag"),
    "Fruit plate": ("Фруктовая тарелка", "Fruitbord"),
    "Cheese plate": ("Сырная тарелка", "Kaasplank"),
    # price bands
    "under CHF 150": ("Меньше CHF 150", "Minder dan CHF 150"),
    "over CHF 260": ("Больше CHF 260", "Meer dan CHF 260"),
    # channels
    "direct (hotel website)": ("Напрямую (сайт отеля)", "Rechtstreeks (website van het hotel)"),
    "phone": ("По телефону", "Per telefoon"),
    "travel agent": ("Через турагентство", "Via een reisbureau"),
    "company booking": ("Через мою компанию", "Via mijn bedrijf"),
    # card types
    "Maestro/debit": ("Maestro/дебетовая карта", "Maestro/pinpas"),
    "cash deposit": ("Залог наличными", "Borg in contanten"),
    # special requests
    "quiet room": ("Тихий номер", "Rustige kamer"),
    "high floor": ("Высокий этаж", "Hoge verdieping"),
    "baby cot": ("Детская кроватка", "Babybedje"),
    "extra bed": ("Дополнительная кровать", "Extra bed"),
    "early check-in": ("Ранний заезд", "Vroege check-in"),
    "late arrival": ("Позднее прибытие", "Late aankomst"),
    "feather-free pillows": ("Подушки без пера", "Kussens zonder veren"),
    "parking space": ("Парковочное место", "Parkeerplaats"),
    # request kinds
    "wake_up": ("Звонок-будильник", "Wekoproep"),
    "taxi": ("Такси", "Taxi"),
    "extra_towels": ("Дополнительные полотенца", "Extra handdoeken"),
    "extra_pillow": ("Дополнительная подушка", "Extra kussen"),
    "luggage_storage": ("Хранение багажа", "Bagageopslag"),
    "parking": ("Парковка", "Parkeren"),
    "iron": ("Утюг", "Strijkijzer"),
    "late_checkout": ("Поздний выезд", "Late check-out"),
    "table_booking": ("Бронирование столика", "Tafelreservering"),
    "spa_booking": ("Бронирование спа", "Spa-reservering"),
    # hemy topics
    "breakfast": ("Завтрак", "Ontbijt"),
    "wifi": ("Wi-Fi", "Wifi"),
    "gym_spa": ("Тренажёрный зал и спа", "Fitness en spa"),
    "restaurant": ("Ресторан", "Restaurant"),
    "bar": ("Бар", "Bar"),
    "checkout": ("Выезд", "Check-out"),
    "taxi_transport": ("Такси и транспорт", "Taxi en vervoer"),
    "sightseeing": ("Достопримечательности", "Bezienswaardigheden"),
    "laundry": ("Прачечная", "Wasservice"),
    "luggage": ("Багаж", "Bagage"),
    "other": ("Что-то другое", "Iets anders"),
    # minibar categories
    "mb:nothing": ("Ничего", "Niets"),
    "mb:drinks": ("Только напитки", "Alleen drankjes"),
    "mb:snacks": ("Только закуски", "Alleen snacks"),
    "mb:both": ("Напитки и закуски", "Drankjes en snacks"),
    # outlets (charges)
    "ch:none": ("Ничего не записано на номер", "Niets op de kamer geboekt"),
    "ch:bar": ("Бар", "De bar"),
    "ch:restaurant": ("Ресторан", "Het restaurant"),
    "ch:room_service": ("Обслуживание в номере", "Roomservice"),
    # taxi destinations
    "dest:airport": ("В аэропорт (EuroAirport)", "Naar de luchthaven (EuroAirport)"),
    "dest:station": ("На вокзал Basel SBB", "Naar station Basel SBB"),
    "dest:badischer": ("На вокзал Basel Badischer Bahnhof", "Naar Basel Badischer Bahnhof"),
    "dest:city_centre": ("В центр города", "Naar het stadscentrum"),
    "dest:messe": ("В выставочный центр Messe Basel", "Naar Messe Basel (beurs)"),
    # views and beds
    "view:courtyard": ("Во двор", "Op de binnenplaats"),
    "view:street": ("На улицу", "Op de straat"),
    "view:rhine": ("На Рейн", "Op de Rijn"),
    "view:garden": ("В сад", "Op de tuin"),
    "beds:one_single": ("Одна односпальная кровать", "Eén eenpersoonsbed"),
    "beds:one_double": ("Одна двуспальная кровать", "Eén tweepersoonsbed"),
    "beds:two_single": ("Две односпальные кровати", "Twee eenpersoonsbedden"),
    "beds:double_sofa": ("Двуспальная кровать и диван-кровать", "Een tweepersoonsbed en een slaapbank"),
    # yes / no
    "yes": ("Да", "Ja"),
    "no": ("Нет", "Nee"),
    "bf:yes": ("Да, завтрак включён", "Ja, het ontbijt is inbegrepen"),
    "bf:no": ("Нет, завтрак не включён", "Nee, zonder ontbijt"),
    # counts
    "n:1": ("1", "1"), "n:2": ("2", "2"), "n:3": ("3", "3"),
    "n:4+": ("4 или больше", "4 of meer"),
}

_I = {"ru": 0, "nl": 1}
AND = {"ru": " и ", "nl": " en "}
WEEKDAYS = {   # Monday first, as date.weekday()
    "ru": ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"],
    "nl": ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"],
}
MONTHS = {     # Russian in the genitive, as a date needs it ("6 декабря")
    "ru": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября",
           "ноября", "декабря"],
    "nl": ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober",
           "november", "december"],
}
_MEAL = {"lunch": ("обед", "lunch"), "dinner": ("ужин", "diner")}
_DAYREL = {0: ("Сегодня", "Vandaag"), 1: ("Вчера", "Gisteren"), 2: ("Позавчера", "Eergisteren"),
           3: ("Три дня назад", "Drie dagen geleden")}
_OUTLET_LOWER = {"bar": ("бар", "de bar"), "restaurant": ("ресторан", "het restaurant"),
                 "room_service": ("обслуживание в номере", "roomservice")}


def date_label(d: date, lang: str) -> str:
    wd, mo = WEEKDAYS[lang][d.weekday()], MONTHS[lang][d.month - 1]
    s = f"{wd}, {d.day} {mo}" if lang == "ru" else f"{wd} {d.day} {mo}"
    return s[:1].upper() + s[1:]


def until_text(dt, lang: str, with_date: bool) -> str:
    hm = dt.strftime("%H:%M")
    if not with_date:
        return hm
    d = dt.date()
    wd, mo = WEEKDAYS[lang][d.weekday()], MONTHS[lang][d.month - 1]
    return f"{hm}, {wd}, {d.day} {mo}" if lang == "ru" else f"{wd} {d.day} {mo} om {hm}"


def window_label(value: str, lang: str) -> str:
    if value.startswith("before "):
        return ("До " if lang == "ru" else "Vóór ") + value[7:]
    if value.startswith("after "):
        return ("После " if lang == "ru" else "Na ") + value[6:]
    return value


def _ru_plural(n: int, one: str, few: str, many: str) -> str:
    n10, n100 = n % 10, n % 100
    if n10 == 1 and n100 != 11:
        return one
    if 2 <= n10 <= 4 and not 12 <= n100 <= 14:
        return few
    return many


def party_label(adults: int, children: int, lang: str) -> str:
    if lang == "ru":
        a = f"{adults} " + _ru_plural(adults, "взрослый", "взрослых", "взрослых")
        c = f"{children} " + _ru_plural(children, "ребёнок", "ребёнка", "детей")
    else:
        a = f"{adults} " + ("volwassene" if adults == 1 else "volwassenen")
        c = f"{children} " + ("kind" if children == 1 else "kinderen")
    return a if children == 0 else a + AND[lang] + c


def value_label(value: str, lang: str, english) -> str:
    """Label of one option value in Russian or Dutch; `english` is i18n.value_label(value, "en"), used for a value
    this module does not know."""
    i = _I[lang]
    if value.startswith("date:"):
        return date_label(date.fromisoformat(value[5:]), lang)
    if value.startswith("meal:"):
        meal, rel = value[5:].split("|")
        return f"{_DAYREL.get(int(rel), _DAYREL[3])[i]}, {_MEAL[meal][i]}"
    if value.startswith("party:"):
        a, c = value[6:].split("|")
        return party_label(int(a), int(c), lang)
    if value.startswith("ch:") and "+" in value:
        parts = [_OUTLET_LOWER[p][i] for p in value[3:].split("+")]
        s = ", ".join(parts[:-1]) + AND[lang] + parts[-1]
        return s[:1].upper() + s[1:]
    if value.startswith(("before ", "after ")):
        return window_label(value, lang)
    row = LABELS_MORE.get(value)
    return row[i] if row else english(value)
