"""Fixed lines and language names (docs/voice/VOICE.md 6.4). Starting strings: no native reader has reviewed
them yet, and the kiosk role owns the final versions. Swiss spelling (ss, never sharp s), polite forms."""
from __future__ import annotations

# Whisper's 100 language labels with their English names (the names of openai/whisper's tokenizer).
WHISPER_NAMES = {
    "en": "English", "zh": "Chinese", "de": "German", "es": "Spanish", "ru": "Russian", "ko": "Korean",
    "fr": "French", "ja": "Japanese", "pt": "Portuguese", "tr": "Turkish", "pl": "Polish", "ca": "Catalan",
    "nl": "Dutch", "ar": "Arabic", "sv": "Swedish", "it": "Italian", "id": "Indonesian", "hi": "Hindi",
    "fi": "Finnish", "vi": "Vietnamese", "he": "Hebrew", "uk": "Ukrainian", "el": "Greek", "ms": "Malay",
    "cs": "Czech", "ro": "Romanian", "da": "Danish", "hu": "Hungarian", "ta": "Tamil", "no": "Norwegian",
    "th": "Thai", "ur": "Urdu", "hr": "Croatian", "bg": "Bulgarian", "lt": "Lithuanian", "la": "Latin",
    "mi": "Maori", "ml": "Malayalam", "cy": "Welsh", "sk": "Slovak", "te": "Telugu", "fa": "Persian",
    "lv": "Latvian", "bn": "Bengali", "sr": "Serbian", "az": "Azerbaijani", "sl": "Slovenian", "kn": "Kannada",
    "et": "Estonian", "mk": "Macedonian", "br": "Breton", "eu": "Basque", "is": "Icelandic", "hy": "Armenian",
    "ne": "Nepali", "mn": "Mongolian", "bs": "Bosnian", "kk": "Kazakh", "sq": "Albanian", "sw": "Swahili",
    "gl": "Galician", "mr": "Marathi", "pa": "Punjabi", "si": "Sinhala", "km": "Khmer", "sn": "Shona",
    "yo": "Yoruba", "so": "Somali", "af": "Afrikaans", "oc": "Occitan", "ka": "Georgian", "be": "Belarusian",
    "tg": "Tajik", "sd": "Sindhi", "gu": "Gujarati", "am": "Amharic", "yi": "Yiddish", "lo": "Lao",
    "uz": "Uzbek", "fo": "Faroese", "ht": "Haitian Creole", "ps": "Pashto", "tk": "Turkmen", "nn": "Nynorsk",
    "mt": "Maltese", "sa": "Sanskrit", "lb": "Luxembourgish", "my": "Myanmar", "bo": "Tibetan", "tl": "Tagalog",
    "mg": "Malagasy", "as": "Assamese", "tt": "Tatar", "haw": "Hawaiian", "ln": "Lingala", "ha": "Hausa",
    "ba": "Bashkir", "jw": "Javanese", "su": "Sundanese", "yue": "Cantonese",
}

# Autonyms of 6.4 (the four reply languages and Basel's most frequent other guest languages).
AUTONYMS = {
    "de": "Deutsch", "en": "English", "fr": "Français", "it": "Italiano",
    "es": "Español", "nl": "Nederlands", "pt": "Português", "tr": "Türkçe", "pl": "Polski", "zh": "中文",
    "ru": "Русский", "uk": "Українська", "ar": "العربية", "ja": "日本語",
}

# "I heard X" lines, written in X (6.4). Spoken in English in v1: there is no voice outside the four.
HEARD_LINES = {
    "es": "Lo siento, hablo alemán, inglés, francés e italiano. ¿Cuál prefiere?",
    "nl": "Sorry, ik spreek Duits, Engels, Frans en Italiaans. Welke taal heeft uw voorkeur?",
    "pt": "Desculpe, falo alemão, inglês, francês e italiano. Qual prefere?",
    "tr": "Üzgünüm, Almanca, İngilizce, Fransızca ve İtalyanca konuşuyorum. Hangisini tercih edersiniz?",
    "pl": "Przepraszam, mówię po niemiecku, angielsku, francusku i włosku. Proszę wybrać język.",
    "zh": "抱歉，我会说德语、英语、法语和意大利语。请选择一种语言。",
    "ru": "Извините, я говорю по-немецки, по-английски, по-французски и по-итальянски. Пожалуйста, выберите язык.",
    "uk": "Вибачте, я розмовляю німецькою, англійською, французькою та італійською. Будь ласка, оберіть мову.",
    "ar": "عذرًا، أتحدث الألمانية والإنجليزية والفرنسية والإيطالية. يُرجى اختيار لغة.",
    "ja": "申し訳ありません。ドイツ語、英語、フランス語、イタリア語で対応しております。言語をお選びください。",
}

