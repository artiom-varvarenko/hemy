"""Runtime configuration (environment only), the hotel clock and the fixed hotel facts.

Environment (contract section 3):
  LLM_BASE_URL, LLM_NAME, LLM_API_KEY   Apertus endpoint (used by the porter, reported by /api/health)
  HEMY_MODE                             "live" (call Apertus) or "replay" (no model at all)
  HEMY_DATA                             mock hotel data folder (default src/hotel)
  HEMY_STATE                            sqlite state folder (default <repo>/state)
  HEMY_CLOCK_OFFSET_MIN                 demo clock offset in minutes (night demos in daytime)
  HEMY_STAFF_TOKEN                      staff token for /desk, /staff, /audience and their API routes. Unset: a token
                                        is generated once into <HEMY_STATE>/staff.token (mode 0600). "off": no staff
                                        login at all (scratch test servers only; docs/HARDENING.md)

Settings of the night fix pass (Fri 4 Dec 2026, docs/night/): every change that alters what a guest gets has a
setting whose other value gives the behaviour of the evening before the pass. They are registered in PASS_SETTINGS
below (name, default, the value that gives the old behaviour, meaning); GET /api/staff/settings lists them.
"""
from __future__ import annotations

import logging
import math
import os
import secrets
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

log = logging.getLogger("hemy.config")

SRC_DIR = Path(__file__).resolve().parent.parent          # .../hemy/src
REPO_DIR = SRC_DIR.parent                                  # .../hemy
WEB_DIR = SRC_DIR / "web"
TZ = ZoneInfo("Europe/Zurich")

# ---------------------------------------------------------------- decision bars (bits)
# Wald sequential test in bits (log base 2). Contract section 7.
FULL_AT = math.log2(1000)        # 9.97: stop with a key until checkout
LIMITED_AT = math.log2(100)      # 6.64: after the last question, key until 07:00
HUMAN_AT = math.log2(1 / 20)     # -4.32: stop and hand over to the night manager
WEIGHT_CAP = math.log2(20)       # 4.32: no single answer may add more than this
MAX_QUESTIONS = 6
SESSIONS_PER_ROOM_NIGHT = 2      # the second session can reach LIMITED at most
GLOBAL_FAILED_LOCK = 3           # failed sessions per hotel night before self-service stops (or pauses)

# ---------------------------------------------------------------- fixed hotel facts
HOTEL_NAME = "Hotel Apertus Basel"
NIGHT_NUMBER = "+41 61 555 01 23"
CHECKOUT_TIME = "11:00"
LIMITED_UNTIL = "07:00"
# Keep in step with src/hotel/info.yaml (the porter's facts): guests must hear the same facts everywhere.
WIFI_NETWORK = "Apertus-Guest"
WIFI_PASSWORD = "Rhein2026"
BREAKFAST_HOURS = "06:30–10:00"
BREAKFAST_HOURS_WEEKEND = "07:00–11:00"
BREAKFAST_WHERE = {
    "en": "Rheinsaal, ground floor",
    "de": "Rheinsaal, Erdgeschoss",
    "fr": "Rheinsaal, rez-de-chaussée",
    "it": "Rheinsaal, piano terra",
}

# ---------------------------------------------------------------- rooms
# The building: 9 floors x 10 rooms (101..910). The synthetic generator fills floors 1-4 (40 rooms);
# floors 5-9 stay free for live desk and kiosk check-ins during the event (6 floors left only 25 free rooms).
FLOORS = 9
WALKINS_PER_NIGHT = 25           # kiosk walk-ins per hotel night; the other free rooms stay for the desk
ROOMS_PER_FLOOR = 10
# position on the floor -> (room type, view, beds)
_ROOM_LAYOUT = {
    1: ("Single, courtyard", "courtyard", "one_single"),
    2: ("Single, courtyard", "courtyard", "one_single"),
    3: ("Double, courtyard", "courtyard", "one_double"),
    4: ("Double, courtyard", "courtyard", "one_double"),
    5: ("Double, courtyard", "courtyard", "one_double"),
    6: ("Double, street", "street", "one_double"),
    7: ("Double, street", "street", "one_double"),
    8: ("Twin, street", "street", "two_single"),
    9: ("Superior double, Rhine view", "rhine", "one_double"),
    10: ("Family room, courtyard", "courtyard", "double_sofa"),
}


