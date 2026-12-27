"""
Day 91: PDF to Audiobook
------------------------
A Tkinter desktop app: open a PDF, pick a voice and a speed, and listen to it
read aloud. You can also save it as an audio file.

How to run:
    pip install pyttsx3 pypdf
    python3 pdf_to_audiobook.py

Speech uses pyttsx3, which talks to whatever voices your operating system
already has (macOS: NSSpeechSynthesizer, Windows: SAPI5, Linux: eSpeak).
No internet or API key needed.

Sources I used:
https://techvidvan.com/tutorials/python-pdf-text-to-audio-speech/
https://stackoverflow.com/questions/13759908/how-to-convert-text-to-speech-in-python
https://www.w3schools.in/python/examples/convert-text-to-speech-in-python-with-pyttsx3
"""

import bisect
import json
import logging
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
import unicodedata
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

# pypdf prints warnings about slightly broken PDFs to the terminal; the app
# shows its own friendly messages instead.
logging.getLogger("pypdf").setLevel(logging.ERROR)

# ---------------------------------------------------------------- settings --

# Upload rules - change these lines to change the limits everywhere.
MAX_FILE_MB = 50
MAX_PAGES = 200            # most pages read in one go (pick a page range for longer PDFs)

SPEEDS = [0.5, 0.75, 1.0, 1.5, 2.0]
DEFAULT_SPEED = 1.0
MAX_CHUNK_CHARS = 350      # long sentences get split so Pause/Skip stay responsive
POLL_MS = 100              # how often the window checks on the speech helper

# Colors - every widget sets these explicitly, so the app looks the same in
# macOS Light AND Dark Mode. Each text/background pair passes WCAG AA (4.5:1+).
BG = "#f7f3ec"             # window background (warm paper)
SURFACE = "#ffffff"        # text box + input fields
TEXT = "#1c1917"           # main text
MUTED = "#57534e"          # secondary text
BORDER = "#a8a29e"
BUTTON_BG = "#e7e0d4"
BUTTON_HOVER = "#d6cbb8"
ACCENT = "#5b21b6"         # violet: Play button, selected speed, page headings
ACCENT_HOVER = "#4c1d95"
ACCENT_TEXT = "#ffffff"
HIGHLIGHT = "#fde68a"      # the sentence being read right now

# Audio file type for "Save as audio file". macOS can only write AIFF.
AUDIO_EXT = ".aiff" if sys.platform == "darwin" else ".wav"

LANGUAGE_NAMES = {
    "en": "English", "es": "Spanish", "fr": "French", "de": "German",
    "it": "Italian", "pt": "Portuguese", "nl": "Dutch", "sv": "Swedish",
    "nb": "Norwegian", "da": "Danish", "fi": "Finnish", "pl": "Polish",
    "ru": "Russian", "uk": "Ukrainian", "cs": "Czech", "sk": "Slovak",
    "hu": "Hungarian", "ro": "Romanian", "bg": "Bulgarian", "hr": "Croatian",
    "sl": "Slovenian", "el": "Greek", "tr": "Turkish", "he": "Hebrew",
    "ar": "Arabic", "fa": "Persian", "hi": "Hindi", "bn": "Bangla",
    "ta": "Tamil", "te": "Telugu", "kn": "Kannada", "mr": "Marathi",
    "th": "Thai", "vi": "Vietnamese", "id": "Indonesian", "ms": "Malay",
    "zh": "Chinese", "ja": "Japanese", "ko": "Korean", "ca": "Catalan",
    "kk": "Kazakh", "eu": "Basque", "gl": "Galician",
}


# ------------------------------------------------------------- PDF -> text --
# These functions know nothing about the window, so they can be tested alone.

def clean_text(raw):
    """Tidy up text pulled out of a PDF and return a list of paragraphs.
    PDFs store text line by line, so sentences arrive chopped up with
    line breaks and hyphens ("audio-\\nbook") that would make the voice stumble."""
    text = unicodedata.normalize("NFKC", raw)                        # "ﬁ" ligature -> "fi"
    text = text.replace("\r", "\n").replace("­", "")            # ­ = soft hyphen
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", " ", text)           # stray control characters
    text = re.sub(r"(\w)-\n\s*(?=[a-z])", r"\1", text)              # re-join hyphenated words
    paragraphs = []
    for block in re.split(r"\n\s*\n", text):                        # blank line = new paragraph
        block = re.sub(r"\s+", " ", block).strip()                   # line breaks -> spaces
        if re.search(r"\w", block):                                  # skip lines of only symbols
            paragraphs.append(block)
    return paragraphs


