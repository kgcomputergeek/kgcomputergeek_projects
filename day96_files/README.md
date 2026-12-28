# Day 96 — Producer's Toolkit 🎛️

A website and JSON API for music producers, built on Apple's free **iTunes Search API**.

Search any song, and the site **listens to its 30-second preview** and estimates its
**key, BPM and chords**, including 7ths, sus and slash chords (named with **musicpy**). It also has tools I'd actually use when making music:
scales, the chords in a key, delay times for any tempo, transposing, and chord progressions by mood.
There's a 💜 **K-pop corner** too.

## What it does

| Page | What you get |
|---|---|
| **Search** | Song results from iTunes with cover art and a preview player |
| **Find chords** | Key, BPM (plus half/double time), confidence, the main chords with Roman numerals, a beat-by-beat chord timeline, every chord in that key, and delay times at that BPM |
| **K-pop corner** | 20 groups, one click to see their songs |
| **Producer tools** | Scales · Chords in a key · Delay times · Transpose · Progression by mood |

### Screenshots

K-pop songs analyzed by the site (Dark Mode):

![ATEEZ - Drip: Bb minor, 79 BPM (or 158)](screenshots/ateez-drip.jpg)

![ITZY - TUNNEL VISION: C minor, 108 BPM](screenshots/itzy-tunnel-vision.jpg)

## The API

Every tool is also a JSON endpoint (all `GET`, no key needed):

| Endpoint | Returns |
|---|---|
| `/api/search?q=Dynamite BTS&limit=10` | Songs: title, artist, album, artwork, preview link |
| `/api/analyze?q=Let It Be Beatles` (or `?id=<iTunes track id>`) | BPM, key, main chords (full names + plain major/minor), timeline, chords in the key, delay times |
| `/api/scale/C/minor` | Notes of a scale: major, minor, harmonic minor, dorian, mixolydian, pentatonic, blues |
| `/api/key/A/minor` | The 7 chords in a key with Roman numerals and the relative key |
| `/api/chord/Am7` | Notes in a chord (major, minor, dim, maj7, m7, 7) |
| `/api/delay/120` | Straight, dotted and triplet delay times in ms for 1/1 to 1/32 notes |
| `/api/transpose?notes=Am,F,C,G&steps=3` | Notes or chords moved up/down |
| `/api/progression?key=G&mood=dreamy` | A progression for a mood (happy, sad, dreamy, epic... or random) |
| `/api/kpop` | The K-pop groups list |

Bad input gets a clear message with status `400`, for example `{"error": "'H' isn't a note. Use A-G, with # or b, like F# or Bb"}`.
If Apple's API is down, you get `502` instead of a crash.

Example `/api/analyze?q=Let It Be Beatles` (shortened):

```json
{
  "song": {"title": "Let It Be", "artist": "The Beatles", "released": "1970", "...": "..."},
  "analysis": {
    "bpm": 72,
    "bpm_could_also_be": [144],
    "key": "C major",
    "main_chords": ["C", "G", "F", "Em", "Dm7/F"],
    "main_chords_simple": ["C", "G", "F", "Em", "Dm"],
    "numerals": ["I", "V", "IV", "iii", "ii"],
    "confidence": "medium",
    "...": "timeline, chords_in_key, scale, delay"
  }
}
```

## How the "listening" works

No service gives out the chords of any song for free (Spotify closed its key/tempo
feature to new apps in 2024), so [`analyzer.py`](analyzer.py) works them out from the audio itself:

1. **Decode** the iTunes preview (`.m4a`) to plain audio numbers with `av`
2. **FFT**: chop the audio into short slices and measure which frequencies are loud in each
3. **Pitch salience**: turn frequencies into piano keys, and only trust a key if its
   **overtones** are there too (this was the big fix, see below)
4. **Chroma**: fold all the octaves onto the 12 note names (all Cs together, etc.)
5. **Key**: compare the song's note balance (and its bass line) to the shape of every major and minor key
6. **BPM**: find how regularly the loudness "jumps" repeat
7. **Chords**: for each beat, find the best-matching major or minor triad, then merge repeats
8. **Full chord names** ([`chord_namer.py`](chord_namer.py)): every 2 beats, check whether one extra note is
   clearly ringing (a 6th, 7th, 9th, or a sus note in place of the 3rd), and ask **musicpy** what that chord is called.
   If the bass is clearly on another chord note, it becomes a slash chord (C/E). Anything unclear stays plain major/minor