def all_rooms(floors: int = FLOORS) -> list[str]:
    return [f"{f}{p:02d}" for f in range(1, floors + 1) for p in range(1, ROOMS_PER_FLOOR + 1)]


def room_info(room: str) -> dict | None:
    """Static facts of a room from its number (None if the number is not a room of the building)."""
    if not room or not room.isdigit() or len(room) != 3:
        return None
    floor, pos = int(room[0]), int(room[1:])
    if not (1 <= floor <= 9 and 1 <= pos <= ROOMS_PER_FLOOR):
        return None
    rtype, view, beds = _ROOM_LAYOUT[pos]
    return {"room": room, "floor": floor, "room_type": rtype, "view": view, "beds": beds, "tv": True}


def room_fits(room_type: str, adults: int, children: int) -> bool:
    people = adults + children
    if room_type.startswith("Single"):
        return people == 1
    if room_type.startswith("Family"):
        return people <= 4
    return people <= 2


# ---------------------------------------------------------------- settings of the night pass
@dataclass(frozen=True)
class PassSetting:
    name: str
    default: str
    old: str        # the value that gives the behaviour of the evening before the pass ("-": see the meaning)
    meaning: str
    choices: tuple = ()   # allowed values in lower case; empty = free text, checked by its reader


PASS_SETTINGS: dict[str, PassSetting] = {}


def register_setting(name: str, default: Any, old: Any, meaning: str, choices: tuple = ()) -> PassSetting:
    """Other roles register their settings of the pass here too, so that /api/staff/settings lists them."""
    PASS_SETTINGS[name] = PassSetting(name, str(default), str(old), meaning, tuple(choices))
    return PASS_SETTINGS[name]


def setting(name: str, env: Mapping[str, str] | None = None) -> str:
    """A registered setting from the environment. Empty gives the default; a value outside the choices gives the
    default with a warning in the log (a typo in settings.env must not switch a guard off)."""
    spec = PASS_SETTINGS[name]
    raw = ((os.environ if env is None else env).get(name) or "").strip()
    if not raw:
        return spec.default
    if spec.choices:
        if raw.lower() not in spec.choices:
            log.warning("%s=%r is not one of %s: using %s", name, raw, "|".join(spec.choices), spec.default)
            return spec.default
        return raw.lower()
    return raw


register_setting("HEMY_SECOND_KEY", "human", "limited", choices=("human", "limited"), meaning=(
    "A lost-key session for a room that already got a key in this hotel night. human: it issues no key and ends "
    "with the night manager like any other session (staff see why). limited: as before the pass, the second "
    "session can still reach a key until 07:00."))
register_setting("HEMY_HOTEL_LOCK", "alert", "stop", choices=("alert", "stop", "off"), meaning=(
    "After 3 failed sessions in a hotel night (a session that ended with a score above zero does not count). "
    "alert: a staff alert and a pause of a few minutes (HEMY_PAUSE_STEPS_MIN) in which no key is issued; a start "
    "without any answer uses up no try of the room. stop: as before the pass (self-service stops for the night "
    "until a staff reset, every start uses a try). off: staff alerts only, never a pause."))
register_setting("HEMY_PAUSE_STEPS_MIN", "3,10,30", "-", meaning=(
    "Pause lengths in minutes with HEMY_HOTEL_LOCK=alert: the 3rd failed session starts the first, each further "
    "one the next (the last repeats). The staff reset ends a pause."))
register_setting("HEMY_EMPTY_STARTS", "6/10", "-", meaning=(
    "Starts cancelled or abandoned without any answer, for the whole kiosk: more than 6 in 10 minutes raise a "
    "staff alert and make every further start wait HEMY_EMPTY_WAIT_S (not with HEMY_HOTEL_LOCK=stop)."))