def split_sentences(paragraph, max_chars=MAX_CHUNK_CHARS):
    """Split a paragraph into sentences. A very long sentence is split again
    at a comma or space so no single piece takes forever to read."""
    pieces = re.findall(r"[^.!?…]+(?:[.!?…]+[\"'”’)\]]*|$)", paragraph)
    sentences = []
    for piece in pieces:
        piece = piece.strip()
        while len(piece) > max_chars:
            cut = piece.rfind(", ", 0, max_chars)
            cut = cut + 1 if cut > max_chars // 3 else piece.rfind(" ", 0, max_chars)
            if cut <= 0:
                cut = max_chars
            sentences.append(piece[:cut].strip())
            piece = piece[cut:].strip()
        if piece:
            sentences.append(piece)
    return sentences


def build_book(pages):
    """Turn [(page_number, raw_text), ...] into what the window shows and reads.

    Returns (display_text, headers, chunks):
      display_text - everything shown in the text box
      headers      - (start, end) of each "Page N" heading, to color them
      chunks       - one dict per sentence: {"page", "text", "start", "end"}
                     start/end are character positions in display_text,
                     so the sentence being read can be highlighted.
    """
    parts, headers, chunks = [], [], []
    length = 0

    def add(text):
        nonlocal length
        parts.append(text)
        length += len(text)

    for page_number, raw in pages:
        paragraphs = clean_text(raw)
        if not paragraphs:
            continue
        if parts:
            add("\n\n")
        heading = f"Page {page_number}"
        headers.append((length, length + len(heading)))
        add(heading + "\n")
        for p_index, paragraph in enumerate(paragraphs):
            if p_index:
                add("\n\n")
            for s_index, sentence in enumerate(split_sentences(paragraph)):
                if s_index:
                    add(" ")
                chunks.append({"page": page_number, "text": sentence,
                               "start": length, "end": length + len(sentence)})
                add(sentence)
    return "".join(parts), headers, chunks


def check_pdf_file(path):
    """Return an error message if the file breaks the upload rules, else None."""
    path = Path(path)
    if path.suffix.lower() != ".pdf":
        return "Please choose a PDF file (.pdf)."
    size_mb = path.stat().st_size / (1024 * 1024)
    if size_mb > MAX_FILE_MB:
        return f"That PDF is {size_mb:.1f} MB.\nPlease keep it under {MAX_FILE_MB} MB."
    return None


def open_pdf(path):
    """Open a PDF with pypdf and return the reader (raises ValueError with a friendly message)."""
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(path)
        if reader.is_encrypted and not reader.decrypt(""):
            raise ValueError("That PDF is password-protected. Remove the password and try again.")
        page_count = len(reader.pages)
    except (PdfReadError, OSError) as error:
        raise ValueError(f"That file couldn't be read. It may be damaged, or not really a PDF.\n\n({error})")
    if page_count == 0:
        raise ValueError("That PDF has no pages.")
    return reader


def extract_pages(reader, first, last):
    """Pull the text out of pages first..last (1-based, inclusive)."""
    pages = []
    for number in range(first, last + 1):
        try:
            pages.append((number, reader.pages[number - 1].extract_text() or ""))
        except Exception:          # one broken page shouldn't stop the whole book
            pages.append((number, ""))
    return pages


# ------------------------------------------------------- the speech helper --
# pyttsx3's runAndWait() blocks until it's done talking. If it ran inside the
# window, the window would freeze, and engine.stop() could never be clicked.
# So the speaking happens in a small helper process (this same file, started
# with --worker). Pause/Stop simply end that process; Play starts a new one
# at the current sentence.

def run_worker(mode):
    import pyttsx3

    engine = pyttsx3.init()

    if mode == "voices":
        voices = []
        for voice in engine.getProperty("voices"):
            languages = []
            for lang in voice.languages or []:
                if isinstance(lang, bytes):                 # eSpeak gives b'\x05en-us'
                    lang = lang.decode("utf-8", "ignore")
                lang = re.sub(r"[^A-Za-z_-]", "", str(lang)).replace("-", "_")
                if lang:
                    languages.append(lang)
            voices.append({"id": voice.id, "name": voice.name or voice.id,
                           "language": languages[0] if languages else ""})
        print(json.dumps({"voices": voices, "default": engine.getProperty("voice")}), flush=True)
        return

    job = json.load(sys.stdin)
    if job.get("voice"):
        engine.setProperty("voice", job["voice"])
    engine.setProperty("rate", engine.getProperty("rate") * job.get("speed", 1.0))
    engine.setProperty("volume", job.get("volume", 1.0))

    if mode == "save":
        engine.save_to_file(job["text"], job["path"])
        engine.runAndWait()
    else:                                              # mode == "speak"
        for index, text in job["chunks"]:
            print(f"S {index}", flush=True)            # tell the window which sentence is next
            engine.say(text)
            engine.runAndWait()
    print("E", flush=True)                             # finished normally


