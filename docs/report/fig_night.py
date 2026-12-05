#!/usr/bin/env python3
"""Write docs/report/fig-night.svg: one lost-key session, step by step, and who does each step.

    python3 docs/report/fig_night.py

Lanes (rows) are the actors, columns are the steps. The texts are the design as built (src/hemy/config.py,
engine.py, porter.py); the figure holds no measured number. Standard library only.
"""
from __future__ import annotations

from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parent / "fig-night.svg"

W = 1000
FONT = "Noto Sans, Liberation Sans, Arial, sans-serif"
FS = 14.5          # cell text (about 7.6 pt when the figure is printed 182 mm wide)
LH = 16.5          # line height
X0, LABEL_W = 14, 112
COL_X0, COL_W, GAP = 132, 168, 3
STEPS = ["1  “I lost my key”", "2  A question", "3  The answer", "4  The score", "5  A key or a person"]

# lane: (label lines, colour, light fill, height)
LANES = [
    (["Guest at", "the robot"], "#4b5563", "#f3f4f6", 64),
    (["Whisper +", "Silero (speech)"], "#6d28d9", "#f3effd", 46),
    (["Apertus 8B", "(words, reads)"], "#b45309", "#fdf3e7", 80),
    (["Night manager", "(a person)"], "#047857", "#e7f5ef", 64),
    (["Code", "(decides)"], "#1f3a5f", "#e8eef6", 96),
]

# CELLS[lane][step] = lines (empty list = nothing happens there)
CELLS = [
    [["says or taps", "“I lost my key”,", "then the room number"],
     ["sees the question,", "the options and", "“I don't know”"],
     ["taps, or says it", "and confirms", "with a tap"],
     [],
     ["key until check-out", "or until 07:00, or", "asked to wait"]],
    [["speech → text in", "the hotel, not kept"], [], ["speech → text in", "the hotel, not kept"], [], []],
    [["reads the request", "(a word list if", "Apertus is down)"],
     ["picks 1 of code's", "≤ 4 questions and", "words it in the", "guest's language"],
     ["screens for tricks", "and emergencies;", "proposes an option,", "never told the right one"],
     ["can only lower:", "“hand over”"],
     ["explains the result;", "in the morning", "writes the report"]],
    [[], [], [], [],
     ["alerted for every no:", "comes to the guest, or", "releases a key to 07:00"]],
    [["finds the stay;", "unknown room: decoy", "questions, then the", "night manager"],
     ["lists questions the", "stay's records can", "answer; options: true", "value, decoys"],
     ["exact option names", "first; only the", "confirming tap", "is scored"],
     ["adds log₂ likelihood", "ratios; FULL ≥ 9.97 bits,", "HUMAN ≤ −4.32; after", "6 (up to 8) questions", "LIMITED ≥ 6.64"],
     ["issues the key;", "“Was this you?” notice;", "ID check at breakfast", "after a 07:00 key"]]
]


def text(x: float, y: float, lines: list[str], size: float = FS, weight: int = 400, fill: str = "#111827",
         anchor: str = "start") -> str:
    out = [f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
           f'text-anchor="{anchor}">']
    for i, ln in enumerate(lines):
        out.append(f'<tspan x="{x}" dy="{0 if i == 0 else LH}">{escape(ln)}</tspan>')
    out.append("</text>")
    return "".join(out)


def main() -> None:
    parts: list[str] = []
    top_header = 44
    y = top_header + 38
    lane_y = []
    for _, _, _, h in LANES:
        lane_y.append(y)
        y += h + 4
    bottom = y + 2
    H = bottom + 56

    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
    parts.append('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                 'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#374151"/></marker></defs>')
    # the hotel boundary
    parts.append(f'<rect x="5" y="8" width="{W - 10}" height="{bottom - 8}" rx="10" fill="none" stroke="#6b7280" '
                 'stroke-width="1.6" stroke-dasharray="7 5"/>')
    parts.append(text(16, 27, ["IN THE HOTEL"], size=13, weight=700, fill="#6b7280"))
    # loop arrow: score -> next question
    cx = lambda i: COL_X0 + i * (COL_W + GAP) + COL_W / 2
    parts.append(f'<path d="M{cx(3)},{top_header} C{cx(3)},{14} {cx(1)},{14} {cx(1)},{top_header}" fill="none" '
                 'stroke="#374151" stroke-width="1.6" marker-end="url(#ah)"/>')
    parts.append(text((cx(1) + cx(3)) / 2, 22, ["between the bars: the next question (up to 6, then up to 2 more)"],
                      size=13, fill="#374151", anchor="middle"))
    # step headers with arrows between them
    for i, s in enumerate(STEPS):
        x = COL_X0 + i * (COL_W + GAP)
        parts.append(f'<rect x="{x}" y="{top_header}" width="{COL_W}" height="30" rx="4" fill="#111827"/>')
        parts.append(text(x + 8, top_header + 20, [s], size=14.5, weight=700, fill="#ffffff"))
    # lanes
    for li, (label, col, fill, h) in enumerate(LANES):
        ly = lane_y[li]
        parts.append(f'<rect x="{X0}" y="{ly}" width="{LABEL_W}" height="{h}" rx="4" fill="{col}"/>')
        parts.append(text(X0 + 8, ly + 20, label, size=13.5, weight=700, fill="#ffffff"))
        for si in range(len(STEPS)):
            x = COL_X0 + si * (COL_W + GAP)
            lines = CELLS[li][si]
            if not lines:
                parts.append(f'<rect x="{x}" y="{ly}" width="{COL_W}" height="{h}" rx="4" fill="#fafafa" '
                             'stroke="#e5e7eb" stroke-width="0.8"/>')
                continue
            parts.append(f'<rect x="{x}" y="{ly}" width="{COL_W}" height="{h}" rx="4" fill="{fill}" '
                         f'stroke="{col}" stroke-width="1.2"/>')
            parts.append(text(x + 7, ly + 18, lines))
    # what leaves the hotel
    code_y = lane_y[4] + LANES[4][3]
    x5 = cx(4)
    parts.append(f'<line x1="{x5 + 66}" y1="{code_y}" x2="{x5 + 66}" y2="{bottom + 30}" stroke="#374151" '
                 'stroke-width="1.6" marker-end="url(#ah)"/>')
    parts.append(text(W - 46, bottom + 24,
                      ["Leaves the hotel only in a real deployment: the notice (room, time) to the booking e-mail, "
                       "through the hotel's own mail server."], size=13, fill="#374151", anchor="end"))
    parts.append(text(W - 46, bottom + 24 + LH,
                      ["In the prototype it is written to an outbox table and nothing is sent. "
                       "All models run on the hotel box."], size=13, fill="#374151", anchor="end"))
    parts.append("</svg>")
    OUT.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
