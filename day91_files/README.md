# Day 91 — PDF to Audiobook 🎧

A Tkinter desktop app that turns a PDF into a free audiobook. Open a PDF, pick a voice and a speed,
and press Play. The sentence being read is highlighted as it goes. You can also save it as an audio file.

It uses **pyttsx3**, which talks to the voices your operating system already has, so there's no
internet connection, API key, or cost:

| OS | Voice engine pyttsx3 uses | Saves audio as |
|---|---|---|
| macOS | NSSpeechSynthesizer (Samantha, Daniel, Paulina, …) | `.aiff` |
| Windows | SAPI5 (David, Zira, …) | `.wav` |
| Linux | eSpeak | `.wav` |

*(I could only test it on macOS.)*

### 🤯 I had no idea my OS had so many voices!

When the app listed the voices, my Mac had **184 of them in 51 languages**: English (US, UK, India, …),
Spanish (Spain and Mexico), Japanese, Hindi, Hebrew, and more, plus some silly ones like *Bubbles*,
*Bad News*, and *Wobble*.

Turns out pyttsx3 doesn't come with any voices. It just **asks the operating system** for the ones it already has:

```python
voices = engine.getProperty("voices")   # every voice installed on this computer
for voice in voices:
    print(voice.name, voice.languages)    # e.g. "Paulina ['es_MX']"
```

- **macOS** already installs these voices for accessibility features like VoiceOver and Spoken Content.
  pyttsx3 reaches them through Apple's speech engine (using `pyobjc`).
- **Windows** works the same way, but usually only has 2–3 voices.
- The OS only gives language codes like `es_MX`, so I made a small `LANGUAGE_NAMES` dictionary
  to show them as "Spanish (MX)" in the dropdown.

**Want better voices?** On a Mac, go to **System Settings → Accessibility → Spoken Content → System Voice → Manage Voices…**
and download an "Enhanced" or "Premium" voice. It shows up in the app automatically, no code changes needed.

## How to use it

1. **Open PDF…**: choose a PDF under **50 MB**. Up to **200 pages** load at a time;
   for longer PDFs, change the page range and press **Load pages**
2. **Voice**: pick a language, then a voice. **Try voice** plays a short sample
3. **Speed**: 0.5×, 0.75×, 1×, 1.5×, or 2×. You can change it while it's reading
4. **▶ Play / ⏸ Pause**, **⏹ Stop** (back to the start), **⏮ Back / Next ⏭** (one sentence)
5. **Click any sentence** to start reading from there
6. **💾 Save as audio file** writes the loaded pages to an audio file
7. **Open another PDF…** to switch books, or **Quit**

Keyboard: **Space** = play/pause, **← →** = previous/next sentence, **⌘O / Ctrl+O** = open.

## How it works

| Step | What happens |
|---|---|
| 1. Check | File type, size (50 MB), password protection, and page range are checked first, with a friendly message if something's wrong |
| 2. Extract | `pypdf` pulls the text out of each page (in a background thread, so the window doesn't freeze) |
| 3. Clean up | Joins words split by hyphens at line ends (`audio-` / `book`), turns line breaks into spaces, and swaps "ﬁ"-style ligature characters for normal letters |
| 4. Split | Text is split into sentences (very long ones are split again at a comma) so Pause and Skip happen at a sentence |
| 5. Speak | A small helper process (`--worker`) runs pyttsx3 and reports each sentence number back, so the window can highlight it |

## Run it

```bash
cd day91_files
pip install -r requirements.txt
python3 pdf_to_audiobook.py
```

**macOS + Homebrew Python:** if you get `No module named '_tkinter'`, run
`brew install python-tk@3.12`.

## Settings

All at the top of `pdf_to_audiobook.py`:

| Setting | Default | Meaning |
|---|---|---|
| `MAX_FILE_MB` | 50 | Largest PDF you can open |
| `MAX_PAGES` | 200 | Most pages loaded at a time |
| `SPEEDS` | 0.5, 0.75, 1.0, 1.5, 2.0 | Speed buttons (1× = the voice's normal speed) |
| `MAX_CHUNK_CHARS` | 350 | Longest piece read in one go |

## Issues I ran into (and how I fixed them)

| Issue | Cause | Fix |
|---|---|---|
| **Pause/Stop couldn't work** with the W3Schools-style `engine.say()` → `runAndWait()` → `engine.stop()` | `runAndWait()` blocks until the speech is done, so the window freezes and `stop()` only runs after it's already finished | Speak in a separate helper process. Pause/Stop end that process right away, and Play starts a new one at the current sentence |
| **Knowing which sentence is being read** (to highlight it and resume from it) | pyttsx3 just talks; the window can't see where it is | The helper prints `S 12` before each sentence; a background thread passes those lines to the window through a queue |
| **The voice stumbled on words** like "ﬁle" | PDFs often store "fi" as one special ligature character | `unicodedata.normalize("NFKC", text)` turns it back into normal letters |
| **Words were split in two** ("audio- book") | PDFs keep the hyphens from line wrapping | A regex re-joins a word that ends in `-` at a line break |
| **Changing speed or voice didn't apply until the end** | The engine's rate is set once when it starts | A change while playing restarts the current sentence at the new speed/voice |
| **Scanned PDFs read nothing** | Scanned pages are pictures with no text inside | The app says so ("needs OCR") instead of silently doing nothing |
| **Mac ignores colors on buttons and dropdowns** (the Dark Mode problem from Days 85/86) | macOS draws `tk.Button` and the native `ttk` theme its own way | Buttons are styled `Label`s; dropdowns and page boxes use ttk's `clam` theme so every color can be set. All colors pass WCAG AA (6.9:1 to 17.5:1) |
| **macOS can't save `.wav` or `.mp3`** | Apple's speech engine only writes AIFF | Save as `.aiff` on Mac (`.wav` on Windows/Linux); the app sets the right extension automatically |

## Resources I used

- [TechVidvan — Convert PDF Text to Audio Speech using Python](https://techvidvan.com/tutorials/python-pdf-text-to-audio-speech/)
- [Stack Overflow — How to convert text to speech in Python](https://stackoverflow.com/questions/13759908/how-to-convert-text-to-speech-in-python)
- [W3Schools.in — Convert Text to Speech in Python with pyttsx3](https://www.w3schools.in/python/examples/convert-text-to-speech-in-python-with-pyttsx3) (`engine.say` / `runAndWait` / `stop` playback example)
- My Day 85 Image Watermarker (file size limits and upload checks)