LINES = {
    "listening": {"en": "I'm listening …", "de": "Ich höre zu …", "fr": "Je vous écoute …", "it": "La ascolto …"},
    "no_speech": {
        "en": "I didn't hear anything. Tap the microphone and speak.",
        "de": "Ich habe nichts gehört. Tippen Sie auf das Mikrofon und sprechen Sie.",
        "fr": "Je n'ai rien entendu. Touchez le micro et parlez.",
        "it": "Non ho sentito nulla. Tocchi il microfono e parli."},
    "not_understood": {
        "en": "Sorry, I didn't catch that. Please say it again.",
        "de": "Entschuldigung, das habe ich nicht verstanden. Bitte noch einmal.",
        "fr": "Pardon, je n'ai pas compris. Pouvez-vous répéter ?",
        "it": "Mi scusi, non ho capito. Può ripetere?"},
    "ask_lang": {"en": "Which language would you like?", "de": "Welche Sprache möchten Sie?",
                 "fr": "Quelle langue souhaitez-vous ?", "it": "Quale lingua preferisce?"},
    "offer": {"en": "Continue in English?", "de": "Auf Deutsch weiter?", "fr": "Continuer en français ?",
              "it": "Continuare in italiano?"},
    "confirm": {"en": "Of course, I'll speak English.", "de": "Grüezi! Gerne spreche ich Deutsch mit Ihnen.",
                "fr": "Volontiers, je parle français.", "it": "Volentieri, parlo italiano.",
                # 5 Dec: the warm-up line of the Russian and Ukrainian voices (tts.WARM_KEY)
                "ru": "Конечно, я говорю по-русски.", "uk": "Звісно, я розмовляю українською."},
    "heard": {
        "en": "I heard {name}. I speak English, German, French and Italian.",
        "de": "Ich habe {name} gehört. Ich spreche Deutsch, Englisch, Französisch und Italienisch.",
        "fr": "J'ai entendu {name}. Je parle français, allemand, anglais et italien.",
        "it": "Ho sentito {name}. Parlo italiano, tedesco, francese e inglese."},
    "four_languages": {"en": "I speak English, German, French and Italian."},
    "swiss": {"de": "Schweizerdeutsch erkannt – Antwort auf Hochdeutsch"},
    "one_at_a_time": {"en": "One person at a time, please.", "de": "Bitte eine Person nach der anderen.",
                      "fr": "Une personne à la fois, s'il vous plaît.", "it": "Una persona alla volta, per favore."},
    "privacy": {
        "en": "I only listen while the ring is lit. Your voice is not stored.",
        "de": "Ich höre nur zu, solange der Ring leuchtet. Ihre Stimme wird nicht gespeichert.",
        "fr": "J'écoute seulement quand l'anneau est allumé. Votre voix n'est pas enregistrée.",
        "it": "Ascolto solo quando l'anello è acceso. La Sua voce non viene registrata."},
    "fallback": {"en": "Please ask at the reception.", "de": "Bitte fragen Sie an der Rezeption.",
                 "fr": "Veuillez vous adresser à la réception.", "it": "Si rivolga alla reception, per favore."},
}


def lang_name(code: str | None) -> str | None:
    """Autonym from 6.4, else Whisper's English name, else the code."""
    if not code:
        return None
    return AUTONYMS.get(code) or WHISPER_NAMES.get(code) or code


def line(key: str, lang: str) -> str:
    table = LINES[key]
    return table.get(lang) or table.get("en") or next(iter(table.values()))


def heard(code: str) -> dict:
    """The `heard` object of /listen: {"lang", "lang_name", "line"}; line is None when 6.4 has none."""
    return {"lang": code, "lang_name": lang_name(code), "line": HEARD_LINES.get(code)}


def fixed_texts() -> set[str]:
    """Every fixed line Hemy may speak: the TTS cache keeps only these (never a guest-specific reply)."""
    out = {t for table in LINES.values() for t in table.values() if "{" not in t}
    out |= set(HEARD_LINES.values())
    return out
