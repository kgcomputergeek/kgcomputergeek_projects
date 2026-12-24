# Day 85 — Image Watermarking App

A Tkinter desktop app that adds a text watermark to any image.

1. **Open Image...** and choose a JPG, PNG, WebP, GIF, BMP, or TIFF **under 20 MB**
2. Type your watermark text. The preview updates as you type
3. **Save Watermarked Image...** saves a full-size copy (the original is never changed)

The text goes in the bottom-right corner in semi-transparent white with a dark outline,
so it shows up on both light and dark photos. It scales with the image size.

<!-- Screenshot: add one here, e.g. ![App screenshot](screenshot.png) -->

## Run it

```bash
pip install Pillow
cd day85_files
python3 image_watermarking.py
```

**macOS + Homebrew Python:** if you get `No module named '_tkinter'`, install Tkinter
support with `brew install python-tk@3.12` (match your Python version).

## How it works

| Part | What it does |
|---|---|
| `open_image` | Checks file type and size, then opens the image (or shows a message saying what's wrong) |
| `add_watermark(image, text)` | Draws the text on a transparent layer, then lays it over the photo with `Image.alpha_composite` |
| `get_font` | Picks the first installed system font from `FONT_CHOICES` |
| `save_image` | Saves the result. JPEGs can't store transparency, so they're converted to RGB first |
| `WatermarkApp` | The Tkinter window: open/save dialogs, text box, live preview |
| Preview | Watermarks a small copy for speed. The full-size image is only processed on save |
| `ImageOps.exif_transpose` | Keeps phone photos from showing up sideways |
| Colors | Set explicitly on every widget, so the app looks the same in macOS Light and Dark Mode (WCAG AA contrast) |

## Supported files

| | |
|---|---|
| **File types** | JPG / JPEG, PNG, WebP, GIF, BMP, TIFF |
| **Max file size** | **20 MB** |

The app shows these rules under the Open button (*"Choose a JPG, PNG, WebP, GIF, BMP, or
TIFF image under 20 MB."*), and the Open dialog only lists those file types.

**Why 20 MB?** Most phone and camera photos are 2–12 MB, but newer 48-megapixel phone
photos can go over 10 MB. 20 MB allows everyday photos while blocking giant files.
To change it, edit `MAX_FILE_MB = 20` near the top of `image_watermarking.py`.
The supported types are listed right below it in `SUPPORTED_EXTENSIONS`.

The file type and size are checked **before** the image is opened, so oversized files are
turned away instantly instead of being loaded into memory first.

### Messages

| If you choose... | Message |
|---|---|
| A supported image under 20 MB | Opens with a live preview |
| A file over 20 MB | **File too large:** "That image is 21.0 MB. Please keep it under 20 MB." |
| An unsupported type (e.g. HEIC, PDF) | **File type not supported:** "Please choose a JPG, PNG, WebP, GIF, BMP, or TIFF image. (iPhone HEIC photos: export them as JPG first.)" |
| A damaged or fake image (e.g. a text file renamed `.jpg`) | **Can't open file:** "That file couldn't be read. It may be damaged, or not really an image." |
| Over ~179 megapixels (e.g. 15000 × 12000) | **Image too large:** Pillow's built-in safety limit to protect your computer's memory |

## Other limits

| Case | What happens |
|---|---|
| Tiny images or long text | The text shrinks to fit within 90% of the image width |
| Special characters (—, é, ñ) | Uses a system font (Arial / Arial Unicode / DejaVu) so they display correctly. Falls back to Pillow's basic font if none is installed |
| Saving WebP over 16,383 px or JPEG over 65,500 px wide/tall | Those formats' own limits. Shows a "Couldn't save" message, so save as PNG instead |
| Animated GIFs | Only the first frame is kept |

## Issues I ran into (and how I fixed them)

| Issue | Cause | Fix |
|---|---|---|
| **`No module named '_tkinter'`**: the window wouldn't open | Homebrew's Python ships *without* Tkinter. It's a separate package | `brew install python-tk@3.12` |
| **Huge images silently failed to open** | Pillow refuses images over ~179 megapixels (a memory-safety limit) and raises an error my code wasn't catching | Catch `Image.DecompressionBombError` and show an "Image too large" message |
| **No guidance on what files were allowed** | The app accepted anything and only failed after trying to open it | Added a hint under the Open button, a **20 MB** limit, and a supported-types list. Both are checked *before* opening, with clear messages |
| **Long watermark text got cut off** on the left edge (also tiny images) | Font size was based only on image width, not on how long the text is | Measure the text. If it's wider than 90% of the image, shrink the font to fit |
| **Em dashes and accents (— é ñ) showed as □ boxes** | Pillow's built-in font only has basic characters | Use a real system font (Arial Unicode / Arial / DejaVu), falling back to the built-in one |
| **Hard-to-read text in macOS Dark Mode** | Only some colors were set, so Tkinter filled in the rest with Dark Mode's white text | Set every widget's colors explicitly. All pass WCAG AA contrast |
| **An API key was written in the code** (from a Tinify compression idea) | Pasted in while researching | Removed before the first commit. Tinify wasn't needed for a text-only watermark |

## Resources I used

- [YouTube: watermarking images with Python](https://www.youtube.com/watch?v=uxomwXLorzg)
- [The Coding Couple — Watermark images with Python Pillow](https://www.thecodingcouple.com/watermark-images-python-pillow-pil/)
