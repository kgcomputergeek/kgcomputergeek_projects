# Day 94 — Dino Bot 

A Python bot that plays the **Google Chrome T-Rex game** by looking at its pixels, the way a person would:
it watches the strip of the game in front of the dinosaur, spots cacti and birds, and presses
**Space** to jump or **Down** to duck at the right moment.

- **Selenium** opens Chrome to the game (the same approach as my Day 48 Cookie Clicker bot),
  reads the game's pixels straight from the page, and presses keys inside the browser
- **OpenCV** finds the dino, the ground, and every obstacle in those pixels
- **pygame** shows the bot's "robot vision" live: the dino (blue), what it's about to
  jump over (green), duck under (orange), or ignore (gray), plus speed, jumps, and best time

![The robot vision window (bottom) next to the Chrome game it's playing (top right)](dino%20bot%20robot%20vision%20and%20chrome%20instance%20game%20run.JPG)

*Two windows at once: Chrome (top right) is the real game, opened and controlled by Selenium.
The "robot vision" pygame window (bottom) is the bot's computer vision: the strip in front of the dino,
with a green box on the cactus it's about to jump. This run reached a high score of **17,220**
and played for **916 seconds (over 15 minutes)** without crashing.*

## Run it

```bash
cd day94_files
pip install -r requirements.txt
python3 dino_bot.py
```

Chrome opens to [elgoog.im/t-rex](https://elgoog.im/t-rex/), the game starts by itself, and the bot plays.
After a game over it starts a new game.

| Key (in the bot window) | What it does |
|---|---|
| **P** | Pause / resume |
| **[** and **]** | Jump earlier / later, if it mistimes on your computer |
| **Esc** or **Q** (or close Chrome) | Quit |

No macOS permissions are needed: everything happens inside the Chrome window Selenium controls.

## How the bot sees and decides

| Step | What happens |
|---|---|
| 1. Start | Press Space, then wait for the game's intro (the dino runs from the left edge to its spot) |
| 2. Calibrate | The ground is the row with the most "ink"; the dino is the left-most dino-shaped blob standing on it |
| 3. Measure in dinos | Every distance is measured in **dino heights**, so it works at any size or zoom |
| 4. Watch | ~200 times a second, grab the game's pixels (`canvas.toDataURL`, about 5 ms) |
| 5. Find obstacles | Pixels that stand out from the background → OpenCV `connectedComponentsWithStats` → a box around each cactus or bird |
| 6. Classify | Touching the ground → **jump**. Bird at head height → **duck**. Bird above the dino's head → **ignore** |
| 7. Time it | Measures how fast obstacles move, then jumps when one is **0.16 seconds away**. As the game speeds up, the bot jumps from farther away |
| 8. Only jump from the ground | Checks the pixels for the dino's feet before pressing Space |
| 9. Game over | If nothing on screen changes for 1 second, the game is over: press Space to play again |

## Issues I ran into (and how I fixed them)

The first version captured the screen (`mss`) and pressed keys (`pynput`), like the hackster code.
I tested it on a simulated game first, then on the **real game** in Chrome, which turned up problems the simulation couldn't:

| Issue | Cause | Fix |
|---|---|---|
| **macOS wouldn't grant Screen Recording or Accessibility** (no + button, and the permission prompt never moved forward) | Newer macOS only lists certain apps there | Switched to **Selenium**, like my Day 48 Cookie Clicker bot: it reads the game's pixels from the page and presses keys inside Chrome, so no permissions are needed |
| **The hackster code crashes**: `not enough values to unpack` | `im2, contours, hierarchy = cv2.findContours(...)` is OpenCV 3. OpenCV 4+ returns only 2 values | Use `connectedComponentsWithStats`, which gives each blob's box and size in one step |
| **`cv2.imshow` doesn't work** | My OpenCV (`opencv-python-headless`, from Day 92's artutils) has no windows | Show the bot's vision in a **pygame** window |
| **The bot ducked 194 times for its own nose** | The dino is drawn in pieces that don't quite touch, so only part of it was found, and its head ended up in the "obstacle" area | Dilate the pixels first (like the hackster code) so the pieces join into one dino |
| **The bot thought its own legs were cacti** | Before the game starts, the dino stands at the far left, then runs ~50 px right during the intro | Start the game and wait for the intro *before* finding the dino |
| **It jumped way too early** (thought the game was 4× faster than it was) | The bot checks ~200 times a second but the game only redraws 60. The stopwatch restarted on unchanged pictures, so each move was timed over a few milliseconds | Only time a move when the picture actually changed |
| **It thought the game was over** in quiet stretches | With no cactus on screen only a few pixels change, below my "something moved" threshold | Any change at all means the game is running (its pixels never flicker) |
| **Jumps got cut short** | In the real game, letting go of Space mid-air ends the jump early, and the bot kept tapping Space while a cactus was close | Only press Space when the dino's feet are on the ground (checked in the pixels) |
| **The dino slammed down onto cacti** it had already jumped over | The cactus tail passing underneath looked like a bird, so the bot held Down, which means "drop fast" mid-air | Ignore anything already at the dino, and never start ducking in mid-air |
| **The game paused** when the bot window was clicked | The game pauses when Chrome loses focus | A Chrome DevTools setting makes the page think it always has focus |
| **The ground's bumps** could count as obstacles | Small pebbles and bumps on the ground line | Anything shorter than ¼ of a dino is ignored |

## Resources I used

- Assignment PDF: [elgoog.im/t-rex](https://elgoog.im/t-rex/) (and its `?bot` demo), Pillow, PyAutoGUI
- [YouTube: Python dino game bot](https://www.youtube.com/watch?v=ouyBsqHYBMo)
- [Hackster.io — Python Dino by mustafa74](https://www.hackster.io/mustafa74/python-dino-678885)
  (screen grab → threshold → erode/dilate → contours → press Up when a cactus gets close)
- My Day 48 Cookie Clicker bot (Selenium driving Chrome)
- Libraries: [Selenium](https://www.selenium.dev/documentation/), [OpenCV](https://docs.opencv.org/), [pygame](https://www.pygame.org/docs/)
