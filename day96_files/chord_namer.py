"""Give detected chords their full names (Cmaj7, Am7, Fsus2, C/E...) with musicpy.

analyzer.py finds the basic chord (major or minor) for each stretch of the song.
This file then checks whether ONE extra note is clearly ringing (a 7th, 9th, 6th,
or a sus note in place of the 3rd) and asks musicpy what that chord is called.
It also writes a slash chord (C/E) when the bass is clearly on another chord note.

Why not hand musicpy every note it hears? Real recordings are noisy (vocals,
reverb, drums), and musicpy then answers with things like "Abaug9 omit C, Gb".
So this only adds an extra note when it's strong, and anything musicpy can't
name cleanly falls back to the plain major/minor chord.
"""
import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")   # musicpy imports pygame; hide its banner
import musicpy as mp                                       # noqa: E402

from theory import SHARPS, note_name                       # noqa: E402

SUS_NOTE_MIN = 0.55       # a sus chord's 2nd/4th must be at least 55% as loud as the loudest note
SUS_THIRD_MAX = 0.45      # ...and its 3rd much quieter (overtones of the root keep it from being silent)
SLASH_BASS_RATIO = 1.5    # the bass note must be 1.5x louder than the root to call it a slash chord
MIN_BEATS = 2             # single-beat chords are too short to judge extra notes
CHUNK_BEATS = 2           # name long chords 2 beats at a time, so C -> Cmaj7 shows as two chords

# musicpy's chord types -> how producers write them
SUFFIXES = {
    "major": "", "minor": "m", "maj7": "maj7", "7": "7", "m7": "m7",
    "add9": "add9", "madd9": "madd9", "sus2": "sus2", "sus": "sus4",
    "add6": "6", "m6": "m6", "minormajor7": "m(maj7)", "7sus4": "7sus4",
}
# Extra notes worth checking (semitones above the root) and how loud each must be.
# The major 7th needs the most: the 3rd's overtones already ring on it
# (in my tests a plain C chord showed B at 0.59, a real Cmaj7 at 0.75).
EXTENSIONS = {9: 0.60, 10: 0.60, 11: 0.70, 2: 0.65}    # 6th, b7, maj7, 9th


def musicpy_name(pitches):
    """Ask musicpy to name a chord. pitches: semitones (0-11), root first.

    Returns musicpy's (root, chord type), or None if it isn't one clean chord.
    """
    root = pitches[0]
    notes = [SHARPS[root] + "3"]                    # root low, like a bass player would
    for pitch in pitches[1:]:
        above = (pitch - root) % 12
        octave = 5 if above == 2 else 4             # put a 9th above the rest, not a squashed 2nd
        notes.append(SHARPS[pitch] + str(octave))
    try:
        found = mp.alg.detect(mp.chord(notes), get_chord_type=True)
    except Exception:                               # musicpy can raise on odd input; just skip it
        return None
    if (found.type != "chord" or found.chord_type not in SUFFIXES
            or found.omit or found.altered or found.non_chord_bass_note):
        return None
    return found.root, found.chord_type


def full_name(root, quality, chroma, bass, beats, flats):
    """The best name for one stretch of the song.

    chroma / bass: the average 12-note loudness over that stretch (loudest = 1).
    Returns e.g. "Am7", "Fsus2", "C/E", or the plain chord ("Am") when unsure.
    """
    third = 4 if quality == "major" else 3
    plain = note_name(root, flats=flats) + ("" if quality == "major" else "m")
    if beats < MIN_BEATS or chroma.max() <= 0:
        return plain
    chroma = chroma / chroma.max()

    pitches = [root, (root + third) % 12, (root + 7) % 12]
    # A sus chord: the 3rd is missing and a 2nd or 4th is there instead.
    third_level = chroma[(root + third) % 12]
    sus = max((2, 5), key=lambda step: chroma[(root + step) % 12])
    sus_level = chroma[(root + sus) % 12]
    if third_level < SUS_THIRD_MAX and sus_level >= SUS_NOTE_MIN and sus_level > third_level + 0.2:
        pitches[1] = (root + sus) % 12
    else:
        # Otherwise, add the extra note that clears its bar by the most (if any does).
        margin, step = max((chroma[(root + s) % 12] - need, s) for s, need in EXTENSIONS.items())
        if margin >= 0:
            pitches.append((root + step) % 12)

    name = plain
    if len(set(pitches)) == len(pitches) and pitches != [root, (root + third) % 12, (root + 7) % 12]:
        named = musicpy_name(pitches)
        if named and SHARPS.index(named[0]) == root:
            name = note_name(root, flats=flats) + SUFFIXES[named[1]]

    # Slash chord: the bass sits on another note of the chord (like C/E).
    if bass.max() > 0:
        bass = bass / bass.max()
        low = int(bass.argmax())
        if low != root and low in pitches and bass[low] >= SLASH_BASS_RATIO * bass[root]:
            name += "/" + note_name(low, flats=flats)
    return name