The listening is all **numpy**, no big audio libraries, so it stays light enough for Render's free plan
(about 160 MB of memory with musicpy; each new song takes under a second).

### Why musicpy only names the chord

Handing musicpy *every* note it hears doesn't work on real recordings: vocals, reverb and overtones add stray notes,
and it answers with names like `Abaug9 omit C, Gb`. So my code decides **which** notes are really in the chord
(the triad, plus at most one extra note that's loud enough), and musicpy turns those notes into a proper name.

Each kind of extra note needs a different loudness to count. The **major 7th** needs the most, because the 3rd's overtones
already ring on it: in my tests a plain C chord showed B at 0.59, while a real Cmaj7 showed 0.75.

**Synthetic test** (made-up piano chords where I know the exact answer):
`C → Cmaj7 → Am7 → G7 → Fsus2 → C/E → Dm → Gsus4 → C6 → Am`. **All 10 were named correctly** when each chord started.
As the notes faded, the second half sometimes changed name (Fsus2 → F, Dm → Dm7), so it's good, not perfect.
On the 12 real songs, about 1 in 4 beats got a richer name (Let It Be: **Dm7/F**, Viva La Vida: **Abadd9/Eb**), and the
plain chords underneath didn't change.

### How accurate is it?

I tested 12 songs with well-known keys and chords. It got **9 of 12 keys right**:

| Song | Real key | Found | Chords found |
|---|---|---|---|
| Let It Be | C major | ✅ C major, 72 BPM | C G F Em Dm |
| Someone Like You | A major | ✅ A major | E C#m F# F#m Bm |
| Stay With Me | C major | ✅ C major, 85 BPM | Am Em C |
| Stand By Me | A major | ✅ A major, 118 BPM | E A Am F# F#m |
| Three Little Birds | A major | ✅ A major | Am A E |
| All of Me | Ab major | ✅ Ab major | Bbm Eb Cm C Fm |
| Just the Way You Are | F major | ✅ F major, 109 BPM | F |
| Viva La Vida | Ab major | ✅ Ab major, 138 BPM | Bbm Eb Ab Fm Cm |
| Hallelujah | C major | ✅ C major | C G Am F |
| Shape of You | C# minor | ❌ B major | E B F# Am |
| Shake It Off | G major | ❌ C major (80 = half of 160 BPM) | G Am C |
| Happy | F (major/minor mix) | ❌ F major | F Ab C |

It's an **estimate**: it hears only 30 seconds, and it only names 7ths, sus and slash chords when the extra note is clear.
That's why every result shows a **confidence** and the **half/double-time** BPM.

## How it compares to other chord/key apps

It isn't the first of its kind. **Chordify**, **Tunebat**, **Moises** and **Chord ai** already detect chords, keys or BPM,
Spotify's API used to give key and tempo (closed to new apps in 2024), and researchers have held chord-detection contests since about 2008.
So here's an honest comparison:

**In one line:** *a free, open REST API that combines song search, from-scratch audio analysis and producer math, so a developer
can go from a song name to its key, BPM, chords and matching delay times in one request.*

### What mine does that they don't

| Mine | Chordify / Tunebat / Moises / Chord ai |
|---|---|
| **Open JSON API**: any app, script or Postman can use it | Websites/apps for people; no public API, or a paid one |
| **No account, no key, no paywall** | Sign-ups, limits, subscriptions |
| **Search, analysis and producer tools in one place**: song → key/BPM/chords → delay times at that BPM → chords in that key → transpose → new progression | Each does one part, so you jump between apps |
| **Roman numerals on the detected chords** (I–V–vi–IV), so you can reuse the song's pattern in any key | Chord names only (Hooktheory has numerals, but only for songs people entered by hand) |
| **Says how sure it is**: a confidence level plus the half/double-time BPM | Usually one answer, shown as if it's certain |
| **K-pop corner** and the K-pop "royal road" (4-5-3-6) progression | General-purpose |
| **Explains how it works**, and the code is open | Closed-source "black box" |
| **Shows both**: the full chord name (Dm7/F) *and* the plain chord underneath (Dm), so beginners and producers both get what they need | One name |
| **Lightweight**: about 160 MB, under a second per song, runs on a free server | Large machine-learning models on their own servers |

### Where they're better

- **Accuracy:** their machine-learning models learned from thousands of hand-labeled songs, while mine uses math rules.
  They're right more often, especially on R&B, jazz and songs that change key
- **Whole songs:** they analyze the full track or your own upload. Mine hears only the 30-second iTunes preview
- **Richer chords:** mine now names 7ths, 6ths, 9ths, sus and slash chords too, but only when they're clear;
  theirs catch more of them (and fancier ones like 11ths and 13ths)
- **Extras:** Moises splits songs into vocals, drums and bass; Chordify shows chords in time as the song plays

## Using it with Postman

There's a ready-made **Postman collection** with all 14 requests, an explanation for each one, and automatic tests:
[`static/producer_toolkit.postman_collection.json`](static/producer_toolkit.postman_collection.json)
(the site's API section has a download link too).

### Import it
1. Start the site (see **Run it locally** below)
2. Open Postman → **Import** (top left) → drag in `producer_toolkit.postman_collection.json`
3. The collection **Producer's Toolkit API (Day 96)** appears on the left with 3 folders:
   - **1. Songs**: search, analyze (by search or by id), K-pop groups
   - **2. Producer tools**: scale, chords in a key, chord notes, delay, transpose, progression
   - **3. Error examples**: what bad input looks like (these *expect* errors, so they pass)

### Use it
- Click a request → **Send**. Change what you're asking for in the **Params** tab (for example `q` = your song)
- The **Test Results** tab shows the automatic checks (for example "1/8 at 120 BPM is 250 ms")
- **Search songs** saves the first result's id, so **Analyze a song (by id)** uses it automatically
- Run everything at once: right-click the collection → **Run collection** (all 44 checks pass)
- Click the collection name to read the full how-to inside Postman

My own song, "Chill City Baby", found through my API in Postman:

![Postman: searching for my song Chill City Baby](screenshots/postman-my-song.jpg)

Searching ATEEZ "Crazy Form":

![Postman: searching for ATEEZ Crazy Form](screenshots/postman-crazy-form.jpg)

### Local vs live site
Every URL starts with `{{base}}` = `http://127.0.0.1:5096`. To test the live site, click the collection →
**Variables** → change `base` to `https://kgreen-producer-toolkit.onrender.com` → **Save**.
On Render's free plan, the first request after it's been idle takes 30–60 seconds to wake it up.

| Status | Means |
|---|---|
| 200 | Worked |
| 400 | Bad input: the `error` message says what to fix |
| 404 | Not found |
| 422 | The song's preview couldn't be analyzed |
| 502 | Apple's iTunes API didn't answer; try again in a minute |

### Without Postman
- **Browser**: add `&view=html` (or `?view=html`) to any API link to see the JSON as a readable page.
  The website's links already do this
- **Terminal**: `curl "http://127.0.0.1:5096/api/analyze?q=Let+It+Be+Beatles"`

## How do I know it's accurate?

- **The theory tools are exact**: scales, chords in a key, delay times, transposing and progressions are fixed math,
  checked against standard music theory (for example, at 120 BPM a 1/8 note is 500 ÷ 2 = **250 ms**)
- **The song analysis is an estimate**: tested on the 12 songs above against widely published keys and chords (9 of 12 keys right).
  That's a useful check, but a small one
- **The confidence label** (high / medium / low) is a rule of thumb from how well the notes matched, not a measured percentage
- **Check a song yourself**: play the preview along with a piano app, or compare with Tunebat/SongBPM (key and BPM)
  and Chordify/Hooktheory (chords)

## Run it locally

Use **its own virtual environment**. musicpy installs `pygame-ce`, which replaces regular `pygame`
(and would break my pygame games from Days 94–95 if they shared an environment):

```bash
python3 -m venv ~/.venvs/day96
~/.venvs/day96/bin/pip install -r day96_files/requirements.txt
cd day96_files
~/.venvs/day96/bin/python main.py        # then open http://127.0.0.1:5096
```

It's also set up on Render's free plan as `kgreen-producer-toolkit` (in the root `render.yaml`). No API keys needed.

## Issues I ran into (and how I fixed them)

| Issue | Cause | Fix |
|---|---|---|
| **No API gives chords for any song** | Spotify closed its key/tempo data to new apps in 2024; chord sites like Chordify have no public API | Analyze the 30-second iTunes preview myself |
| **ffmpeg isn't installed**, and Render would need Docker for it | Decoding `.m4a` audio normally needs ffmpeg | The `av` package comes with ffmpeg built in, so a plain `pip install` works on my Mac and on Render |
| **The first version got none of 6 test keys right**: it said G major for "Let It Be" (C) and E major for "Someone Like You" (A) | Every note also rings at 3× its frequency, which is the note a **fifth higher**, so the key "drifted" up a fifth | Only count a note if its overtones are there too, give the bass line a vote, use key profiles made for pop music, and use longer audio slices to tell low notes apart. **0/6 → 9/12** |
| **Slow ballads came out at double speed** ("Someone Like You": 136 instead of 67) | A drummer's 8th notes repeat as evenly as the beat itself | Show the half/double-time BPM next to every result |
| **Typing F# showed the scale in Gb** | The code picked sharps or flats from the key, not from what you typed | Use sharps if you typed `#`, flats if you typed `b` |
| **`RuntimeWarning: invalid value encountered in cos`** | The 0 Hz frequency slot is "minus infinity" on a piano-key scale | Clip the distance before using it |
| **gunicorn (the server Render uses) crashed on my Mac**: `Could not parse python long as longdouble` | The worker process crashed while loading numpy (a macOS quirk with forked processes) | `gunicorn --preload` loads the app once before starting the worker |
| **JSON was invisible in Chrome until I highlighted it** | The browser shows raw JSON with its own colors, which clashed with my Mac's Dark Mode | The site's JSON links add `view=html`, which shows the same JSON on a styled page. Apps like Postman still get plain JSON |
| **Render's free plan has only 512 MB of memory** | Big audio libraries (like librosa) load a lot | numpy for the listening, one analysis cached per song, max 2 at a time: about 160 MB |
| **Installing musicpy broke my pygame games' environment** | musicpy needs `pygame-ce`, which installs into the same `pygame` folder and replaced pygame 2.6.1 | Put pygame 2.6.1 back, and gave Day 96 its own virtual environment (Render already gives each site its own) |
| **musicpy gave messy names on real songs**, like `Abaug9 omit C, Gb` | Recordings have stray notes from vocals, reverb and overtones | My code picks the chord's notes (triad + at most one clear extra note); musicpy only names them, and anything it can't name cleanly stays plain |
| **Plain C chords were called Cmaj7** | The 3rd's overtones ring on the major 7th | A stricter loudness bar for the major 7th than for other extra notes |
| **A C that turned into Cmaj7 showed as one chord** | Chords were named a whole stretch at a time | Name every 2 beats, then merge neighbors with the same name |

## How I tested it

- **The Postman collection**, run with Newman (Postman's command-line runner): 14 requests, 43 checks, all passed
- **Every API endpoint**, including bad input: unknown notes (`H`), unknown scales and moods, a BPM of 5,
  letters where numbers go, missing search words, a song that doesn't exist. All give clear `400`/`404` messages
- **Every page and tool form**, and the 404 page
- **12 real songs** for accuracy (table above), plus BTS, NewJeans and Queen
- **Screenshots** of the pages in headless Chrome, and color contrast checked for WCAG AA in light and dark mode (lowest ratio 4.87:1)
- **Chord names**: a synthetic test with 10 known chords (all named correctly at each chord's start)
- **Memory**: 5 songs analyzed in 4 seconds, peak about 160 MB (with musicpy)
- **Render install**: checked that numpy, av and pygame-ce have ready-made Linux packages for Python 3.13
  (musicpy and mido-fix are pure Python)

## Resources I used

- Assignment PDF: *Custom API Based Website*
- [iTunes Search API](https://performance-partners.apple.com/search-api) (Apple)
- [musicpy documentation](https://musicpy.readthedocs.io/en/latest/): chord naming (`detect`)
- [PyTheory](https://pypi.org/project/pytheory/): compared with musicpy for music theory (musicpy's chord naming fit better)
- [Postman: exploring the collection format](https://blog.postman.com/postman-essentials-exploring-the-collection-format/): for the Postman collection
- [Chordify](https://chordify.net/): what a chord-detection app does, for comparison
- [PyAV](https://pyav.basswood-io.com/) for decoding audio
- [Key-finding algorithm (Krumhansl–Schmuckler)](https://rnhart.net/articles/key-finding/) and David Temperley's key profiles
- [Chroma features](https://en.wikipedia.org/wiki/Chroma_feature) (Wikipedia)