register_setting("HEMY_EMPTY_WAIT_S", "10", "0", meaning="See HEMY_EMPTY_STARTS: the wait in seconds.")
register_setting("HEMY_CHECKIN_PROOF_MIN", "5", "30", meaning=(
    "How long the id of a finished kiosk check-in proves its room to the assistant routes (minutes); 0 = a kiosk "
    "check-in proves nothing (every topic and request typed at the kiosk is stored unverified)."))
register_setting("HEMY_CHECKIN_PROOF_USES", "1", "0", meaning=(
    "How many topics and how many requests one check-in id can prove (each); 0 = no limit."))
register_setting("HEMY_FULL_KEY_NOTICE", "on", "off", choices=("on", "off"), meaning=(
    "A key until checkout also writes the 'Was this you?' notice, the staff event and the line in the morning "
    "report (a key until 07:00 always does)."))
register_setting("HEMY_FIND_EVERY_S", "2", "0", meaning=(
    "Booking search at the kiosk: at most one search per this many seconds for the whole hotel (a search waits "
    "for its turn; a long queue is refused). 0 = no limit."))
register_setting("HEMY_TEST_SWITCHES", "on", "on", choices=("on", "off"), meaning=(
    "Reported by /api/health as test_switches: whether the robot screen may honour its test switches. "
    "release.sh sets off for the real server (port 8000) unless state/settings.env says otherwise."))
register_setting("HEMY_ALLOWED_HOSTS", "", "*", meaning=(
    "Requests must name this server in their Host header: 127.0.0.1, localhost or [::1] with the server's port. "
    "Add more as host:port, separated by commas (a LAN address). * = any Host (before the pass)."))
register_setting("HEMY_NIGHT_CALL", "on", "off", choices=("on", "off"), meaning=(
    "The night call (docs/night/NIGHT-CALL.md). on: a session that ends with the night manager alerts the night "
    "manager on /staff and the guest waits at Hemy; the night manager releases a key until 07:00 there or comes in "
    "person. off: as before the pass (the guest is told to call the night number; the new routes answer 404)."))
register_setting("HEMY_NIGHT_CALL_WAIT_S", "60", "-", meaning=(
    "With HEMY_NIGHT_CALL=on: how many seconds the robot screen waits for the night manager before it shows the "
    "reception phone and the night number (10 to 600)."))
# The porter's settings of the night pass (docs/night/PORTER.md); porter.py reads them itself, with the same rule.
register_setting("HEMY_ANSWER_SCREEN", "sure", "any", choices=("sure", "any"), meaning=(
    "A typed answer that Apertus's screen flags (F16). sure: it goes to the night manager only if a second reading "
    "agrees. any: as before the pass, the first flag is enough."))
register_setting("HEMY_SAY", "night", "evening", choices=("night", "evening"), meaning=(
    "night: the greeting, the explanation and the hand-over are shown word for word, with the night pass's "
    "corrected wording (also the code's fixed texts). evening: as before the pass, Apertus may reword every text."))
register_setting("HEMY_PORTER_RULES", "night", "evening", choices=("night", "evening"), meaning=(
    "The keyword rules beside Apertus (look-alike letters, Swiss German negations, the fresh-family fallback). "
    "evening: the rules as before the pass."))
# The robot screen's own settings of the night pass (docs/night/KIOSK.md); /api/health hands them to the kiosk.
register_setting("HEMY_KIOSK_KEY_IDLE_S", "20", "60", meaning=(
    "Seconds without a touch before the check-in key screen (Wi-Fi, room, check-in id) goes back to the start; the "
    "Ask screen opened from it gets 30 s. 60 or more gives the evening's 60 s and 90 s (5 to 600)."))
register_setting("HEMY_KIOSK_DK_HINT", "on", "off", choices=("on", "off"), meaning=(
    "on: the question screen shows a line that 'I don't know' is a fine answer. off: as before the pass."))
