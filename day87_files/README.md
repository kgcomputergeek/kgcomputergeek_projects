# Day 87 — Breakout

A Breakout clone built with Python's **Turtle** graphics (same toolkit as my Day 22 Pong).
Bounce the ball off your paddle to smash every brick before you run out of lives.

![Breakout game over screen](gameplay.JPG)

*The game after it has been played: Game Over, with the score, high score, and the bricks left.*


## How to play

| Key | Action |
|---|---|
| **← / →** | Move the paddle (hold to keep moving) |
| **SPACE** | Pause / resume |
| **R** | Play again after the game ends |

- You start with **5 lives**. Missing the ball costs one
- Every hit on a brick is **1 point**. Your best score is saved to `highestScore.txt`
- Some bricks take more than one hit. **Color shows hits left:**

| Color | Hits left |
|---|---|
| Deep pink | 4 |
| Tomato (red-orange) | 3 |
| Sandy brown | 2 |
| Light sky blue | 1 |

- Hit the ball with the **left half** of the paddle to send it left, the **right half** to send it right

## Run it

```bash
cd day87_files
python3 main.py
```

No extra packages needed. Turtle comes with Python.

**macOS + Homebrew Python:** if you get `No module named '_tkinter'`, run
`brew install python-tk@3.12` (Turtle is built on Tkinter).

## How it works

| File | What it does |
|---|---|
| `main.py` | Sets up the window, keys, collision checks, and the game loop |
| `ball.py` | The ball: moves every frame and changes direction on bounces |
| `paddle.py` | The paddle: moves left/right and stops at the walls |
| `bricks.py` | Builds 8 rows of 19 bricks (152 total), each with 1–4 random hits |
| `scoreboard.py` | Score, lives, and saving/loading the high score |
| `ui.py` | Title, pause screen, and win / game-over messages |

The game loop uses `screen.ontimer()` to run one frame every 15 ms (~60 fps).
`screen.tracer(0)` turns off Turtle's automatic drawing, so the whole screen is drawn
once per frame with `screen.update()` and nothing flickers.

## Issues I ran into (and how I fixed them)

I started from the GeeksforGeeks tutorial code, then fixed these problems:

| Issue | Cause | Fix |
|---|---|---|
| **`ImportError: cannot import name 'UI'`** | The code for `ui.py` and `bricks.py` got pasted into each other's files | Swapped the code back into the right files |
| **The ball got stuck in the paddle or walls**, buzzing back and forth | Each frame the ball was still overlapping, so it "bounced" again and flipped back | Only bounce when the ball is moving *toward* the wall/paddle, and set the new direction directly instead of flipping it |
| **The ball sometimes went straight through bricks** | When it hit two bricks in one frame, it bounced twice, which canceled out. The tutorial also removed bricks from the list *while looping over it*, which skips items | Handle one brick per frame. Detect which side was hit by checking where the ball overlaps the brick the least |
| **The paddle could slide off-screen** | No limit on how far it moved | `max()` / `min()` keep it inside the walls |
| **The paddle was slow, and holding an arrow key did nothing**: you had to tap it repeatedly | `onkey` only fires when the key is released, and each tap moved the paddle a fixed jump | Track whether each arrow key is held (`onkeypress` / `onkeyrelease`). While it's held, the game loop moves the paddle 15 px every frame (~1000 px per second) |
| **The game was off-center**: shifted right and down, with the right side cut off | `screen.setup()` sizes the *window*, but Turtle's drawing canvas stays at its default 400 × 300, so `(0, 0)` wasn't in the middle | Added `screen.screensize(1200, 600)` so the canvas matches the window. Also spaced the bricks evenly from -567 to 567 |
| **Pause froze the window and flashed colors** | The paused loop called `time.sleep()` over and over, which blocks the window | Switched from a `while` loop with `sleep` to `screen.ontimer()`, and show a "PAUSED" message instead |
| **No way to play again**: the game ended and the window just sat there | The loop `break`s at the end | Press **R** to reset the bricks, score, and lives |
| **A new high score file started at 1, not 0** | `open(...).write("0")` returns the number of characters written (1), not the score | Read and write the file with a separate `load_high_score()` and `save_high_score()` |
| **The high score was saved in whatever folder I ran the game from** | A plain filename is relative to the terminal's current folder | Save next to the code using `Path(__file__)` |
| **Score text had a big gap in it** | A `\` line break inside an f-string kept the next line's indentation spaces | Split it into two f-strings instead |
| **Hard-to-see text and bricks** | The tutorial's random colors included `purple` and `royal blue`, too dark on black | Removed them. Every text color has at least 4.5:1 contrast on black (WCAG AA) |
| **Methods named `reset()` replaced Turtle's own `reset()`** | `Ball` and `Scoreboard` are Turtles, and Turtle already has a `reset()` | Renamed them to `reset_position()` and `reset_score()` |

## Resources I used

- [GeeksforGeeks — Create a Breakout game using Python](https://www.geeksforgeeks.org/python/create-breakout-game-using-python/) (starting code)
- [101 Computing — Breakout tutorial using Pygame](https://www.101computing.net/breakout-tutorial-using-pygame-getting-started/)
- [YouTube: Breakout game in Python](https://www.youtube.com/watch?v=VHOX7q234r0)
- [kumaylm/BreakoutGame on GitHub](https://github.com/kumaylm/BreakoutGame)
- [Python Turtle vs Pygame](https://www.facebook.com/fb-answers/python-turtle-vs-pygame/)
- [Pygame docs](https://www.pygame.org/docs/)
- [Wikipedia](https://en.wikipedia.org/wiki/Breakout_(video_game)   )