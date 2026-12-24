"""
Day 85: image watermarking
--------------------------
A Tkinter desktop app: open any image, type some text, and save a copy
with that text stamped on it as a watermark.

How to run:
    pip install Pillow
    python3 image_watermarking.py

sources i've used
https://www.youtube.com/watch?v=uxomwXLorzg

https://www.thecodingcouple.com/watermark-images-python-pillow-pil/
"""

import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageTk

PREVIEW_SIZE = (600, 450)      # max size of the preview inside the window

# Colors - every widget sets these explicitly, so the app looks the same in
# macOS Light AND Dark Mode. Each text/background pair passes WCAG AA contrast.
BG = "#ffffff"          # window background
BOX_BG = "#f2f2f2"      # preview box background
TEXT = "#1f1f1f"        # main text (16.5:1 on white)
MUTED = "#595959"       # secondary text (7.0:1 on white, 6.3:1 on the preview box)

# Upload rules - change these lines to change the limits everywhere.
MAX_FILE_MB = 20
SUPPORTED_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif", ".tiff"]
SUPPORTED_TEXT = "JPG, PNG, WebP, GIF, BMP, or TIFF"

# Image types the "Open" dialog will show
IMAGE_TYPES = [("Images", " ".join(f"*{ext}" for ext in SUPPORTED_EXTENSIONS))]


# Fonts to try, in order. Pillow's built-in font only covers basic characters
# (an em dash "—" or accented letters can show up as boxes), so we prefer a
# real system font: Arial Unicode / Arial (macOS & Windows), DejaVu (Linux).
FONT_CHOICES = ["Arial Unicode.ttf", "Arial.ttf", "DejaVuSans.ttf"]


def get_font(size):
    """Return the first system font that exists, or Pillow's built-in one."""
    for name in FONT_CHOICES:
        try:
            return ImageFont.truetype(name, size)
        except OSError:          # font not installed on this computer
            continue
    return ImageFont.load_default(size=size)