register_setting("HEMY_KIOSK_CLOSE_CANCELS", "on", "off", choices=("on", "off"), meaning=(
    "on: a robot screen tab that is closed or reloaded by the browser's button cancels its open lost-key session "
    "(no try used if nothing was answered). off: as before the pass, the session is abandoned after 180 s."))

# The scoring and question settings of the night pass (docs/night/SCORING.md); engine.py and questions.py read them
# with questions.setting(), which has the same rule: empty or not one of the choices gives the default.
register_setting("HEMY_REMARKS", "answer", "filter", choices=("answer", "filter"), meaning=(
    "A typed 'I did not use the minibar' (F6). answer: the service is not asked about from then on; if the record "
    "shows use, the remark counts once as a wrong answer; at most two remarks act in a session. filter: as before "
    "the pass, the service is skipped unchecked and without limit."))
register_setting("HEMY_FULL_NEEDS_STAY_FACT", "on", "off", choices=("on", "off"), meaning=(
    "on: a key until check-out needs at least one right answer about something that happened in the hotel (bar, "
    "restaurant, room service, minibar, charges, requests, what the guest asked Hemy); with booking facts alone the "
    "session gets a key until 07:00 (staff see the cap no_stay_fact). off: as before the pass (F7)."))
register_setting("HEMY_SCHEDULE_AT_BITS", "6", "right", meaning=(
    "When the six schedule questions (wake-up, taxi time and destination, late check-out, table, spa) may be asked: "
    "a number = once the session's score has reached that many bits; never; right = after one right answer (before "
    "the pass); off = always (F5)."))
register_setting("HEMY_EXCLUDES", "stay", "session", choices=("stay", "session"), meaning=(
    "stay: related questions exclude each other both ways and over every session of the stay, parked questions "
    "included (F13). session: as before the pass, one way and within one session."))
register_setting("HEMY_LONG_STAY_CHECKOUT", "skip", "replace", choices=("skip", "replace"), meaning=(
    "skip: no check-out-day question when the departure is not among the four days shown (F12). replace: as before "
    "the pass, the departure replaces the last day shown."))
register_setting("HEMY_LISTENER_DK", "on", "off", choices=("on", "off"), meaning=(
    "on: Apertus's reading of a typed answer can also propose 'I don't know' (F18). off: as before the pass."))
register_setting("HEMY_RANK", "own", "own", choices=("own", "average"), meaning=(
    "How questions are ranked and filtered. own (before the pass, kept): by their information for this guest's true "
    "answer. average: by the question's average information over tonight's stays (F10; in simulation it costs "
    "genuine guests keys, docs/night/SCORING.md Q7)."))
register_setting("HEMY_BREAKFAST", "last", "normal", choices=("last", "normal"), meaning=(
    "last: the two-option breakfast question only when no other question is left (F9). normal: as before the pass."))
register_setting("HEMY_EXTRA_QUESTIONS", "2", "0", choices=("0", "1", "2"), meaning=(
    "Up to this many questions after the sixth while the score sits between the night-manager bar and the key bar "
    "(F9). 0: as before the pass, six at most."))
register_setting("HEMY_KEY_NEEDS_STAY_FACT", "off", "off", choices=("off", "on"), meaning=(
    "on: every key, the key until 07:00 too, needs a right answer about something that happened in the hotel; "
    "without one the session ends with the night manager (cap no_stay_fact). It takes every key until 07:00 from "
    "whoever holds the booking e-mail and taps 'I don't know' on the rest, and sends guests with nothing on record "
    "to the night manager. off: as before the pass."))
register_setting("HEMY_VOICE_ANSWERS", "on", "off", choices=("on", "off"), meaning=(
    "on: the guest may say a lost-key answer or the room number instead of tapping (docs/night/WAVE2.md A): "
    "/api/voice/* is mounted, /api/lostkey/{sid}/spoken and /api/lostkey/room-heard exist and the robot screen shows "
    "the microphone. A spoken answer is only read and shown for a Yes; it is scored by the tap that follows. off: "
    "none of these routes exist (404) and no microphone is shown, as before wave 2."))
