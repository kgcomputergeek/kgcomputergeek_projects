# Day 95 — Lipstick Invaders 💄👽

My take on the classic arcade shooter, built with **pygame** and my own art and sounds:
a rocket that fires **lipstick** at a formation of winking green aliens, who say **"ugh!"** when they're hit.

<img src="game%20in%20progress.JPG" alt="Late in a wave: a few aliens left, crumbling barriers, the scoreboard bar on top and the key directions along the bottom" width="420"> <img src="game%20over.JPG" alt="Game over screen: score 930 and the Top Scores board with KAG in first place" width="380">

*Left: down to the last few aliens, with the barriers chewed up and one life left.
Right: game over at 930 points, signed "KAG" at #1 on the Top 5.*

## How to play

```bash
cd day95_files
pip install -r requirements.txt
python3 lipstick_invaders.py
```

| Key | What it does |
|---|---|
| **← →** (or **A / D**) | Move the rocket |
| **Space** | Shoot lipstick (hold it to keep shooting) |
| **P** | Pause |
| **Enter** | Start / play again |
| **Esc** | Quit |

The directions are on screen too: the start screen has a **How to play** guide and a **points table**,
and a bar of little keyboard keys along the bottom reminds you of the controls while you play.

## The scoreboard

- The **top bar** shows your score, the high score, the level, and your lives as little rockets
- Get a **top-5 score** and you sign the scoreboard with your **initials**, arcade-style
  ("NEW HIGH SCORE!" for #1, "YOU MADE THE TOP 5!" otherwise)
- The **Top 5** (name, score, and level reached) shows on the start screen and the game-over screen,
  with your new score highlighted in pink
- Scores are saved in `scores.json`, so they're still there next time you play

## The rules

- **45 aliens** in 5 rows march side to side. Each time they reach an edge, they **step down closer** to you
- The fewer aliens are left, the **faster** they march (the last one really moves!)
- Aliens **shoot back**. You have **3 lives**
- **4 barriers** protect you, but they crumble a little with every hit, from either side
- Your **lipstick and an alien shot cancel out** if they collide
- One lipstick on screen at a time, so make it count
- Points: **30** for the top row, **20** for the middle rows, **10** for the bottom rows
- Every 14–24 seconds a **glowing alien head** flies across the top: hit it for a bonus of **50 to 300**
- Clear the wave and the next level starts a little lower and faster
- If the aliens reach your rocket, it's **game over**

## Sounds

| When | Sound |
|---|---|
| You shoot | `gunshot_firing.mp3` |
| An alien is hit | `valley_girl_ugh.mp3` ("ugh!") |
| You lose a life | `no_sound.mp3` |
| Game over | `dragon_explosion.mp3` |

## Issues I ran into (and how I fixed them)

| Issue | Cause | Fix |
|---|---|---|
| **The starting code wouldn't run**: `SyntaxError` | `'data/dragon_explosion.mp3)` is missing its closing quote | Fixed the string |
| **It would crash on start** | It loads `data/background.wav`, which isn't in my `data` folder | No background music; sounds only for game events |
| **`bullet_state is "rest"`** warns (and can be wrong) | `is` checks if two things are the *same object*, not *equal* | One lipstick at a time is handled by a sprite group: shoot only if it's empty |
| **My images are huge** (the alien is 1413 × 1920 px, one PNG is 14 MB) | They're high-resolution downloads | Shrink each one when the game loads (`smoothscale`). I saved a 128 px copy of the alien head for the bonus ship |
| **Hits felt unfair** | The starting code checks the distance between top-left corners (`distance <= 50`) | Pixel-perfect collisions with `pygame.mask`: a hit only counts if the actual shapes touch |
| **Speed depended on the computer** | Things moved a fixed amount per frame, so faster computers ran a faster game | Movement is in pixels per *second*, multiplied by the time since the last frame |
| **Movement stopped if you let go of one arrow while holding the other** | Any key release set the speed to 0 | Read which keys are held each frame (`pygame.key.get_pressed()`) |
| **Aliens respawned at random spots when hit** | That's how the starting code kept the game going | A real formation that marches, steps down, speeds up, and comes back as a new level when cleared |
| **"GAME OVER" kept drawing for only one frame** and the aliens disappeared | The starting code moved aliens off screen to y = 2000 | A proper game-over screen with Play again (Enter) |
| **Text over the aliens was hard to read** | GAME OVER was drawn right on top of the formation | Darken the screen behind the PAUSED and GAME OVER text |
| **The game crashed if the last alien died at the wrong moment** (found by my tests) | The formation tried to find its left edge with no aliens left | Skip moving when the formation is empty |
| **Arrow symbols (← →) showed up as empty boxes** in the on-screen directions | pygame's built-in font has no arrow characters | Draw little keyboard keys with triangles for the arrows |
| **Quitting while typing your initials would lose the score** | The score is only saved when you press Enter | Esc / closing the window saves it as "???" first |
| **A damaged `scores.json` could crash the game** | Reading it expects a list of scores | If it can't be read, start with an empty scoreboard |

## How I tested it

25 automated checks run the game without a window:
- movement speed and screen edges
- one shot at a time
- a hit removes the alien, adds points, and plays "ugh"
- barriers crumble
- losing a life plays "no" and pauses briefly
- the formation speeds up as it thins
- clearing a wave starts level 2
- aliens reaching the rocket ends the game
- the scoreboard: initials (letters only, max 3), only top-5 scores qualify, a new score slots into the right place, a damaged file doesn't crash, quitting mid-typing still saves
- the bonus ship's points
- a random 24-second game, which ran at 5,000+ frames per second

## Resources I used

- Assignment PDF: [elgoog.im/space-invaders](https://elgoog.im/space-invaders/)
- [GeeksforGeeks — Building Space Invaders using PyGame](https://www.geeksforgeeks.org/python/building-space-invaders-using-pygame-python/) (starting code, which I changed to use my own files)
- [Spyder-0/Space-Invaders-with-Python](https://github.com/Spyder-0/Space-Invaders-with-Python) (GitHub)
- [YouTube: Space Invaders in Python](https://www.youtube.com/watch?v=f4coFYbYQzw)
- [YouTube: Python game bot](https://www.youtube.com/watch?v=ouyBsqHYBMo)
- Images and sounds I collected for the game, in [`data/`](data/)
