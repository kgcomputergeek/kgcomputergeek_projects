"""Listen to a song's 30-second preview and estimate its BPM, key and chords.

Uses numpy for the listening (plus `av` to decode the audio, and musicpy to name
the chords), so it stays light enough for Render's free plan.

How it works, in plain words:
1. Decode the preview to mono audio.
2. Chop it into short overlapping slices and take each slice's FFT
   (which frequencies are loud).
3. Fold every frequency onto the 12 notes C, C#, D ... B (the "chroma").
4. BPM: find how often the loudness jumps repeat (autocorrelation).
5. Key: compare the song's total chroma to the classic
   Krumhansl–Kessler major/minor key profiles.
6. Chords: for each beat, compare the chroma to the shapes of the
   24 major/minor triads and keep the best match.
7. Full names: chord_namer.py checks for a clear 7th/9th/6th/sus note or a
   different bass note, and musicpy names the chord (Cmaj7, Fsus2, C/E...).
"""
import io
from functools import cache

import av
import numpy as np

from chord_namer import CHUNK_BEATS, full_name
from theory import chord_symbol, note_name, uses_flats

RATE = 11025          # samples per second (plenty for chords; halves the work)
FRAME = 8192          # samples per FFT slice (~0.74 s): long slices tell close low notes apart
HOP = 1024            # step between slices (~0.09 s)
LOW_MIDI, HIGH_MIDI = 33, 96     # A1 (55 Hz) to C7: the range where chords live
BASS_TOP_MIDI = 55               # notes below G3 count as "bass"
MIN_BPM, MAX_BPM = 70, 180

# How "at home" each of the 12 notes feels in a major / minor key
# (Temperley's profiles, which judge pop songs better than the older ones).
MAJOR_PROFILE = np.array([5.0, 2.0, 3.5, 2.0, 4.5, 4.0, 2.0, 4.5, 2.0, 3.5, 1.5, 4.0])
MINOR_PROFILE = np.array([5.0, 2.0, 3.5, 4.5, 2.0, 4.0, 2.0, 4.5, 3.5, 2.0, 1.5, 4.0])


def decode(audio_bytes):
    """Turn an .m4a/.mp3 file (bytes) into a mono numpy array at RATE."""
    container = av.open(io.BytesIO(audio_bytes))
    stream = container.streams.audio[0]
    resampler = av.AudioResampler(format="fltp", layout="mono", rate=RATE)
    parts = []
    for packet_frame in container.decode(stream):
        for frame in resampler.resample(packet_frame):
            parts.append(frame.to_ndarray()[0])
    container.close()
    if not parts:
        raise ValueError("no audio found in the preview")
    return np.concatenate(parts).astype(np.float32)


def spectrogram(signal, frame=FRAME, hop=HOP):
    """Loudness of each frequency in each slice: shape (slices, frequencies)."""
    if len(signal) < frame:
        raise ValueError("the audio is too short to analyze")
    count = 1 + (len(signal) - frame) // hop
    window = np.hanning(frame).astype(np.float32)
    # Build every slice at once with stride tricks (no Python loop = fast).
    slices = np.lib.stride_tricks.as_strided(
        signal, shape=(count, frame), strides=(signal.strides[0] * hop, signal.strides[0]))
    return np.abs(np.fft.rfft(slices * window, axis=1)).astype(np.float32)


@cache
def semitone_matrix():
    """A (frequencies -> piano keys) map. Each FFT bin feeds its nearest key,
    fading out as it drifts toward the next key (so out-of-tune bins count less)."""
    freqs = np.fft.rfftfreq(FRAME, 1 / RATE)
    keys = np.arange(LOW_MIDI, HIGH_MIDI + 1)
    with np.errstate(divide="ignore"):
        bin_midi = 69 + 12 * np.log2(freqs / 440.0)          # 440 Hz = A4 = key 69
    distance = np.clip(np.abs(bin_midi[:, None] - keys[None, :]), 0, 1)   # clip: bin 0 Hz = -inf
    return np.where(distance < 0.5, np.cos(np.pi * distance) ** 2, 0).astype(np.float32)


def pitch_salience(spec):
    """How strongly each piano key is really *played* in each slice.

    Every real note also rings at 2x, 3x, 4x its frequency (overtones), and
    3x lands on the note a fifth higher - which fooled the first version into
    picking the wrong key. Here a key only scores high if its overtones are
    there too, and spectral "peaks" are compared to their surroundings.
    """
    keys = np.log1p(spec) @ semitone_matrix()                  # (slices, keys)
    # Whitening: subtract the local background level so only real peaks remain.
    kernel = np.ones(13) / 13
    background = np.apply_along_axis(lambda row: np.convolve(row, kernel, mode="same"), 1, keys)
    peaks = np.maximum(keys - background, 0)
    salience = peaks.copy()
    for semitones_up, weight in ((12, 0.6), (19, 0.4), (24, 0.3)):   # octave, octave+fifth, 2 octaves
        shifted = np.zeros_like(peaks)
        shifted[:, :-semitones_up] = peaks[:, semitones_up:]
        salience += weight * shifted
    return salience