register_setting("HEMY_LOSTKEY_INTENT", "on", "off", choices=("on", "off"), meaning=(
    "on: 'I lost my key' said or typed to Ask Hemy (en, de, fr, it, Swiss German) answers with start: lost_key and "
    "the robot screen starts the lost-key flow (docs/night/WAVE2.md B). off: /api/assistant/ask as before wave 2."))
register_setting("HEMY_OPEN_ANSWERS", "off", "off", choices=("off", "shadow"), meaning="shadow: one open question after the last scored answer; the reader's verdict is stored for staff and changes nothing (WAVE2.md C).")
# Saturday 5 Dec (lead's ruling R8): spoken lines through the local Piper voices
register_setting("HEMY_SPEAK", "off", "off", choices=("off", "on"), meaning=(
    "on: the robot screen may speak Hemy's own lines aloud through the local Piper voices (/api/voice/tts; needs "
    "HEMY_VOICE_ANSWERS=on and a voice service started with Piper); /api/health says speak: on. It never speaks an "
    "answer option, a room number or a name, and the guest can turn it off with the speaker button. off: no speech, "
    "as before."))
# Settings of the fixer (docs/night/FIX.md)
register_setting("HEMY_DECOY_DONOR", "floor", "any", choices=("floor", "any"), meaning=(
    "floor: an unknown room borrows its decoy questions from a stay on the same floor when there is one, so its "
    "number of questions looks like its neighbours' (thin desk check-in records gave 6, booked stays 8). any: a "
    "stay anywhere in the hotel, as before."))
register_setting("HEMY_ANSWER_EXACT", "on", "off", choices=("on", "off"), meaning=(
    "on: a typed or spoken lost-key answer that is exactly an option's name, 'I don't know' or a position word "
    "('the last one', 'il secondo') is that option without Apertus (no screening, no label call); it is still "
    "only shown for a Yes and scored by the tap. off: every typed or spoken answer is screened and labelled by "
    "Apertus, as before the fix."))
register_setting("HEMY_HANDOVER_KEY", "answered", "any", choices=("answered", "any"), meaning=(
    "answered: the night manager's 'Release key until 07:00' is shown only on calls whose session has at least one "
    "answered question; a hand-over before any answer shows no key button. any: as before the fix."))
# Two models (Sat 5 Dec 2026, read by hemy.llm.route_config): the event's API as primary, the laptop as fallback.
# The API's address and key are never settings: they come from KEERA_BASE_URL / KEERA_API_KEY, read from the file
# named by HEMY_LLM_API_ENV (by the server process only) or from the environment; neither is listed or logged.
register_setting("HEMY_LLM_PRIMARY", "local", "local", choices=("local", "api"), meaning=(
    "api: every Apertus call goes to the event's API first (model HEMY_LLM_API_MODEL) and to the laptop's model "
    "(LLM_BASE_URL) when the API does not answer usably in the job's time limit; GET /api/health shows llm_route. "
    "local: only the laptop's model, as before. api without KEERA_BASE_URL / KEERA_API_KEY means local."))
register_setting("HEMY_LLM_FALLBACK", "on", "on", choices=("on", "off"), meaning=(
    "With HEMY_LLM_PRIMARY=api: on = the laptop's model answers when the API does not; off = the API alone, then "
    "the code's fallbacks."))
register_setting("HEMY_LLM_API_MODEL", "apertus-v1-5-8b", "apertus-v1-5-8b", meaning=(
    "The API's model with HEMY_LLM_PRIMARY=api (no thinking variant: reasoning stays off)."))
register_setting("HEMY_LLM_API_ENV", "", "", meaning=(
    "Path of a KEY=VALUE file with KEERA_BASE_URL and KEERA_API_KEY (state/gateway.env), read by the server at "
    "start; empty = those two variables from the environment. The path is shown, never the file's content."))
