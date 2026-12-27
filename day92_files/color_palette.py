"""
Day 92: Image Color Palette Generator
-------------------------------------
A Tkinter desktop app: open an image and get its 10 most common colors,
with HEX codes you can click to copy (like Flat UI Colors).

How to run:
    pip install -r requirements.txt
    python3 color_palette.py

Sources I used:
https://flatuicolors.com/palette/defo                       (from the assignment)
http://www.coolphptools.com/color_extract#demo               (from the assignment)
https://www.generativelabs.com/insights/color-palette-from-image-python
    (KMeans palette code: downsample, cluster, sort light to dark, swatch bar)
https://pypi.org/project/artutils/                           (KMeans, LAB color distance, sorting, opposite colors)
"""

import os
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

# artutils imports matplotlib. "Agg" tells matplotlib not to open windows of its own.
os.environ.setdefault("MPLBACKEND", "Agg")

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageTk
from artutils.clustering import fit_kmeans, kmeans_centers_to_hex
from artutils.color_utils import delta_e, generate_opposite_palette, hex_to_lab
from artutils.palette_tools import sort_palette_by_closeness

# ---------------------------------------------------------------- settings --

# Upload rules - change these lines to change the limits everywhere.
MAX_FILE_MB = 20
SUPPORTED_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif", ".tiff"]
SUPPORTED_TEXT = "JPG, PNG, WebP, GIF, BMP, or TIFF"
IMAGE_TYPES = [("Images", " ".join(f"*{ext}" for ext in SUPPORTED_EXTENSIONS))]

COLOR_CHOICES = [5, 8, 10]
DEFAULT_COLORS = 10            # the assignment asks for the top 10
SORT_CHOICES = {"common": "Most common", "light": "Light → dark", "similar": "Similar together"}
SAMPLE_SIZE = (200, 200)       # colors are found on a small copy: much faster, same result
EXTRA_CLUSTERS = 6             # find a few extra colors, then merge near-twins
MAX_EXTRA_CLUSTERS = 48        # most extra families to try for very low-variety images
SAME_COLOR_DELTA_E = 10        # LAB distance under this = "looks like the same color"
PREVIEW_SIZE = (520, 380)
SWATCHES_PER_ROW = 5

# Colors - every widget sets these explicitly, so the app looks the same in
# macOS Light AND Dark Mode. Each text/background pair passes WCAG AA (4.5:1+).
BG = "#f7f3ec"
SURFACE = "#ffffff"
TEXT = "#1c1917"
MUTED = "#57534e"
BORDER = "#a8a29e"
BUTTON_BG = "#e7e0d4"
BUTTON_HOVER = "#d6cbb8"
ACCENT = "#5b21b6"
ACCENT_HOVER = "#4c1d95"
ACCENT_TEXT = "#ffffff"


# --------------------------------------------------------- the color math --
# These functions know nothing about the window, so they can be tested alone.

def contrast_ratio(hex1, hex2):
    """WCAG contrast ratio between two colors (1 = none, 21 = black on white)."""
    def luminance(hex_color):
        channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    light, dark = sorted([luminance(hex1), luminance(hex2)], reverse=True)
    return (light + 0.05) / (dark + 0.05)


def text_color_for(hex_color):
    """Black or white, whichever is easier to read on this swatch."""
    on_black = contrast_ratio(hex_color, "#000000")
    on_white = contrast_ratio(hex_color, "#ffffff")
    return "#000000" if on_black >= on_white else "#ffffff"


