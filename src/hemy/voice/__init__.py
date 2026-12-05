"""Hemy voice: hear which language a guest speaks, transcribe it, answer in it (docs/voice/VOICE.md).

Runs in its own process (`uvicorn hemy.voice_app:app`, 127.0.0.1:8010); the main server only forwards
/api/voice/* to it through `hemy.voice_api.router`. Modules:

- settings  environment (VOICE.md 5.8)
- strings   fixed lines, language names, the "I heard X" lines (6.4)
- audio     WAV parsing in memory; other containers through an ffmpeg pipe (G0 limits)
- vad       Silero VAD v6.3 with the bench settings: speech_s (stage 3, G1)
- asr       Whisper large-v3-turbo engines: one encoder pass gives the language and the transcript (stages 4, 6)
- engine    the name VOICE.md 10 uses for the engines (re-exports asr)
- decide    rule v1, text checks G2/G3, spoken requests, Swiss spelling (stages 5, 7, 9)
- lid       session states, the Apertus request judge, text language ID, and the turn that joins them all
- reply     the answer through the porter (Apertus, grounded), with fixed fallbacks
- tts       Piper voices over HTTP, with a small cache of fixed lines

Nothing here imports the booking modules (store, engine, checkin, questions, api) or reads the hotel data or state folders.
"""
import os as _os

# onnxruntime 1.32 (Silero VAD here; Piper too) carries Microsoft's 1DS telemetry client. Unless this is set before
# onnxruntime is imported, it writes a session file into TMPDIR and an event queue under
# ~/.cache/Microsoft/DeveloperTools/.onnxruntime/, and it can upload to mobile.events.data.microsoft.com. Hemy runs
# offline, so it is always off (onnxruntime.disable_telemetry_events() after the import is too late: measured).
_os.environ["ORT_DISABLE_TELEMETRY"] = "1"