def fold(salience, low=LOW_MIDI, high=HIGH_MIDI):
    """Fold piano keys onto the 12 note names (all Cs together, etc.)."""
    chroma = np.zeros((len(salience), 12), dtype=np.float32)
    for index, midi in enumerate(range(LOW_MIDI, HIGH_MIDI + 1)):
        if low <= midi <= high:
            chroma[:, midi % 12] += salience[:, index]
    return chroma


def normalize(rows):
    peak = rows.max(axis=1, keepdims=True)
    return np.divide(rows, peak, out=np.zeros_like(rows), where=peak > 0)


def estimate_bpm(signal):
    """Tempo from how regularly the loudness jumps up (drums, plucks, new chords)."""
    hop = 256
    spec = spectrogram(signal, frame=1024, hop=hop)
    flux = np.maximum(np.diff(np.log1p(spec), axis=0), 0).sum(axis=1)   # sudden increases
    flux = flux - np.convolve(flux, np.ones(16) / 16, mode="same")       # remove slow swells
    flux = np.maximum(flux, 0)
    corr = np.correlate(flux, flux, mode="full")[len(flux) - 1:]
    slices_per_sec = RATE / hop
    best_bpm, best_score = None, 0
    for bpm in np.arange(MIN_BPM, MAX_BPM + 0.5, 0.5):
        lag = 60 * slices_per_sec / bpm
        # A real beat repeats: reward tempos whose 1, 2 and 4 beat gaps all line up.
        score = sum(weight * np.interp(lag * mult, np.arange(len(corr)), corr)
                    for mult, weight in ((1, 1.0), (2, 0.5), (4, 0.25)))
        score *= np.exp(-0.5 * (np.log2(bpm / 110) / 1.2) ** 2)          # most pop songs are near 110
        if score > best_score:
            best_bpm, best_score = bpm, score
    return int(round(best_bpm)) if best_bpm else None


def estimate_key(notes, bass):
    """Best-matching major or minor key, judged by the notes AND the bass line."""
    total = normalize(notes).sum(axis=0) + 0.5 * normalize(bass).sum(axis=0)
    scores = []
    for root in range(12):
        for mode, profile in (("major", MAJOR_PROFILE), ("minor", MINOR_PROFILE)):
            scores.append((float(np.corrcoef(total, np.roll(profile, root))[0, 1]), root, mode))
    scores.sort(reverse=True)
    return scores


@cache
def chord_templates():
    """The 24 major and minor triads as 12-note patterns (root a bit louder)."""
    names, shapes = [], []
    for root in range(12):
        for quality, intervals in (("major", (0, 4, 7)), ("minor", (0, 3, 7))):
            shape = np.zeros(12)
            shape[[(root + i) % 12 for i in intervals]] = 1
            shape[root] = 1.2
            names.append((root, quality))
            shapes.append(shape / np.linalg.norm(shape))
    return names, np.array(shapes)


def in_key(root, quality, key_root, key_mode):
    """Is this chord one of the 7 that naturally belong to the key?"""
    major_root = key_root if key_mode == "major" else (key_root + 3) % 12
    step = (root - major_root) % 12
    return (step, quality) in {(0, "major"), (2, "minor"), (4, "minor"), (5, "major"),
                               (7, "major"), (9, "minor")}


def detect_chords(notes, bass, bpm, key_root, key_mode):
    """One chord per beat, then merge repeats into runs."""
    seconds_per_slice = HOP / RATE
    beat = 60 / (bpm or 100)
    slices_per_beat = max(1, int(round(beat / seconds_per_slice)))
    names, shapes = chord_templates()
    # Small nudges: chords from the song's key and chords whose root is in the bass win ties.
    key_bonus = np.array([0.06 if in_key(r, q, key_root, key_mode) else 0 for r, q in names])

    beats = []
    for start in range(0, len(notes) - slices_per_beat + 1, slices_per_beat):
        block = notes[start:start + slices_per_beat].mean(axis=0)
        low = bass[start:start + slices_per_beat].mean(axis=0)
        size = np.linalg.norm(block)
        if size < 1e-6:
            continue
        low = low / low.max() if low.max() > 0 else low
        scores = shapes @ (block / size) + key_bonus + 0.12 * np.array([low[r] for r, _ in names])
        best = int(np.argmax(scores))
        fit = float(shapes[best] @ (block / size))
        beats.append((names[best], fit, start * seconds_per_slice, start))

    # Smooth: a chord lasting one beat between two equal chords is usually a passing note.
    for i in range(1, len(beats) - 1):
        if beats[i - 1][0] == beats[i + 1][0] != beats[i][0]:
            beats[i] = (beats[i - 1][0],) + beats[i][1:]

    runs = []
    for chord, score, at, first in beats:
        if runs and runs[-1]["chord"] == chord:
            runs[-1]["beats"] += 1
        else:
            runs.append({"chord": chord, "start": at, "beats": 1, "first": first})
    for run in runs:
        run["last"] = run["first"] + run["beats"] * slices_per_beat
    return runs, beats