register_setting("HEMY_LLM_FALLBACK_SHARE", "0.5", "0.5", meaning=(
    "The fallback model's time after the API timed out, as a share of the job's limit (0.1 to 0.9): a call ends "
    "within the limit x (1 + share)."))


def _int_setting(name: str, lo: int, hi: int, env: Mapping[str, str] | None = None) -> int:
    v = setting(name, env)
    try:
        x = int(float(v))
    except ValueError:
        log.warning("%s=%r is not a number: using %s", name, v, PASS_SETTINGS[name].default)
        x = int(PASS_SETTINGS[name].default)
    return max(lo, min(hi, x))


def parse_steps(v: str) -> tuple[int, ...]:
    """'3,10,30' -> (3, 10, 30); anything unreadable -> the default."""
    try:
        steps = tuple(int(x) for x in str(v).replace(" ", "").split(",") if x)
        if steps and all(0 < x <= 24 * 60 for x in steps):
            return steps
    except ValueError:
        pass
    log.warning("HEMY_PAUSE_STEPS_MIN=%r is not a list of minutes: using the default", v)
    return tuple(int(x) for x in PASS_SETTINGS["HEMY_PAUSE_STEPS_MIN"].default.split(","))


def parse_rate(v: str) -> tuple[int, int]:
    """'6/10' -> (6, 10): more than 6 in 10 minutes."""
    try:
        a, b = (int(x) for x in str(v).replace(" ", "").split("/"))
        if a >= 0 and b > 0:
            return a, b
    except ValueError:
        pass
    log.warning("HEMY_EMPTY_STARTS=%r is not of the form 6/10: using the default", v)
    return 6, 10


# ---------------------------------------------------------------- settings
def _env_path(name: str, default: Path) -> Path:
    v = os.environ.get(name, "").strip()
    if not v:
        return default
    p = Path(v).expanduser()
    return p if p.is_absolute() else (Path.cwd() / p).resolve()


