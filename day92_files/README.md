# Day 92 — Image Color Palette Generator 🎨

A Tkinter desktop app that finds the **10 most common colors** in any image, shows them as
swatches with their HEX codes and how much of the image each one covers, and lets you
**click a color to copy its HEX code**, like [Flat UI Colors](https://flatuicolors.com/palette/defo).

![The palette generator showing the warm browns and deep blacks of a sunlit portrait](color-palette-screenshot-img.JPG)

*A sunlit portrait: 59.6% near-black shadow, then golden light and warm browns.
(This screenshot is from before the "only 9 colors" fix in the issues table below. It now finds all 10.)*

## How to use it

1. **Open image…**: choose a JPG, PNG, WebP, GIF, BMP, or TIFF under **20 MB**
2. The palette appears below the preview: each swatch shows its **HEX code** and **% of the image**
3. **Click a swatch** to copy its HEX code (or **Copy all HEX codes** for the whole list)
4. Settings on the right:
   - **Colors**: 5, 8, or 10
   - **Sort**: Most common · Light → dark · Similar together
   - **Show complementary colors**: adds a second row with each color's opposite on the color wheel
5. **Save palette image…** saves a PNG of your image with the palette bar underneath
6. **Open another image…** or **Quit**

## How it finds the colors

| Step | What happens | Where it comes from |
|---|---|---|
| 1. Shrink | Works on a 200×200 copy: thousands of times fewer pixels, same colors | KMeans palette code (Generative Labs) |
| 2. Skip see-through pixels | A logo's transparent background doesn't count as "black" | my addition |
| 3. Group | KMeans clusters similar pixels into color families | `artutils.clustering.fit_kmeans` |
| 4. Count | Pixels in each family ÷ all pixels = how common that color is | my addition |
| 5. Merge twins | Families that look the same to your eye (LAB distance < 10) are combined | `artutils` `hex_to_lab` + `delta_e` |
| 6. Sort | By share, by brightness, or similar colors side by side | brightness formula from the KMeans code; `artutils` `sort_palette_by_closeness` |
| 7. Opposites | Rotates each color's hue halfway around the color wheel | `artutils` `generate_opposite_palette` |

**LAB color?** RGB numbers don't match how eyes see color: two reds can be far apart in RGB
but look identical. LAB space is built so that distance = how different colors *look*,
which is why artutils uses it to spot duplicates.

## Run it

```bash
cd day92_files
pip install -r requirements.txt
python3 color_palette.py
```

The very first run can take ~25 seconds to start: artutils imports matplotlib, which builds
a font cache once. After that it starts in about a second.

## Issues I ran into (and how I fixed them)

| Issue | Cause | Fix |
|---|---|---|
| **The palette had near-duplicate colors** (two almost identical blues) | KMeans sometimes splits one big color area into two shades | Find 6 extra families, then merge ones that look the same in LAB space and add their pixel counts together |
| **A 3-color image gave 7 fake "extra" colors** when asking for 10 (repeats of red covering 0% of the image, plus a `ConvergenceWarning`) | You can't make 10 groups out of 3 distinct colors | Use at most as many groups as the image has distinct colors, and say "this image only has 3 distinct colors" |
| **My portrait photo only got 9 of 10 colors**, and the message wrongly said the image "only has 9 distinct colors" | It has lots of similar browns and blacks, so 16 color families merged down to 9 look-alike-free colors | If merging leaves too few, search again with more families (16 → 22 → 34 …). The message now says "clearly different colors" and only shows when an image really is that simple |
| **Transparent PNGs showed black as a top color** | See-through pixels are stored as (0, 0, 0) | Only count pixels that are at least half visible |
| **Some artutils functions don't work** | `gmm_means_to_hex` uses a variable that doesn't exist, and its image loader can't read GIFs or rotate phone photos | Only use the working parts (KMeans, LAB distance, sorting, opposites) and open images with Pillow like on Day 85 |
| **The window froze while finding colors** | KMeans runs on the same thread that draws the window | Run it in a background thread and pass the result back through a queue. Results from an older image are ignored if you switched quickly |
| **HEX text was hard to read on some swatches** | White text disappears on yellow, black text on navy | Each swatch picks black or white, whichever has higher contrast. Always at least 4.58:1 (WCAG AA) |
| **Mac ignores button colors** (same as Days 85, 86, 91) | macOS draws `tk.Button` its own way | Buttons are styled `Label`s that also work with Tab + Return/Space |

## Resources I used

- [Flat UI Colors — Defo palette](https://flatuicolors.com/palette/defo) (from the assignment: swatches + click to copy)
- [Cool PHP Tools — Image Color Extract](http://www.coolphptools.com/color_extract#demo) (from the assignment: top colors + percentages)
- [Generative Labs — Color Palette from an Image in Python](https://www.generativelabs.com/insights/color-palette-from-image-python) (KMeans palette code: downsample, cluster, sort light to dark, swatch bar)
- [artutils on PyPI](https://pypi.org/project/artutils/) (KMeans helper, LAB color distance, sorting by similarity, opposite colors)
- My Day 85 Image Watermarker (upload checks, preview, Pillow image loading)