def brightness(hex_color):
    """Perceived brightness (the formula from the KMeans palette code)."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def image_pixels(image):
    """A small copy of the image as a list of [R, G, B] pixels.
    See-through pixels (like a PNG's transparent background) are skipped."""
    small = image.copy()
    small.thumbnail(SAMPLE_SIZE)
    rgba = np.asarray(small.convert("RGBA")).reshape(-1, 4)
    visible = rgba[rgba[:, 3] >= 128]
    return visible[:, :3].astype(float)


def extract_palette(image, count=DEFAULT_COLORS):
    """Find the `count` most common colors in an image.

    Returns [(hex, share), ...], most common first. share = fraction of the image (0-1).

    1. Group similar pixels into color families with KMeans (artutils.fit_kmeans).
    2. Count how many pixels landed in each family: that's how common it is.
    3. KMeans sometimes splits one color into two near-identical shades, so
       families that look the same (LAB distance < 10) are merged.
    """
    pixels = image_pixels(image)
    if len(pixels) == 0:
        raise ValueError("That image is completely see-through, so it has no colors to find.")

    distinct = len(np.unique(pixels, axis=0))
    extra = EXTRA_CLUSTERS
    while True:
        clusters = min(count + extra, distinct)            # a 3-color logo can't have 10 colors
        palette = merged_clusters(pixels, clusters)
        # Lots of similar shades (like a dark, warm photo) can merge down to fewer
        # colors than asked for: look for more families and try again.
        if len(palette) >= count or clusters == distinct or extra >= MAX_EXTRA_CLUSTERS:
            break
        extra *= 2

    palette.sort(key=lambda p: -p[1])
    total = len(pixels)
    return [(hex_color, size / total) for hex_color, size, _ in palette[:count]]


def merged_clusters(pixels, clusters):
    """KMeans into `clusters` families, then merge families that look the same.
    Returns [[hex, pixel count, lab], ...]."""
    kmeans = fit_kmeans(pixels, max_k=clusters)
    sizes = np.bincount(kmeans.labels_, minlength=clusters)
    hexes = kmeans_centers_to_hex(kmeans.cluster_centers_)

    palette = []
    for index in np.argsort(-sizes):
        hex_color, lab = hexes[index], hex_to_lab(hexes[index])
        twin = next((p for p in palette if delta_e(p[2], lab) < SAME_COLOR_DELTA_E), None)
        if twin:
            twin[1] += sizes[index]     # same-looking color: add its pixels to the twin
        else:
            palette.append([hex_color, sizes[index], lab])
    return palette


def sort_palette(palette, how):
    """Reorder [(hex, share), ...]: by share, by brightness, or similar colors side by side."""
    if how == "light":
        return sorted(palette, key=lambda p: -brightness(p[0]))
    if how == "similar":
        shares = dict(palette)
        return [(h, shares[h]) for h in sort_palette_by_closeness([h for h, _ in palette])]
    return sorted(palette, key=lambda p: -p[1])


def opposite_colors(palette):
    """The complementary color of each one (opposite side of the color wheel), via artutils."""
    return generate_opposite_palette([hex_color for hex_color, _ in palette])


FONT_CHOICES = ["Arial Unicode.ttf", "Arial.ttf", "DejaVuSans.ttf"]


def get_font(size):
    """First system font that exists, or Pillow's built-in one (from my Day 85 app)."""
    for name in FONT_CHOICES:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def palette_card(image, palette, opposites=None, width=1200):
    """The image with a bar of labeled swatches under it (like the KMeans palette code).
    If `opposites` is given, a second bar of complementary colors is added."""
    photo = image.convert("RGB")
    photo = photo.resize((width, max(1, round(photo.height * width / photo.width))))
    swatch_w = width // len(palette)
    swatch_h = swatch_w if len(palette) <= 5 else round(swatch_w * 1.2)
    rows = [palette] + ([[(h, None) for h in opposites]] if opposites else [])
    card = Image.new("RGB", (width, photo.height + swatch_h * len(rows)), "#ffffff")
    card.paste(photo, (0, 0))
    draw = ImageDraw.Draw(card)
    font = get_font(max(12, swatch_w // 7))
    for row_index, row in enumerate(rows):
        top = photo.height + row_index * swatch_h
        for i, (hex_color, share) in enumerate(row):
            left = i * swatch_w
            right = width if i == len(row) - 1 else left + swatch_w
            draw.rectangle([left, top, right, top + swatch_h], fill=hex_color)
            label = hex_color.upper() + (f"\n{share:.0%}" if share is not None else "")
            draw.multiline_text((left + swatch_w // 2, top + swatch_h // 2), label, font=font,
                                fill=text_color_for(hex_color), anchor="mm", align="center")
    return card


def check_image_file(path):
    """Return an error message if the file breaks the upload rules, else None."""
    path = Path(path)
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        return (f"Please choose a {SUPPORTED_TEXT} image.\n"
                "(iPhone HEIC photos: export them as JPG first.)")
    size_mb = path.stat().st_size / (1024 * 1024)
    if size_mb > MAX_FILE_MB:
        return f"That image is {size_mb:.1f} MB.\nPlease keep it under {MAX_FILE_MB} MB."
    return None


def load_image(path):
    """Open an image (raises ValueError with a friendly message)."""
    try:
        with Image.open(path) as img:
            img.seek(0)                                     # first frame of a GIF
            return ImageOps.exif_transpose(img).copy()      # phone photos the right way up
    except Image.DecompressionBombError:
        raise ValueError("That image is too big to open safely (over ~179 megapixels).\n"
                         "Try resizing it smaller first.")
    except (OSError, Image.UnidentifiedImageError):
        raise ValueError("That file couldn't be read. It may be damaged, or not really an image.")


# --------------------------------------------------------------- the window --

class PaletteApp:
    def __init__(self, window):
        self.window = window
        self.window.title("Image Color Palette Generator")
        self.window.config(padx=20, pady=16, bg=BG)

        self.image = None
        self.image_path = None
        self.preview_photo = None   # Tkinter needs us to keep a reference to this!
        self.palette = []           # [(hex, share), ...] most common first
        self.count = DEFAULT_COLORS
        self.sort_by = "common"
        self.show_opposites = False
        self.busy = False
        self.job = 0                # results from an older image/setting are ignored
        self.results = queue.Queue()

        self.build_window()
        self.refresh_controls()
        self.window.bind("<Command-o>" if sys.platform == "darwin" else "<Control-o>",
                         lambda e: self.choose_image())
        self.poll_results()

    # ---------------------------------------------------------- buttons --

    def make_button(self, parent, text, command, accent=False, width=None):
        """A Label that acts like a button. macOS ignores tk.Button colors, so
        this is the only way to control them. Works with Tab + Return/Space too."""
        bg, hover = (ACCENT, ACCENT_HOVER) if accent else (BUTTON_BG, BUTTON_HOVER)
        fg = ACCENT_TEXT if accent else TEXT
        button = tk.Label(parent, text=text, bg=bg, fg=fg, padx=12, pady=6, width=width,
                          cursor="hand2", takefocus=True,
                          highlightthickness=2, highlightbackground=BG, highlightcolor=ACCENT)
        button.colors = (bg, hover, fg)
        button.enabled = True

        def press(event=None):
            if button.enabled:
                command()
            return "break"

        for key in ("<Button-1>", "<Return>", "<space>"):
            button.bind(key, press)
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

        top = tk.Frame(w, bg=BG)
        top.grid(row=0, column=0, columnspan=2, sticky="ew")
        top.columnconfigure(1, weight=1)
        self.open_button = self.make_button(top, "🖼 Open image…", self.choose_image, accent=True)
        self.open_button.grid(row=0, column=0, sticky="w")
        self.file_label = tk.Label(top, text="No image opened yet", bg=BG, fg=MUTED, anchor="w")
        self.file_label.grid(row=0, column=1, sticky="ew", padx=12)
        self.make_button(top, "Quit", self.window.destroy).grid(row=0, column=2, sticky="e")

        tk.Label(w, text=f"Choose a {SUPPORTED_TEXT} image under {MAX_FILE_MB} MB.",
                 bg=BG, fg=MUTED, anchor="w").grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 10))

        # Left: image preview
        self.preview = tk.Label(w, text="Open an image to find its colors", bg=SURFACE, fg=MUTED,
                                width=PREVIEW_SIZE[0], height=PREVIEW_SIZE[1],
                                highlightthickness=1, highlightbackground=BORDER)
        self.preview.grid(row=2, column=0, sticky="nw")
        self.preview_blank = tk.PhotoImage(width=PREVIEW_SIZE[0], height=PREVIEW_SIZE[1])
        self.preview.config(image=self.preview_blank, compound="center")

        # Right: settings
        side = tk.Frame(w, bg=BG)
        side.grid(row=2, column=1, sticky="nw", padx=(20, 0))
        self.count_buttons = self.choice_row(side, "Colors", COLOR_CHOICES,
                                             lambda value: str(value), self.set_count)
        self.sort_buttons = self.choice_row(side, "Sort", list(SORT_CHOICES),
                                            lambda key: SORT_CHOICES[key], self.set_sort, vertical=True)
        tk.Label(side, text="Extras", bg=BG, fg=TEXT, font=("Helvetica", 13, "bold"),
                 anchor="w").pack(fill="x", pady=(14, 4))
        self.opposite_button = self.make_button(side, "", self.toggle_opposites)
        self.opposite_button.pack(fill="x", pady=2)
        self.copy_all_button = self.make_button(side, "📋 Copy all HEX codes", self.copy_all)
        self.copy_all_button.pack(fill="x", pady=2)
        self.save_button = self.make_button(side, "💾 Save palette image…", self.save_card)
        self.save_button.pack(fill="x", pady=2)

        # Bottom: the palette
        tk.Label(w, text="Palette  (click a color to copy its HEX code)", bg=BG, fg=TEXT,
                 font=("Helvetica", 13, "bold"), anchor="w").grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(14, 4))
        self.swatch_frame = tk.Frame(w, bg=BG)
        self.swatch_frame.grid(row=4, column=0, columnspan=2, sticky="ew")
        self.opposite_title = tk.Label(w, text="Complementary colors  (opposite side of the color wheel)",
                                       bg=BG, fg=TEXT, font=("Helvetica", 13, "bold"), anchor="w")
        self.opposite_frame = tk.Frame(w, bg=BG)

        self.status = tk.Label(w, text="", bg=BG, fg=MUTED, anchor="w")
        self.status.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(10, 0))

    def choice_row(self, parent, title, values, label, on_pick, vertical=False):
        """A title plus a group of buttons where one is selected (like radio buttons)."""
        tk.Label(parent, text=title, bg=BG, fg=TEXT, font=("Helvetica", 13, "bold"),
                 anchor="w").pack(fill="x", pady=(14 if vertical else 0, 4))
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x")
        buttons = {}
        for value in values:
            button = self.make_button(row, label(value), lambda v=value: on_pick(v),
                                      width=None if vertical else 3)
            if vertical:
                button.pack(fill="x", pady=2)
            else:
                button.pack(side="left", padx=(0, 4))
            buttons[value] = button
        return buttons

    # ------------------------------------------------------- open image --

    def choose_image(self):
        if self.busy:
            return
        path = filedialog.askopenfilename(title="Choose an image", filetypes=IMAGE_TYPES)
        if path:
            self.open_file(path)

    def open_file(self, path):
        problem = check_image_file(path)
        if problem:
            messagebox.showerror("Can't use that file", problem)
            return
        try:
            image = load_image(path)
        except ValueError as error:
            messagebox.showerror("Can't open image", str(error))
            return
        self.image, self.image_path = image, Path(path)
        self.file_label.config(text=f"{self.image_path.name}  ({image.width} x {image.height})", fg=TEXT)
        self.open_button.config(text="🖼 Open another image…")
        preview = image.copy()
        preview.thumbnail(PREVIEW_SIZE)
        self.preview_photo = ImageTk.PhotoImage(preview)
        self.preview.config(image=self.preview_photo, text="",
                            width=preview.width, height=preview.height)
        self.find_colors()

    # ----------------------------------------------------- find colors --

    def find_colors(self):
        if self.image is None:
            return
        self.job += 1
        self.busy = True
        self.palette = []
        self.draw_palette()
        self.set_status("Finding the most common colors…")
        self.refresh_controls()
        job, image, count = self.job, self.image, self.count

        def work():        # KMeans takes about a second: keep the window responsive
            try:
                result = extract_palette(image, count)
            except Exception as error:          # show any problem instead of crashing
                result = error
            self.results.put((job, result))     # only the main thread may touch the window

        threading.Thread(target=work, daemon=True).start()

    def poll_results(self):
        while not self.results.empty():
            self.colors_found(*self.results.get())
        self.window.after(50, self.poll_results)

    def colors_found(self, job, result):
        if job != self.job:
            return                  # a newer image/setting was picked meanwhile
        self.busy = False
        if isinstance(result, Exception):
            self.palette = []
            self.set_status("")
            messagebox.showerror("Couldn't find colors", str(result))
        else:
            self.palette = result
            found = len(result)
            note = "" if found == self.count else f" (this image only has {found} clearly different colors)"
            self.set_status(f"Found {found} colors{note}. Click one to copy its HEX code.")
        self.draw_palette()
        self.refresh_controls()

    def set_count(self, value):
        self.count = value
        self.refresh_controls()
        self.find_colors()

    def set_sort(self, key):
        self.sort_by = key
        self.refresh_controls()
        self.draw_palette()

    def toggle_opposites(self):
        self.show_opposites = not self.show_opposites
        self.refresh_controls()
        self.draw_palette()

    def sorted_palette(self):
        return sort_palette(self.palette, self.sort_by)

    # ---------------------------------------------------------- swatches --

    def draw_palette(self):
        for frame in (self.swatch_frame, self.opposite_frame):
            for child in frame.winfo_children():
                child.destroy()
        palette = self.sorted_palette()
        for i, (hex_color, share) in enumerate(palette):
            self.make_swatch(self.swatch_frame, i, hex_color, f"{share:.1%}")

        if self.show_opposites and palette:
            self.opposite_title.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(12, 4))
            self.opposite_frame.grid(row=6, column=0, columnspan=2, sticky="ew")
            for i, hex_color in enumerate(opposite_colors(palette)):
                self.make_swatch(self.opposite_frame, i, hex_color, "opposite")
        else:
            self.opposite_title.grid_remove()
            self.opposite_frame.grid_remove()

    def make_swatch(self, parent, index, hex_color, caption):
        fg = text_color_for(hex_color)
        swatch = tk.Label(parent, text=f"{hex_color.upper()}\n{caption}", bg=hex_color, fg=fg,
                          font=("Menlo", 13, "bold"), width=14, height=3, cursor="hand2",
                          takefocus=True, highlightthickness=2,
                          highlightbackground=BG, highlightcolor=ACCENT)
        swatch.grid(row=index // SWATCHES_PER_ROW, column=index % SWATCHES_PER_ROW,
                    padx=(0, 6), pady=(0, 6), sticky="ew")
        for key in ("<Button-1>", "<Return>", "<space>"):
            swatch.bind(key, lambda e, h=hex_color: self.copy(h))

    # ---------------------------------------------------- copy and save --

    def copy(self, text):
        self.window.clipboard_clear()
        self.window.clipboard_append(text)
        shown = text if len(text) < 40 else text[:37] + "…"
        self.set_status(f"Copied {shown} to the clipboard ✔")
        return "break"

    def copy_all(self):
        if self.palette:
            self.copy(", ".join(h for h, _ in self.sorted_palette()))

    def save_card(self):
        if not self.palette or self.busy:
            return
        path = filedialog.asksaveasfilename(
            title="Save palette image", initialdir=self.image_path.parent,
            initialfile=f"{self.image_path.stem}_palette.png",
            defaultextension=".png", filetypes=[("PNG image", "*.png")])
        if not path:
            return
        palette = self.sorted_palette()
        opposites = opposite_colors(palette) if self.show_opposites else None
        try:
            palette_card(self.image, palette, opposites).save(Path(path).with_suffix(".png"))
        except (OSError, ValueError) as error:
            messagebox.showerror("Couldn't save", str(error))
            return
        self.set_status(f"Saved {Path(path).with_suffix('.png').name} ✔")

    # --------------------------------------------------------- the rest --

    def set_status(self, text):
        self.status.config(text=text)

    def refresh_controls(self):
        has_palette = bool(self.palette) and not self.busy
        self.set_enabled(self.open_button, not self.busy)
        for group, current in ((self.count_buttons, self.count), (self.sort_buttons, self.sort_by)):
            for value, button in group.items():
                selected = value == current
                button.colors = ((ACCENT, ACCENT_HOVER, ACCENT_TEXT) if selected
                                 else (BUTTON_BG, BUTTON_HOVER, TEXT))
                self.set_enabled(button, not self.busy)
        self.opposite_button.config(text=("☑" if self.show_opposites else "☐") + " Show complementary colors")
        for button in (self.opposite_button, self.copy_all_button, self.save_button):
            self.set_enabled(button, has_palette)


if __name__ == "__main__":
    root = tk.Tk()
    PaletteApp(root)
    root.mainloop()