"""

THE WATERMARK
This is the actual image work - it knows nothing about the window, so it
can be reused (or tested) on its own.
"""
def add_watermark(image, text):
    """Returns a NEW image with `text` in the bottom-right corner,
    in semi-transparent white with a dark outline so it shows up on
    both light and dark photos. The original image is not changed."""
    base = image.convert("RGBA")       # RGBA = colors + transparency
    if not text.strip():
        return base

    # Draw the text on a see-through layer the same size as the image...
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    # ...pick a font size: about 1/20 of the image width...
    font_size = max(1, base.width // 20)
    font = get_font(font_size)
    outline = max(1, font_size // 15)
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font, stroke_width=outline)

    # ...but if the text is too wide (long text or a tiny image), it shrinks it so that it fits within 90% of the width instead of getting cut off.

    max_width = base.width * 0.9
    if right - left > max_width:
        font_size = max(1, int(font_size * max_width / (right - left)))
        font = get_font(font_size)
        outline = max(1, font_size // 15)
        left, top, right, bottom = draw.textbbox((0, 0), text, font=font, stroke_width=outline)

    # ...and line it up with the bottom-right corner.
    margin = font_size // 2
    x = base.width - (right - left) - margin
    y = base.height - (bottom - top) - margin

    # ...and draw it. The 4th number (160 out of 255) is the opacity.
    draw.text((x - left, y - top), text, font=font,
              fill=(255, 255, 255, 160),
              stroke_width=outline, stroke_fill=(0, 0, 0, 120))

    # Layers the text layer over the photo.
    return Image.alpha_composite(base, layer)


def save_image(image, path):
    """Save the watermarked image. JPEGs can't store transparency,
    so convert those to plain RGB first."""
    path = Path(path)
    if path.suffix.lower() in (".jpg", ".jpeg"):
        image = image.convert("RGB")
    image.save(path)



# ---THE WINDOW (da gooey)---


class WatermarkApp:
    def __init__(self, window):
        self.window = window
        self.window.title("Image Watermarker")
        self.window.config(padx=20, pady=20, bg=BG)

        self.original = None       # the full-size image that was opened
        self.image_path = None     # where it came from (to suggest a save name)
        self.preview_photo = None  # Tkinter needs us to keep a reference to this!

#rows (R#)
        # R0: Open button + file name
        tk.Button(window, text="Open Image...", command=self.open_image,
                  fg=TEXT, highlightbackground=BG).grid(row=0, column=0, sticky="w")
        self.file_label = tk.Label(window, text="No image opened yet", bg=BG, fg=MUTED)
        self.file_label.grid(row=0, column=1, columnspan=2, sticky="w", padx=10)

        # R1: tell people the upload rules up front
        tk.Label(window, text=f"Choose a {SUPPORTED_TEXT} image under {MAX_FILE_MB} MB.",
                 bg=BG, fg=MUTED).grid(row=1, column=0, columnspan=3, sticky="w", pady=(4, 0))

        # R2: watermark text - the preview updates as you type
        tk.Label(window, text="Watermark text:", bg=BG, fg=TEXT).grid(row=2, column=0, sticky="w", pady=10)
        self.text_var = tk.StringVar(value="© Your Name")
        self.text_var.trace_add("write", lambda *args: self.update_preview())
        tk.Entry(window, textvariable=self.text_var, width=40,
                 bg="#ffffff", fg=TEXT, insertbackground=TEXT,     # insertbackground = cursor color
                 highlightthickness=1, highlightcolor=TEXT, highlightbackground=MUTED
                 ).grid(row=2, column=1, sticky="w", padx=10)

        self.save_button = tk.Button(window, text="Save Watermarked Image...",
                                     command=self.save, state="disabled",
                                     fg=TEXT, highlightbackground=BG)
        self.save_button.grid(row=2, column=2, sticky="e")

        # R3: preview
        self.preview = tk.Label(window, text="Open an image to see a preview here",
                                width=70, height=20, bg=BOX_BG, fg=MUTED)
        self.preview.grid(row=3, column=0, columnspan=3, pady=(10, 0))

    def open_image(self):
        path = filedialog.askopenfilename(title="Choose an image", filetypes=IMAGE_TYPES)
        if not path:            # user pressed Cancel
            return

        # Checks the file type and size BEFORE opening it.
        if Path(path).suffix.lower() not in SUPPORTED_EXTENSIONS:
            messagebox.showerror("File type not supported",
                                 f"Please choose a {SUPPORTED_TEXT} image.\n"
                                 "(iPhone HEIC photos: export them as JPG first.)")
            return

        size_mb = Path(path).stat().st_size / (1024 * 1024)
        if size_mb > MAX_FILE_MB:
            messagebox.showerror("File too large",
                                 f"That image is {size_mb:.1f} MB.\n"
                                 f"Please keep it under {MAX_FILE_MB} MB.")
            return

        try:
            with Image.open(path) as img:
                # exif_transpose fixes phone photos that would otherwise show sideways
                self.original = ImageOps.exif_transpose(img).copy()
        except Image.DecompressionBombError:
            # Pillow refuses images over ~179 megapixels (e.g. 15000 x 12000)
            # to protect your computer's memory.
            messagebox.showerror("Image too large",
                                 "That image is too big to open safely (over ~179 megapixels).\n"
                                 "Try resizing it smaller first.")
            return
        except (OSError, Image.UnidentifiedImageError):
            # The file had a supported extension, but the contents are damaged or not really an image.
            messagebox.showerror("Can't open file",
                                 "That file couldn't be read. It may be damaged, or not really an image.")
            return

        self.image_path = Path(path)
        w, h = self.original.size
        self.file_label.config(text=f"{self.image_path.name}  ({w} x {h})", fg=TEXT)
        self.save_button.config(state="normal")
        self.update_preview()

    def update_preview(self):
        if self.original is None:
            return
        # Watermarks a small copy for the preview (fast), not the full image.
        small = self.original.copy()
        small.thumbnail(PREVIEW_SIZE)
        preview = add_watermark(small, self.text_var.get())

        self.preview_photo = ImageTk.PhotoImage(preview)
        self.preview.config(image=self.preview_photo, text="", width=preview.width, height=preview.height)

    def save(self):
        if self.original is None:
            return
        suggested = f"{self.image_path.stem}_watermarked{self.image_path.suffix}"
        path = filedialog.asksaveasfilename(
            title="Save watermarked image",
            initialfile=suggested,
            initialdir=self.image_path.parent,
            defaultextension=self.image_path.suffix,
            filetypes=IMAGE_TYPES,
        )
        if not path:
            return
        try:
            # The full-size image gets the watermark here.
            save_image(add_watermark(self.original, self.text_var.get()), path)
        except (OSError, ValueError) as error:
            messagebox.showerror("Couldn't save", str(error))
            return
        messagebox.showinfo("Saved!", f"Saved to:\n{path}")


if __name__ == "__main__":
    root = tk.Tk()
    WatermarkApp(root)
    root.mainloop()