@dataclass
class Settings:
    llm_base_url: str = "http://127.0.0.1:18080/v1"
    llm_name: str = "apertus"
    llm_api_key: str = "none"
    mode: str = "live"
    data_dir: Path = field(default_factory=lambda: SRC_DIR / "hotel")
    state_dir: Path = field(default_factory=lambda: REPO_DIR / "state")
    clock_offset_min: int | None = None   # None = not set in the environment (use the persisted value)
    # minimum duration of lost-key responses (ms), the same for every room, so an unknown room
    # cannot be told apart by timing. Tests set these to 0.
    pad_ms: dict = field(default_factory=lambda: {"start": 700, "question": 900, "answer": 900, "say": 900})
    # Staff token for the desk, staff and audience pages and their API routes (docs/HARDENING.md).
    # None = no staff login: only for apps built by hand in tests and tools. A server started from the
    # environment (from_env: run.sh, release.sh, plain uvicorn) always has a token unless HEMY_STAFF_TOKEN=off.
    staff_token: str | None = None
    # ---- the night pass (PASS_SETTINGS above). The defaults are the new behaviour, for servers and for apps
    # built in code alike; the waits (empty starts, booking search) only act when the response pads are on, so
    # tests and tools with pad_ms={} never wait.
    second_key: str = "human"                   # HEMY_SECOND_KEY
    hotel_lock: str = "alert"                   # HEMY_HOTEL_LOCK
    pause_steps_min: tuple = (3, 10, 30)        # HEMY_PAUSE_STEPS_MIN
    empty_starts_max: int = 6                   # HEMY_EMPTY_STARTS (6/10)
    empty_window_min: int = 10
    empty_wait_s: float = 10.0                  # HEMY_EMPTY_WAIT_S
    checkin_proof_min: int = 5                  # HEMY_CHECKIN_PROOF_MIN
    checkin_proof_uses: int = 1                 # HEMY_CHECKIN_PROOF_USES (0 = no limit)
    full_key_notice: bool = True                # HEMY_FULL_KEY_NOTICE
    find_every_s: float = 2.0                   # HEMY_FIND_EVERY_S
    test_switches: bool = True                  # HEMY_TEST_SWITCHES
    allowed_hosts: tuple = ()                   # HEMY_ALLOWED_HOSTS (extra host:port entries)
    night_call: bool = True                     # HEMY_NIGHT_CALL (docs/night/NIGHT-CALL.md)
    night_call_wait_s: int = 60                 # HEMY_NIGHT_CALL_WAIT_S
    # Host header check. Apps built in code (tests, tools: Host "testserver") accept any Host, like the missing
    # staff token; a server started from the environment checks it unless HEMY_ALLOWED_HOSTS=*.
    host_check: bool = False

    @classmethod
    def from_env(cls) -> "Settings":
        off = os.environ.get("HEMY_CLOCK_OFFSET_MIN", "").strip()
        mode = os.environ.get("HEMY_MODE", "live").strip().lower() or "live"
        state_dir = _env_path("HEMY_STATE", REPO_DIR / "state")
        hosts = [h.strip().lower() for h in setting("HEMY_ALLOWED_HOSTS").split(",") if h.strip()]
        empty_max, empty_win = parse_rate(setting("HEMY_EMPTY_STARTS"))
        return cls(
            llm_base_url=os.environ.get("LLM_BASE_URL", "http://127.0.0.1:18080/v1").strip(),
            llm_name=os.environ.get("LLM_NAME", "apertus").strip(),
            llm_api_key=os.environ.get("LLM_API_KEY", "none").strip(),
            mode="replay" if mode == "replay" else "live",
            data_dir=_env_path("HEMY_DATA", SRC_DIR / "hotel"),
            state_dir=state_dir,
            clock_offset_min=int(off) if off.lstrip("-").isdigit() else None,
            staff_token=resolve_staff_token(state_dir),
            second_key=setting("HEMY_SECOND_KEY"),
            hotel_lock=setting("HEMY_HOTEL_LOCK"),
            pause_steps_min=parse_steps(setting("HEMY_PAUSE_STEPS_MIN")),
            empty_starts_max=empty_max,
            empty_window_min=empty_win,
            empty_wait_s=float(_int_setting("HEMY_EMPTY_WAIT_S", 0, 12)),   # the kiosk gives up after 15 s
            checkin_proof_min=_int_setting("HEMY_CHECKIN_PROOF_MIN", 0, 24 * 60),
            checkin_proof_uses=_int_setting("HEMY_CHECKIN_PROOF_USES", 0, 1000),
            full_key_notice=setting("HEMY_FULL_KEY_NOTICE") == "on",
            find_every_s=float(_int_setting("HEMY_FIND_EVERY_S", 0, 30)),
            test_switches=setting("HEMY_TEST_SWITCHES") == "on",
            allowed_hosts=tuple(h for h in hosts if h != "*"),
            host_check="*" not in hosts,
            night_call=setting("HEMY_NIGHT_CALL") == "on",
            night_call_wait_s=_int_setting("HEMY_NIGHT_CALL_WAIT_S", 10, 600),   # the robot screen clamps the same
        )

    def pass_values(self) -> dict[str, str]:
        """The active value of each setting of the pass, as this server uses it."""
        mine = {
            "HEMY_SECOND_KEY": self.second_key, "HEMY_HOTEL_LOCK": self.hotel_lock,
            "HEMY_PAUSE_STEPS_MIN": ",".join(str(x) for x in self.pause_steps_min),
            "HEMY_EMPTY_STARTS": f"{self.empty_starts_max}/{self.empty_window_min}",
            "HEMY_EMPTY_WAIT_S": f"{self.empty_wait_s:g}", "HEMY_CHECKIN_PROOF_MIN": str(self.checkin_proof_min),
            "HEMY_CHECKIN_PROOF_USES": str(self.checkin_proof_uses),
            "HEMY_FULL_KEY_NOTICE": "on" if self.full_key_notice else "off",
            "HEMY_FIND_EVERY_S": f"{self.find_every_s:g}", "HEMY_TEST_SWITCHES": "on" if self.test_switches else "off",
            "HEMY_ALLOWED_HOSTS": ",".join(self.allowed_hosts) if self.host_check else "*",
            "HEMY_NIGHT_CALL": "on" if self.night_call else "off",
            "HEMY_NIGHT_CALL_WAIT_S": str(self.night_call_wait_s),
        }
        return {name: mine[name] if name in mine else setting(name) for name in PASS_SETTINGS}