def name_runs(runs, notes, bass, flats, slices_per_beat):
    """Give the chords their full names (Am7, Fsus2, C/E...).

    Long chords are named 2 beats at a time, so a C that turns into Cmaj7
    shows up as two chords. Neighbors with the same full name are merged again.
    """
    named = []
    for run in runs:
        root, quality = run["chord"]
        simple = chord_symbol(root, quality, flats=flats)
        for offset in range(0, run["beats"], CHUNK_BEATS):
            beats = min(CHUNK_BEATS, run["beats"] - offset)
            if beats < CHUNK_BEATS and offset:          # a leftover beat joins the chunk before it
                named[-1]["beats"] += beats
                continue
            first = run["first"] + offset * slices_per_beat
            last = first + beats * slices_per_beat
            name = full_name(root, quality, notes[first:last].mean(axis=0),
                             bass[first:last].mean(axis=0), beats, flats)
            start = run["start"] + offset * slices_per_beat * HOP / RATE
            if named and named[-1]["name"] == name:
                named[-1]["beats"] += beats
            else:
                named.append({"chord": run["chord"], "simple": simple, "name": name,
                              "start": start, "beats": beats})
    return named


def main_progression(runs, flats, limit=5, min_share=0.06):
    """The chords that last longest (at least ~6% of the time), in order of first appearance.

    Each chord is shown by the full name it had for the most beats (e.g. "Am7" if the
    7th was clearly there most of the time, otherwise just "Am")."""
    total = {}
    for run in runs:
        total[run["chord"]] = total.get(run["chord"], 0) + run["beats"]
    beats_total = sum(total.values()) or 1
    top = [c for c in sorted(total, key=total.get, reverse=True)[:limit]
           if total[c] / beats_total >= min_share]
    order = []
    for run in runs:
        if run["chord"] in top and run["chord"] not in order:
            order.append(run["chord"])
    best_name = {}
    for chord in order:
        votes = {}
        for run in runs:
            if run["chord"] == chord:
                votes[run["name"]] = votes.get(run["name"], 0) + run["beats"]
        best_name[chord] = max(votes, key=votes.get)
    return ([best_name[c] for c in order],
            [chord_symbol(r, q, flats=flats) for r, q in order],
            {chord_symbol(r, q, flats=flats): n for (r, q), n in
             sorted(total.items(), key=lambda kv: -kv[1])})


def confidence_label(key_scores, beats):
    """Turn the match scores into a plain-language confidence."""
    chord_fit = np.mean([beat[1] for beat in beats]) if beats else 0
    margin = key_scores[0][0] - key_scores[1][0]
    if key_scores[0][0] > 0.8 and margin > 0.05 and chord_fit > 0.8:
        return "high"
    if key_scores[0][0] > 0.6 and chord_fit > 0.7:
        return "medium"
    return "low"


def analyze_audio(audio_bytes):
    """Everything the /api/analyze endpoint needs, from raw preview bytes."""
    return analyze_signal(decode(audio_bytes))


def analyze_signal(signal):
    """The analysis itself, on mono audio at RATE (split out so tests can use made-up audio)."""
    if np.abs(signal).max() < 1e-4:
        raise ValueError("the preview is silent")
    salience = pitch_salience(spectrogram(signal))
    notes = fold(salience)
    bass = fold(salience, high=BASS_TOP_MIDI)
    bpm = estimate_bpm(signal)
    key_scores = estimate_key(notes, bass)
    _, key_root, key_mode = key_scores[0]
    runs, beats = detect_chords(notes, bass, bpm, key_root, key_mode)
    flats = uses_flats(key_root, key_mode)
    slices_per_beat = max(1, int(round(60 / (bpm or 100) / (HOP / RATE))))
    runs = name_runs(runs, notes, bass, flats, slices_per_beat)
    progression, simple, beat_counts = main_progression(runs, flats)
    return {
        "bpm": bpm,
        "bpm_could_also_be": [n for n in (bpm // 2, bpm * 2) if 50 <= n <= 220] if bpm else [],
        "key": f"{note_name(key_root, flats=flats)} {key_mode}",
        "key_root": note_name(key_root, flats=flats),
        "key_mode": key_mode,
        "main_chords": progression,
        "main_chords_simple": simple,
        "chord_beats": beat_counts,
        "timeline": [{"chord": run["name"], "simple": run["simple"],
                      "start_sec": round(run["start"], 2), "beats": run["beats"]} for run in runs],
        "seconds_analyzed": round(len(signal) / RATE, 1),
        "confidence": confidence_label(key_scores, beats),
        "note": "Estimated by listening to the 30-second preview. 7ths, 9ths, 6ths, sus and "
                "slash chords are only named when the extra note is clearly there; "
                "main_chords_simple has the plain major/minor version.",
    }
