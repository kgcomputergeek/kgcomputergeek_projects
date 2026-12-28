"""Music theory helpers for the Producer's Toolkit (pure Python, no outside data).

Notes are numbered 0-11 starting at C:  C=0, C#/Db=1, D=2 ... B=11.
"""
import random

SHARPS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLATS = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
NOTES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]   # everyday pop spelling

# Major keys written with flats (F, Bb, Eb, Ab, Db, Gb); minor keys follow their relative major.
FLAT_MAJOR_ROOTS = {5, 10, 3, 8, 1, 6}

SCALES = {
    "major":            [0, 2, 4, 5, 7, 9, 11],
    "minor":            [0, 2, 3, 5, 7, 8, 10],
    "harmonic_minor":   [0, 2, 3, 5, 7, 8, 11],
    "dorian":           [0, 2, 3, 5, 7, 9, 10],
    "mixolydian":       [0, 2, 4, 5, 7, 9, 10],
    "pentatonic_major": [0, 2, 4, 7, 9],
    "pentatonic_minor": [0, 3, 5, 7, 10],
    "blues":            [0, 3, 5, 6, 7, 10],
}

CHORD_SHAPES = {
    "major": [0, 4, 7], "minor": [0, 3, 7], "diminished": [0, 3, 6],
    "maj7": [0, 4, 7, 11], "m7": [0, 3, 7, 10], "7": [0, 4, 7, 10],
}
CHORD_SUFFIX = {"major": "", "minor": "m", "diminished": "dim", "maj7": "maj7", "m7": "m7", "7": "7"}

ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII"]

# Note lengths as fractions of a whole note (4 beats).
NOTE_LENGTHS = {
    "1/1": 4, "1/2": 2, "1/4": 1, "1/8": 0.5, "1/16": 0.25, "1/32": 0.125,
}

# Well-known progressions, written as steps of the scale (1 = I/i).
PROGRESSIONS = {
    "happy":     {"mode": "major", "steps": [1, 5, 6, 4], "nickname": "the 'four chord' pop progression"},
    "uplifting": {"mode": "major", "steps": [1, 4, 6, 5], "nickname": "anthem lift"},
    "nostalgic": {"mode": "major", "steps": [6, 4, 1, 5], "nickname": "sensitive female chord progression"},
    "dreamy":    {"mode": "major", "steps": [4, 5, 3, 6], "nickname": "the K-pop/J-pop 'royal road' (4-5-3-6)"},
    "classic":   {"mode": "major", "steps": [2, 5, 1, 1], "nickname": "the jazz ii-V-I"},
    "sad":       {"mode": "minor", "steps": [1, 6, 3, 7], "nickname": "minor pop ballad"},
    "dark":      {"mode": "minor", "steps": [1, 4, 5, 1], "nickname": "minor i-iv-v"},
    "epic":      {"mode": "minor", "steps": [1, 7, 6, 7], "nickname": "Andalusian-style climb"},
}


class TheoryError(ValueError):
    """Bad user input (unknown note, scale, etc.). The website turns this into a 400 error."""


def parse_note(text):
    """'C', 'c#', 'Db', 'E♭', 'f sharp' -> 0-11."""
    if not text:
        raise TheoryError("a note is required, like C, F# or Bb")
    clean = (text.strip().replace("♯", "#").replace("♭", "b")
             .replace(" sharp", "#").replace(" flat", "b").replace("-sharp", "#").replace("-flat", "b"))
    letter = clean[0].upper()
    if letter not in "CDEFGAB":
        raise TheoryError(f"'{text}' isn't a note. Use A-G, with # or b, like F# or Bb")
    value = SHARPS.index(letter)
    for accidental in clean[1:]:
        if accidental == "#":
            value += 1
        elif accidental.lower() == "b":
            value -= 1
        else:
            raise TheoryError(f"'{text}' isn't a note. Use A-G, with # or b, like F# or Bb")
    return value % 12


def uses_flats(root, mode="major"):
    """Should this key be spelled with flats (Bb) instead of sharps (A#)?"""
    major_root = (root + 3) % 12 if mode in ("minor", "harmonic_minor") else root
    return major_root in FLAT_MAJOR_ROOTS


def spelling(text, root, mode="major"):
    """Respect how the user wrote the note: 'F#' -> sharps, 'Gb' -> flats, 'C' -> the key's usual spelling."""
    clean = text.strip().replace("♯", "#").replace("♭", "b")
    if "#" in clean or "sharp" in clean:
        return False
    if len(clean) > 1 and (clean[1] == "b" or "flat" in clean):
        return True
    return uses_flats(root, mode)


def note_name(value, mode="major", flats=None):
    """0-11 -> 'Eb' or 'D#', depending on the key's spelling."""
    if flats is None:
        flats = uses_flats(value, mode)
    return (FLATS if flats else SHARPS)[value % 12]


def chord_symbol(root, quality, flats=None):
    """(3, 'minor') -> 'Ebm' (or 'D#m' when flats=False)."""
    name = NOTES[root % 12] if flats is None else note_name(root, flats=flats)
    return name + CHORD_SUFFIX[quality]


def parse_chord(symbol):
    """'Ebm' -> (3, 'minor'); 'F#' -> (6, 'major'); 'Bdim' -> (11, 'diminished')."""
    symbol = symbol.strip()
    for quality, suffix in sorted(CHORD_SUFFIX.items(), key=lambda kv: -len(kv[1])):
        if suffix and symbol.endswith(suffix) and len(symbol) > len(suffix):
            return parse_note(symbol[:-len(suffix)]), quality
    return parse_note(symbol), "major"


