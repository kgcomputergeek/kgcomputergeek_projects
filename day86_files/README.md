# Day 86 — Typing Speed Test

A Tkinter desktop app that measures how fast you type, in **words per minute (WPM)**.

<!-- Screenshot: add one here, e.g. ![App screenshot](screenshot.png) -->

## How to play

1. Random common words appear in the box (a new mix every round)
2. Start typing. The **60-second timer starts on your first keypress**
3. Press **SPACE** after each word
4. When time runs out, you get your WPM and accuracy. Press **Restart** to go again

## Features

| Feature | Details |
|---|---|
| Color feedback | Each word turns **green** (correct) or **red** (wrong) after you press space. The current word is highlighted yellow |
| Instant typo warning | Your typing turns red the moment it stops matching the current word |
| Live stats | WPM and accuracy update as you type. WPM appears after 5 seconds, since earlier numbers swing wildly |
| High score | Your best WPM is saved to `high_score.txt` and shown in the corner |
| Timer warning | The countdown turns red in the last 10 seconds |
| Readable everywhere | Every color is set explicitly, so it looks the same in macOS Light and Dark Mode. All text passes WCAG AA contrast (4.5:1 or higher) |

## Scoring

- **WPM** = correctly typed words ÷ minutes
- **Accuracy** = correct words ÷ all words typed × 100
- For reference: the average typing speed is about **40 WPM**, and with practice you can reach 100+

## Run it

```bash
cd day86_files
python3 typing_speed_test.py
```

No extra packages needed. It only uses Python's built-in `tkinter` and `random`.

**macOS + Homebrew Python:** if you get `No module named '_tkinter'`, run
`brew install python-tk@3.12` (match your Python version).

## How it works

| Part | What it does |
|---|---|
| `WORD_BANK` | ~200 common English words. Each test picks 150 at random |
| `calculate_results` | The WPM and accuracy math (kept separate from the window code) |
| `reset` | Loads new words and remembers each word's position in the text box, so it can be colored later |
| `on_space` | Checks the typed word, colors it, updates the stats, moves to the next word |
| `tick` | Counts down once a second using `window.after()`. (`time.sleep()` would freeze the window) |
| `finish` | Stops the test, shows results, saves a new high score |

## Issues I ran into (and how I fixed them)

| Issue | Cause | Fix |
|---|---|---|
| **Text was almost invisible**: white words on a light gray box, and a black timer on a dark background | My Mac is in **Dark Mode**. I'd only set *some* colors, so Tkinter filled in the rest with Dark Mode's defaults (white text, dark window), clashing with the colors I did set | Set **every** widget's background *and* text color explicitly, as named constants (`BG`, `TEXT`, `GREEN`, `RED`, ...). Checked every pair with the WCAG contrast formula: all pass AA (4.5:1+), from 5.6:1 for green to 16.5:1 for main text |
| **Live WPM was wildly wrong at the start**, e.g. "120 WPM" after 3 quick words | WPM = words ÷ minutes, and 1 second is a tiny number of minutes, so early results explode | Show `WPM: --` for the first 5 seconds, then real numbers |
| **`No module named '_tkinter'`**: the app wouldn't open at all | Homebrew's Python ships *without* Tkinter. It's a separate package | `brew install python-tk@3.12` |
| High-score message left out accuracy | Two different message formats | One message (`You typed X WPM with Y% accuracy`), with "New high score! 🎉" added in front when you beat your best |

## Resources I used

- [YouTube: Typing speed test in Python (1)](https://www.youtube.com/watch?v=0KARw6R2Jlk)
- [YouTube: Typing speed test in Python (2)](https://www.youtube.com/watch?v=e2TF8upUjPg)
- [GeeksforGeeks — How to test typing speed using Python](https://www.geeksforgeeks.org/python/how-to-test-typing-speed-using-python/)
