# Day 90 — Disappearing Text 🔥

A Tkinter writing app for beating writer's block: **keep typing, or lose everything.**
If you stop for 5 seconds, every letter glows orange and crumbles into ash and embers.
Write until the session timer runs out and your words are safe to save.

![Words crumbling into ash and embers](words%20fading%20to%20ash.JPG)

*Mid-burn: the words have just crumbled, and the ash and embers are drifting away.*

## How to use it

1. Pick a goal: **1, 3, 5, or 10 minutes**
2. Start typing. The timer starts on your first keystroke
3. Don't stop!
   - After **2 seconds** idle: the bar turns orange, your words start to fade, and a countdown appears
   - After **5 seconds** idle: 🔥 your words burn to ash
4. Reach the goal and you've won. **Save my writing** unlocks so you can save it as a `.txt` file

## The ash animation

| Step | What happens |
|---|---|
| 1. Copy | Every visible letter is copied onto a `Canvas` at the exact spot it sat in the text box (`Text.bbox()` gives each letter's position) |
| 2. Swap | The text box is cleared and the canvas is raised on top. Both widgets share the same grid cell |
| 3. Burn | Letters burn from the **bottom of the page up**, with a little randomness so it flickers. Each one glows orange for 0.15 s |
| 4. Crumble | Each letter turns into ash particles: mostly gray, sometimes an orange ember |
| 5. Drift | Particles float upward with a sine-wave sway, fading into the background over 1–2 seconds |

The particle colors, weights, and sway come from a Tkinter `AshAnimation` snippet I found online.
Tkinter has no transparency, so "fading" means blending each color toward the background (`blend()`).

## Run it

```bash
cd day90_files
python3 disappearing_text.py
```

No extra packages: only Python's built-in `tkinter`.

**macOS + Homebrew Python:** if you get `No module named '_tkinter'`, run
`brew install python-tk@3.12`.

## Settings

All at the top of `disappearing_text.py`:

| Setting | Default | Meaning |
|---|---|---|
| `IDLE_LIMIT` | 5 | Seconds without typing before it burns |
| `WARN_AFTER` | 2 | Seconds before the warning fade starts |
| `GOAL_CHOICES` | 1, 3, 5, 10 | Session lengths (minutes) |
| `MAX_PARTICLES` | 600 | Cap so long texts still animate smoothly |

## Issues I ran into (and how I fixed them)

| Issue | Cause | Fix |
|---|---|---|
| **Crash when the burning started** (`wrong # args: should be ".!canvas raise tagOrId"`) | On a `Canvas`, `.lift()` means "raise a *drawing on* the canvas", not the canvas widget itself | Call Tkinter's widget version directly: `tk.Misc.tkraise(widget)` |
| **Long texts made the animation stutter** (a frame took 67 ms, over the 33 ms budget) | Hundreds of particles were each recolored on every frame | Particles fade in 8 steps and only get recolored when the step changes. Long texts also get fewer particles per letter (max 600). A frame now takes ~1.5 ms |
| **Pressing Shift or an arrow key counted as typing** | Every key press reset the idle timer | Only real typing counts: keys that produce a character, plus Backspace, Delete, Return, Tab |
| **Can't put the ash on top of the text box** | Tkinter widgets can't be see-through | Copy each letter onto a canvas at its exact position, then swap the canvas in front |
| **Custom button colors don't work on Mac** (so the dark theme's buttons could clash, like the Dark Mode problems on Days 85/86) | macOS ignores background colors on `tk.Button` | Use `Label`s styled as buttons (`make_button`), which also work with Tab + Return/Space. Every color passes WCAG AA (5.8:1 to 16.1:1) |

The fading text during the warning is meant to be hard to read. That's the "hurry up!" signal,
and full contrast comes back as soon as you type.

## Resources I used

- [Squibler — The Most Dangerous Writing App](https://www.squibler.io/dangerous-writing-prompt-app) (from the assignment)
- [Salman Adnan — Disappearing Text App](https://salmanadnan.com/projects/disappearing-text-app.html) (ash + embers idea)
- A Tkinter `AshAnimation` snippet I found online (particle colors, sine-wave sway, `after()` loop)