STAFF_TOKEN_FILE = "staff.token"
STAFF_TOKEN_MIN = 8


def resolve_staff_token(state_dir: Path, env: str | None = None) -> str | None:
    """HEMY_STAFF_TOKEN, else the token in <state_dir>/staff.token (generated once, mode 0600).
    "off" turns the staff login off (None). A token shorter than 8 characters is refused."""
    v = (os.environ.get("HEMY_STAFF_TOKEN", "") if env is None else env).strip()
    if v.lower() == "off":
        return None
    if v:
        if len(v) < STAFF_TOKEN_MIN:
            raise ValueError(f"HEMY_STAFF_TOKEN must have at least {STAFF_TOKEN_MIN} characters (or be 'off').")
        return v
    state_dir = Path(state_dir)
    p = state_dir / STAFF_TOKEN_FILE
    try:
        tok = p.read_text(encoding="utf-8").strip()
    except OSError:
        tok = ""
    if len(tok) >= STAFF_TOKEN_MIN:
        return tok
    state_dir.mkdir(parents=True, exist_ok=True)
    tok = secrets.token_urlsafe(12)
    fd = os.open(str(p), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(tok + "\n")
    os.chmod(p, 0o600)
    return tok


# ---------------------------------------------------------------- hotel clock
class HotelClock:
    """Wall clock in Europe/Zurich plus a demo offset. `fixed` freezes it (tests)."""

    def __init__(self, offset_min: int = 0, fixed: datetime | None = None):
        self.offset_min = int(offset_min)
        self.fixed = fixed

    def now(self) -> datetime:
        base = self.fixed if self.fixed is not None else datetime.now(TZ)
        return (base + timedelta(minutes=self.offset_min)).replace(microsecond=0)

    def today(self) -> date:
        return self.now().date()

    def hotel_night(self, dt: datetime | None = None) -> date:
        return hotel_night(dt or self.now())

    def is_night(self, dt: datetime | None = None) -> bool:
        h = (dt or self.now()).hour
        return h >= 22 or h < 7

    def snapshot(self) -> dict:
        now = self.now()
        return {"now": now.isoformat(), "night": self.is_night(now), "hotel_night": hotel_night(now).isoformat(),
                "offset_minutes": self.offset_min}


def hotel_night(dt: datetime) -> date:
    """The 'night' of date D runs from D 12:00 to D+1 12:00 (hotel clock)."""
    return (dt - timedelta(hours=12)).date()


def at(d: date, hhmm: str) -> datetime:
    h, m = (int(x) for x in hhmm.split(":"))
    return datetime.combine(d, time(h, m), tzinfo=TZ)


def parse_ts(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s)
    except (ValueError, TypeError):   # a log line with a number as ts must not break every route
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ)
    return dt.astimezone(TZ)


def iso(dt: datetime) -> str:
    return dt.astimezone(TZ).replace(microsecond=0).isoformat()


def full_key_until(departure: date, now: datetime) -> datetime:
    """FULL: key until the departure day at 11:00 (if that is already past, until the next 07:00)."""
    until = at(departure, CHECKOUT_TIME)
    return until if until > now else limited_key_until(now, departure)


def limited_key_until(now: datetime, departure: date | None = None) -> datetime:
    """LIMITED: key until the next 07:00 (never past checkout)."""
    seven = at(now.date(), LIMITED_UNTIL)
    if seven <= now:
        seven = at(now.date() + timedelta(days=1), LIMITED_UNTIL)
    if departure is not None:
        co = at(departure, CHECKOUT_TIME)
        if now < co < seven:
            return co
    return seven