def scale(root_text, scale_name="major"):
    """Notes of a scale, spelled for that key."""
    key = scale_name.lower().replace(" ", "_").replace("-", "_")
    if key not in SCALES:
        raise TheoryError(f"unknown scale '{scale_name}'. Try one of: {', '.join(SCALES)}")
    root = parse_note(root_text)
    flats = spelling(root_text, root, "minor" if "minor" in key else "major")
    notes = [note_name(root + step, flats=flats) for step in SCALES[key]]
    return {"root": note_name(root, flats=flats), "scale": key, "notes": notes,
            "steps_in_semitones": SCALES[key]}


def chord_quality_on(step_index, intervals):
    """Stack scale notes in thirds from one step and name the triad."""
    size = len(intervals)
    root = intervals[step_index]
    third = (intervals[(step_index + 2) % size] - root) % 12
    fifth = (intervals[(step_index + 4) % size] - root) % 12
    return {(4, 7): "major", (3, 7): "minor", (3, 6): "diminished"}.get((third, fifth), "major")


def roman(step_index, quality):
    numeral = ROMAN[step_index]
    if quality == "minor":
        return numeral.lower()
    if quality == "diminished":
        return numeral.lower() + "°"
    return numeral


def chords_in_key(root_text, mode="major"):
    """The 7 triads that belong to a major or minor key, with Roman numerals."""
    mode = mode.lower()
    if mode not in ("major", "minor"):
        raise TheoryError("mode must be 'major' or 'minor'")
    root = parse_note(root_text)
    flats = spelling(root_text, root, mode)
    intervals = SCALES[mode]
    chords = []
    for i, step in enumerate(intervals):
        quality = chord_quality_on(i, intervals)
        chord_root = root + step
        chords.append({
            "numeral": roman(i, quality),
            "chord": chord_symbol(chord_root, quality, flats=flats),
            "notes": [note_name(chord_root + n, flats=flats) for n in CHORD_SHAPES[quality]],
        })
    relative = (root + (-3 if mode == "major" else 3)) % 12
    other_mode = "minor" if mode == "major" else "major"
    return {"key": f"{note_name(root, flats=flats)} {mode}",
            "chords": chords,
            f"relative_{other_mode}": f"{note_name(relative, flats=flats)} {other_mode}"}


def chord_notes(symbol):
    """'Am7' -> the notes in it."""
    root, quality = parse_chord(symbol)
    flats = "b" in symbol[1:2] or uses_flats(root, "minor" if quality in ("minor", "m7") else "major")
    return {"chord": symbol.strip(), "quality": quality,
            "notes": [note_name(root + n, flats=flats) for n in CHORD_SHAPES[quality]]}


def transpose(notes_text, semitones):
    """Shift notes or chords up/down by some semitones: 'C,E,G' +3 -> 'Eb,G,Bb'."""
    items = [item.strip() for item in notes_text.split(",") if item.strip()]
    if not items:
        raise TheoryError("give notes or chords separated by commas, like C,E,G or Am,F,C,G")
    if len(items) > 64:
        raise TheoryError("that's a lot of notes. Send 64 or fewer")
    if not -24 <= semitones <= 24:
        raise TheoryError("semitones must be between -24 and 24")
    result = []
    for item in items:
        root, quality = parse_chord(item)
        result.append(chord_symbol(root + semitones, quality))
    return {"original": items, "semitones": semitones, "transposed": result}


def delay_times(bpm):
    """Delay/reverb times in milliseconds for each note length at a tempo."""
    if not 20 <= bpm <= 400:
        raise TheoryError("BPM must be between 20 and 400")
    beat_ms = 60000 / bpm
    rows = {}
    for label, beats in NOTE_LENGTHS.items():
        plain = beat_ms * beats
        rows[label] = {"straight_ms": round(plain, 2),
                       "dotted_ms": round(plain * 1.5, 2),
                       "triplet_ms": round(plain * 2 / 3, 2)}
    return {"bpm": bpm, "one_beat_ms": round(beat_ms, 2),
            "one_bar_4_4_seconds": round(beat_ms * 4 / 1000, 3),
            "note_lengths": rows,
            "tip": "Set a delay to the 1/8 dotted time for that classic bouncy echo."}


def progression(root_text="C", mood="happy"):
    """A ready-made chord progression for a mood, in any key."""
    mood = mood.lower()
    if mood == "random":
        mood = random.choice(list(PROGRESSIONS))
    if mood not in PROGRESSIONS:
        raise TheoryError(f"unknown mood '{mood}'. Try one of: {', '.join(PROGRESSIONS)}, random")
    recipe = PROGRESSIONS[mood]
    key = chords_in_key(root_text, recipe["mode"])
    picked = [key["chords"][step - 1] for step in recipe["steps"]]
    return {"mood": mood, "key": key["key"], "nickname": recipe["nickname"],
            "numerals": [c["numeral"] for c in picked],
            "chords": [c["chord"] for c in picked]}


def numeral_for(chord_text, key_root, key_mode):
    """Which Roman numeral a detected chord is in the song's key (or None if borrowed)."""
    try:
        key = chords_in_key(NOTES[key_root], key_mode)
        root, quality = parse_chord(chord_text)
    except TheoryError:
        return None
    for item in key["chords"]:
        r, q = parse_chord(item["chord"])
        if r == root and q == quality:
            return item["numeral"]
    return None