class SpeechWorker:
    """Runs the helper process and passes its messages to the window through a queue."""

    def __init__(self, mode, job, messages, generation):
        self.generation = generation
        self.messages = messages
        self.process = subprocess.Popen(
            [sys.executable, "-u", str(Path(__file__).resolve()), "--worker", mode],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8",
        )
        threading.Thread(target=self._talk, args=(job,), daemon=True).start()

    def _talk(self, job):
        try:
            # Written here (not in the window) so a big book never freezes the window
            self.process.stdin.write(json.dumps(job))
            self.process.stdin.close()
        except (BrokenPipeError, OSError, ValueError):
            pass
        for line in self.process.stdout:
            self.messages.put((self.generation, line.strip()))
        code = self.process.wait()
        error = self.process.stderr.read().strip()
        self.messages.put((self.generation, ("exit", code, error)))

    def stop(self):
        if self.process.poll() is None:
            self.process.kill()


# --------------------------------------------------------------- the window --

class AudiobookApp:
    def __init__(self, window):
        self.window = window
        self.window.title("PDF to Audiobook")
        self.window.config(padx=20, pady=16, bg=BG)
        self.window.minsize(720, 560)

        self.reader = None          # the open PDF (pypdf)
        self.pdf_path = None
        self.page_count = 0
        self.chunks = []            # sentences of the loaded pages
        self.chunk_starts = []      # chunk start positions, for click-to-jump
        self.loaded_range = None    # (first, last) pages in the text box
        self.pos = 0                # index of the sentence to read next
        self.state = "empty"        # empty / loading / ready / playing / paused / saving
        self.speed = DEFAULT_SPEED

        self.voices = []            # every voice on this computer
        self.voice_ids = []         # ids of the voices in the voice dropdown right now
        self.language_labels = {}   # "English (US)" -> "en_US"
        self.default_voice = None

        self.messages = queue.Queue()
        self.worker = None
        self.generation = 0         # messages from old (stopped) workers are ignored
        self.save_path = None

        self.style_widgets()
        self.build_window()
        self.refresh_controls()

        self.window.protocol("WM_DELETE_WINDOW", self.quit)
        self.window.bind("<space>", self.on_space)
        self.window.bind("<Left>", lambda e: self.skip(-1))
        self.window.bind("<Right>", lambda e: self.skip(1))
        self.window.bind("<Command-o>" if sys.platform == "darwin" else "<Control-o>",
                         lambda e: self.choose_pdf())

        # Load the voice list in the background (it takes about a second)
        self.voice_loader = SpeechWorker("voices", {}, self.messages, "voices")
        self.window.after(POLL_MS, self.poll)

    # ---------------------------------------------------------- styling --

    def style_widgets(self):
        """ttk's 'clam' theme lets every color be set (the Mac theme ignores them)."""
        style = ttk.Style(self.window)
        style.theme_use("clam")
        for name in ("TCombobox", "TSpinbox"):
            style.configure(name, fieldbackground=SURFACE, background=BUTTON_BG,
                            foreground=TEXT, arrowcolor=TEXT, bordercolor=BORDER,
                            lightcolor=SURFACE, darkcolor=SURFACE, insertcolor=TEXT,
                            selectbackground=HIGHLIGHT, selectforeground=TEXT, padding=3)
            style.map(name,
                      fieldbackground=[("disabled", BG), ("readonly", SURFACE)],
                      foreground=[("disabled", MUTED)],
                      arrowcolor=[("disabled", MUTED)],
                      selectbackground=[("readonly", SURFACE)],
                      selectforeground=[("readonly", TEXT)])
        style.configure("Vertical.TScrollbar", background=BUTTON_BG, troughcolor=BG,
                        bordercolor=BORDER, arrowcolor=TEXT, lightcolor=BUTTON_BG,
                        darkcolor=BUTTON_BG)
        # The dropdown list of a Combobox is a plain Listbox
        self.window.option_add("*TCombobox*Listbox.background", SURFACE)
        self.window.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.window.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        self.window.option_add("*TCombobox*Listbox.selectForeground", ACCENT_TEXT)

    def make_button(self, parent, text, command, accent=False, width=None):
        """A Label that acts like a button. macOS ignores tk.Button colors, so
        this is the only way to control them. Works with Tab + Return/Space too."""
        bg, hover = (ACCENT, ACCENT_HOVER) if accent else (BUTTON_BG, BUTTON_HOVER)
        fg = ACCENT_TEXT if accent else TEXT
        button = tk.Label(parent, text=text, bg=bg, fg=fg, padx=12, pady=6,
                          cursor="hand2", takefocus=True, width=width,
                          highlightthickness=2, highlightbackground=BG, highlightcolor=ACCENT)
        button.colors = (bg, hover, fg)
        button.enabled = True
        button.command = command

        def press(event=None):
            if button.enabled:
                button.command()
            return "break"

        button.bind("<Button-1>", press)
        button.bind("<Return>", press)
        button.bind("<space>", press)
        button.bind("<Enter>", lambda e: button.enabled and button.config(bg=button.colors[1]))
        button.bind("<Leave>", lambda e: button.enabled and button.config(bg=button.colors[0]))
        return button

    @staticmethod
    def set_enabled(button, enabled):
        button.enabled = enabled
        bg, hover, fg = button.colors
        if enabled:
            button.config(bg=bg, fg=fg, cursor="hand2", takefocus=True)
        else:
            button.config(bg=BG, fg=MUTED, cursor="arrow", takefocus=False)

    # ----------------------------------------------------------- layout --

    def build_window(self):
        w = self.window
        w.columnconfigure(0, weight=1)

        # Row 0: open / quit
        top = tk.Frame(w, bg=BG)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(1, weight=1)
        self.open_button = self.make_button(top, "📄 Open PDF…", self.choose_pdf, accent=True)
        self.open_button.grid(row=0, column=0, sticky="w")
        self.file_label = tk.Label(top, text="No PDF opened yet", bg=BG, fg=MUTED, anchor="w")
        self.file_label.grid(row=0, column=1, sticky="ew", padx=12)
        self.quit_button = self.make_button(top, "Quit", self.quit)
        self.quit_button.grid(row=0, column=2, sticky="e")

        tk.Label(w, text=f"Choose a PDF under {MAX_FILE_MB} MB. Up to {MAX_PAGES} pages "
                         "are read at a time (pick a page range for longer PDFs).",
                 bg=BG, fg=MUTED, anchor="w").grid(row=1, column=0, sticky="ew", pady=(6, 10))

        # Row 2: page range
        pages = tk.Frame(w, bg=BG)
        pages.grid(row=2, column=0, sticky="ew")
        tk.Label(pages, text="Pages:", bg=BG, fg=TEXT, width=7, anchor="w").pack(side="left")
        self.first_var = tk.StringVar(value="1")
        self.last_var = tk.StringVar(value="1")
        self.first_box = ttk.Spinbox(pages, from_=1, to=1, width=5, textvariable=self.first_var)
        self.first_box.pack(side="left")
        tk.Label(pages, text="to", bg=BG, fg=TEXT).pack(side="left", padx=6)
        self.last_box = ttk.Spinbox(pages, from_=1, to=1, width=5, textvariable=self.last_var)
        self.last_box.pack(side="left")
        self.pages_label = tk.Label(pages, text="", bg=BG, fg=MUTED)
        self.pages_label.pack(side="left", padx=(6, 12))
        self.load_button = self.make_button(pages, "Load pages", self.load_pages)
        self.load_button.pack(side="left")
        for box in (self.first_box, self.last_box):
            box.bind("<Return>", lambda e: self.load_pages())

        # Row 3: voice
        voice = tk.Frame(w, bg=BG)
        voice.grid(row=3, column=0, sticky="ew", pady=8)
        tk.Label(voice, text="Voice:", bg=BG, fg=TEXT, width=7, anchor="w").pack(side="left")
        self.language_box = ttk.Combobox(voice, state="disabled", width=24, values=["Loading voices…"])
        self.language_box.set("Loading voices…")
        self.language_box.pack(side="left")
        self.language_box.bind("<<ComboboxSelected>>", lambda e: self.fill_voice_box())
        self.voice_box = ttk.Combobox(voice, state="disabled", width=30)
        self.voice_box.pack(side="left", padx=8)
        self.voice_box.bind("<<ComboboxSelected>>", lambda e: self.restart_if_playing())
        self.sample_button = self.make_button(voice, "🔊 Try voice", self.try_voice)
        self.sample_button.pack(side="left")

        # Row 4: speed
        speed = tk.Frame(w, bg=BG)
        speed.grid(row=4, column=0, sticky="ew")
        tk.Label(speed, text="Speed:", bg=BG, fg=TEXT, width=7, anchor="w").pack(side="left")
        self.speed_buttons = {}
        for value in SPEEDS:
            button = self.make_button(speed, f"{value:g}×", lambda v=value: self.set_speed(v), width=4)
            button.pack(side="left", padx=(0, 4))
            self.speed_buttons[value] = button

        # Row 5: playback controls
        controls = tk.Frame(w, bg=BG)
        controls.grid(row=5, column=0, sticky="ew", pady=10)
        self.prev_button = self.make_button(controls, "⏮ Back", lambda: self.skip(-1))
        self.play_button = self.make_button(controls, "▶ Play", self.toggle_play, accent=True, width=9)
        self.stop_button = self.make_button(controls, "⏹ Stop", self.stop)
        self.next_button = self.make_button(controls, "Next ⏭", lambda: self.skip(1))
        for button in (self.prev_button, self.play_button, self.stop_button, self.next_button):
            button.pack(side="left", padx=(0, 6))
        self.save_button = self.make_button(controls, f"💾 Save as audio file ({AUDIO_EXT})…", self.save_audio)
        self.save_button.pack(side="right")

        # Row 6: the book text
        box = tk.Frame(w, bg=BORDER, padx=1, pady=1)
        box.grid(row=6, column=0, sticky="nsew")
        w.rowconfigure(6, weight=1)
        box.columnconfigure(0, weight=1)
        box.rowconfigure(0, weight=1)
        self.text = tk.Text(box, wrap="word", bg=SURFACE, fg=TEXT, font=("Georgia", 15),
                            padx=16, pady=12, spacing2=4, spacing3=4, relief="flat",
                            highlightthickness=0, cursor="hand2", width=70, height=16,
                            selectbackground=HIGHLIGHT, selectforeground=TEXT,
                            insertbackground=SURFACE)
        self.text.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(box, orient="vertical", command=self.text.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.text.config(yscrollcommand=scroll.set)
        self.text.tag_config("header", foreground=ACCENT, font=("Helvetica", 13, "bold"))
        self.text.tag_config("current", background=HIGHLIGHT, foreground=TEXT)
        self.text.bind("<Button-1>", self.on_text_click)
        self.show_text("Open a PDF to see its text here.\n\n"
                       "Tip: click any sentence to start reading from there.\n"
                       "Keys: Space = play/pause, ← → = previous/next sentence.")

        # Row 7: status bar
        self.status = tk.Label(w, text="", bg=BG, fg=MUTED, anchor="w")
        self.status.grid(row=7, column=0, sticky="ew", pady=(8, 0))

    # ------------------------------------------------------ PDF loading --

    def choose_pdf(self):
        if self.state in ("loading", "saving"):
            return
        path = filedialog.askopenfilename(title="Choose a PDF", filetypes=[("PDF files", "*.pdf")])
        if path:
            self.open_file(path)

    def open_file(self, path):
        problem = check_pdf_file(path)
        if problem:
            messagebox.showerror("Can't use that file", problem)
            return
        try:
            reader = open_pdf(path)
        except ValueError as error:
            messagebox.showerror("Can't open PDF", str(error))
            return

        self.stop()
        self.reader = reader
        self.pdf_path = Path(path)
        self.page_count = len(reader.pages)
        self.first_box.config(to=self.page_count)
        self.last_box.config(to=self.page_count)
        self.first_var.set("1")
        self.last_var.set(str(min(self.page_count, MAX_PAGES)))
        self.pages_label.config(text=f"of {self.page_count}")
        self.file_label.config(text=f"{self.pdf_path.name}  ({self.page_count} "
                                    f"page{'s' if self.page_count != 1 else ''})", fg=TEXT)
        self.open_button.config(text="📄 Open another PDF…")
        if self.page_count > MAX_PAGES:
            messagebox.showinfo("Long PDF", f"This PDF has {self.page_count} pages.\n"
                                f"Loading pages 1–{MAX_PAGES} now. Change the page range to "
                                "hear the rest.")
        self.load_pages()

    def read_page_range(self):
        """Check the page boxes. Returns (first, last) or None after showing an error."""
        try:
            first, last = int(self.first_var.get()), int(self.last_var.get())
        except ValueError:
            messagebox.showerror("Page range", "Pages need to be whole numbers.")
            return None
        if not (1 <= first <= last <= self.page_count):
            messagebox.showerror("Page range", f"Choose pages between 1 and {self.page_count}, "
                                               "with the first page before the last.")
            return None
        if last - first + 1 > MAX_PAGES:
            messagebox.showerror("Page range", f"That's {last - first + 1} pages. "
                                               f"Please pick {MAX_PAGES} pages or fewer.")
            return None
        return first, last

    def load_pages(self):
        if self.reader is None or self.state in ("loading", "saving"):
            return
        page_range = self.read_page_range()
        if page_range is None:
            return
        self.stop()
        self.state = "loading"
        self.set_status(f"Reading pages {page_range[0]}–{page_range[1]}…")
        self.refresh_controls()
        reader = self.reader
        # Pulling text out of many pages can take a few seconds: do it off the window's thread
        threading.Thread(target=lambda: self.messages.put(
            ("pages", page_range, extract_pages(reader, *page_range))), daemon=True).start()

    def pages_loaded(self, page_range, pages):
        display, headers, chunks = build_book(pages)
        self.chunks = chunks
        self.chunk_starts = [c["start"] for c in chunks]
        self.loaded_range = page_range
        self.pos = 0
        self.state = "ready"
        first, last = page_range
        if not chunks:
            self.show_text("No readable text was found on these pages.\n\n"
                           "This usually means the PDF is scanned pictures of pages. "
                           "Those need OCR (text recognition) before they can be read aloud.")
            self.set_status("Nothing to read on these pages.")
        else:
            self.show_text(display, headers)
            words = sum(len(c["text"].split()) for c in chunks)
            minutes = max(1, round(words / 175 / self.speed))   # ~175 words a minute at 1×
            self.set_status(f"Pages {first}–{last}: {words:,} words, {len(chunks):,} sentences, "
                            f"about {minutes} min at {self.speed:g}×. Press Play!")
        self.refresh_controls()

    def show_text(self, text, headers=()):
        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", text)
        for start, end in headers:
            self.text.tag_add("header", f"1.0+{start}c", f"1.0+{end}c")
        self.text.config(state="disabled")
        self.text.yview_moveto(0)

    # --------------------------------------------------------- voices --

    def voices_loaded(self, data):
        self.voices = sorted(data.get("voices", []), key=lambda v: v["name"].lower())
        self.default_voice = data.get("default")
        if not self.voices:
            self.language_box.set("No voices found")
            return
        languages = sorted({v["language"] for v in self.voices}, key=self.language_label)
        self.language_labels = {self.language_label(code): code for code in languages}
        labels = list(self.language_labels)
        self.language_box.config(values=labels, state="readonly")
        default = next((v for v in self.voices if v["id"] == self.default_voice), self.voices[0])
        self.language_box.set(self.language_label(default["language"]))
        self.fill_voice_box(select=default["id"])
        self.refresh_controls()

    @staticmethod
    def language_label(code):
        if not code:
            return "Other"
        base, _, region = code.partition("_")
        name = LANGUAGE_NAMES.get(base.lower(), base)
        return f"{name} ({region})" if region else name

    def fill_voice_box(self, select=None):
        code = self.language_labels.get(self.language_box.get(), "")
        voices = [v for v in self.voices if v["language"] == code]
        self.voice_ids = [v["id"] for v in voices]
        self.voice_box.config(values=[v["name"] for v in voices], state="readonly")
        index = self.voice_ids.index(select) if select in self.voice_ids else 0
        self.voice_box.current(index)
        self.restart_if_playing()

    def selected_voice(self):
        index = self.voice_box.current()
        return self.voice_ids[index] if 0 <= index < len(self.voice_ids) else None

    def try_voice(self):
        if self.state in ("loading", "saving") or not self.voice_ids:
            return
        self.pause()
        self.start_worker("speak", {
            "voice": self.selected_voice(), "speed": self.speed,
            "chunks": [[-1, f"Hi! I'm {self.voice_box.get()}. I can read your PDF out loud."]],
        })
        self.set_status(f"Trying {self.voice_box.get()} at {self.speed:g}×…")

    # ------------------------------------------------------- playback --

    def start_worker(self, mode, job):
        self.stop_worker()
        self.generation += 1
        try:
            self.worker = SpeechWorker(mode, job, self.messages, self.generation)
        except OSError as error:
            self.worker = None
            messagebox.showerror("Speech problem", f"Couldn't start the speech helper.\n\n{error}")

    def stop_worker(self):
        if self.worker:
            self.worker.stop()
            self.worker = None
        self.generation += 1          # ignore anything the old worker still says

    def play(self):
        if not self.chunks or self.state in ("loading", "saving"):
            return
        if self.pos >= len(self.chunks):
            self.pos = 0
        self.state = "playing"
        self.highlight(self.pos)
        self.start_worker("speak", {
            "voice": self.selected_voice(), "speed": self.speed,
            "chunks": [[i, self.chunks[i]["text"]] for i in range(self.pos, len(self.chunks))],
        })
        self.refresh_controls()

    def pause(self):
        self.stop_worker()
        if self.state == "playing":
            self.state = "paused"
            self.set_status(f"Paused on sentence {self.pos + 1:,} of {len(self.chunks):,}.")
        self.refresh_controls()

    def toggle_play(self):
        if self.state == "playing":
            self.pause()
        else:
            self.play()

    def stop(self):
        """Stop reading and go back to the start (or cancel a save in progress)."""
        if self.state == "saving":
            self.stop_worker()
            if self.save_path:
                Path(self.save_path).unlink(missing_ok=True)     # remove the half-written file
            self.state = "ready"
            self.set_status("Saving cancelled.")
        else:
            self.stop_worker()
            if self.state in ("playing", "paused"):
                self.state = "ready"
                self.set_status("Stopped.")
            self.pos = 0
            self.text.tag_remove("current", "1.0", "end")
        self.refresh_controls()

    def skip(self, step):
        if not self.chunks or self.state in ("loading", "saving"):
            return
        self.pos = min(max(self.pos + step, 0), len(self.chunks) - 1)
        self.highlight(self.pos)
        self.restart_if_playing()

    def set_speed(self, value):
        self.speed = value
        self.refresh_controls()
        self.restart_if_playing()

    def restart_if_playing(self):
        """New speed/voice/position: pick up again from the current sentence."""
        if self.state == "playing":
            self.play()

    def on_text_click(self, event):
        if not self.chunks or self.state in ("loading", "saving"):
            return "break"
        offset = self.text.count("1.0", f"@{event.x},{event.y}", "chars")
        offset = offset[0] if offset else 0
        index = max(bisect.bisect_right(self.chunk_starts, offset) - 1, 0)
        self.pos = index
        self.highlight(index)
        self.play()                   # click a sentence = read from there
        return "break"

    def on_space(self, event):
        if isinstance(event.widget, (ttk.Spinbox, ttk.Combobox)):
            return None               # let people type in those boxes
        self.toggle_play()
        return "break"

    def highlight(self, index):
        self.text.tag_remove("current", "1.0", "end")
        if 0 <= index < len(self.chunks):
            chunk = self.chunks[index]
            start, end = f"1.0+{chunk['start']}c", f"1.0+{chunk['end']}c"
            self.text.tag_add("current", start, end)
            self.text.see(end)
            self.text.see(start)
            if self.state == "playing":
                self.set_status(f"Reading sentence {index + 1:,} of {len(self.chunks):,} "
                                f"(page {chunk['page']}) at {self.speed:g}×")

    # ---------------------------------------------------------- saving --

    def save_audio(self):
        if not self.chunks or self.state in ("loading", "saving"):
            return
        self.pause()
        first, last = self.loaded_range
        suffix = f"_p{first}" if first == last else f"_p{first}-{last}"
        path = filedialog.asksaveasfilename(
            title="Save audiobook", initialdir=self.pdf_path.parent,
            initialfile=f"{self.pdf_path.stem}{suffix}{AUDIO_EXT}",
            defaultextension=AUDIO_EXT, filetypes=[("Audio", f"*{AUDIO_EXT}")])
        if not path:
            return
        path = str(Path(path).with_suffix(AUDIO_EXT))     # the OS voice can only write this type
        self.save_path = path
        self.state = "saving"
        self.text.tag_remove("current", "1.0", "end")
        self.start_worker("save", {
            "voice": self.selected_voice(), "speed": self.speed, "path": path,
            "text": " ".join(c["text"] for c in self.chunks),
        })
        self.set_status("Saving the audiobook… (this can take a while for long PDFs; "
                        "Stop cancels)")
        self.refresh_controls()

    # ------------------------------------------------ messages from workers --

    def poll(self):
        """Every 100 ms: handle what the helper processes and threads reported."""
        while True:
            try:
                message = self.messages.get_nowait()
            except queue.Empty:
                break
            if message[0] == "pages":
                self.pages_loaded(message[1], message[2])
                continue
            generation, payload = message
            if generation == "voices":            # the voice list loader (runs once at start)
                self.voice_list_finished(payload)
                continue
            if generation != self.generation:
                continue                          # an old, stopped worker: ignore it
            self.handle_worker_message(payload)
        self.window.after(POLL_MS, self.poll)

    def handle_worker_message(self, payload):
        if isinstance(payload, tuple):            # ("exit", code, error)
            _, code, error = payload
            self.worker = None
            self.worker_finished(code, error)
        elif payload.startswith("S "):            # starting a new sentence
            index = int(payload[2:])
            if index >= 0 and self.state == "playing":
                self.pos = index
                self.highlight(index)

    def worker_finished(self, code, error):
        if code != 0:
            if self.state == "saving" and self.save_path:
                Path(self.save_path).unlink(missing_ok=True)
            self.state = "ready" if self.chunks else "empty"
            self.refresh_controls()
            messagebox.showerror("Speech problem", "The speech engine stopped unexpectedly.\n\n"
                                 + (error[-800:] or f"Exit code {code}"))
            return
        if self.state == "playing":
            self.state = "ready"
            self.pos = 0
            self.text.tag_remove("current", "1.0", "end")
            self.set_status("Finished reading! 🎉 Press Play to start again.")
        elif self.state == "saving":
            self.state = "ready"
            saved = Path(self.save_path)
            if saved.exists() and saved.stat().st_size > 0:
                size_mb = saved.stat().st_size / (1024 * 1024)
                self.set_status(f"Saved {saved.name} ({size_mb:.1f} MB).")
                messagebox.showinfo("Saved!", f"Saved to:\n{saved}")
            else:
                self.set_status("Saving didn't work.")
                messagebox.showerror("Couldn't save", "The voice engine didn't write an audio file.")
        else:
            self.set_status("")                   # a "Try voice" sample finished
        self.refresh_controls()

    def voice_list_finished(self, payload):
        if isinstance(payload, tuple):            # ("exit", code, error)
            _, code, error = payload
            if code != 0:
                self.language_box.set("No voices found")
                messagebox.showerror("Speech problem", "Couldn't load this computer's voices.\n\n"
                                     + (error[-800:] or f"Exit code {code}"))
        elif payload.startswith("{"):
            self.voices_loaded(json.loads(payload))

    # --------------------------------------------------------- the rest --

    def set_status(self, text):
        self.status.config(text=text)

    def refresh_controls(self):
        """Turn buttons on/off to match what you can do right now."""
        busy = self.state in ("loading", "saving")
        has_book = bool(self.chunks)
        self.set_enabled(self.open_button, not busy)
        self.set_enabled(self.load_button, self.reader is not None and not busy)
        for box in (self.first_box, self.last_box):
            box.config(state="disabled" if busy or self.reader is None else "normal")
        voice_ready = bool(self.voice_ids)
        for box in (self.language_box, self.voice_box):
            box.config(state="readonly" if voice_ready and not busy else "disabled")
        self.set_enabled(self.sample_button, voice_ready and not busy)
        self.set_enabled(self.play_button, has_book and voice_ready and not busy)
        self.set_enabled(self.prev_button, has_book and not busy)
        self.set_enabled(self.next_button, has_book and not busy)
        self.set_enabled(self.stop_button, self.state in ("playing", "paused", "saving"))
        self.set_enabled(self.save_button, has_book and voice_ready and not busy)
        self.play_button.config(text="⏸ Pause" if self.state == "playing" else "▶ Play")
        self.stop_button.config(text="✖ Cancel save" if self.state == "saving" else "⏹ Stop")
        for value, button in self.speed_buttons.items():
            if value == self.speed:
                button.colors = (ACCENT, ACCENT_HOVER, ACCENT_TEXT)
            else:
                button.colors = (BUTTON_BG, BUTTON_HOVER, TEXT)
            self.set_enabled(button, self.state != "saving")

    def quit(self):
        if self.state == "saving" and not messagebox.askyesno(
                "Quit?", "The audiobook is still being saved. Stop saving and quit?"):
            return
        if self.state == "saving":
            self.stop()
        self.stop_worker()
        self.voice_loader.stop()
        self.window.destroy()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        run_worker(sys.argv[2])
    else:
        root = tk.Tk()
        AudiobookApp(root)
        root.mainloop()
