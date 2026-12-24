# Day 84 — Tic Tac Toe

A text-based Tic Tac Toe game you play in the terminal.

## Features

- **3 modes:** 2 players, vs. computer (Easy), or vs. computer (Hard)
- **Easy computer** picks random squares
- **Hard computer** uses the **minimax** algorithm: it looks ahead at every possible
  way the game could go, so it never loses. (Tested against all 2,000+ possible
  human strategies with zero losses. The best you can get is a draw!)
- Squares are picked with numbers **1–9**, shown in a guide next to the board
- Rejects bad input in every mode (letters, decimals, negative numbers, `0`, `10`) with
  "Invalid input. Please type a number from 1-9." Taken squares get their own message.
- Keeps score across rounds, with a "play again?" option
- `Ctrl+C` quits cleanly

## Run it

```bash
cd day84_files
python3 tic_tac_toe.py
```

No extra packages needed. It only uses Python's built-in `random` module.

## Sample game (vs. Hard computer)

```
Player X, pick a square (1-9): 3

 O |   | X       1 | 2 | 3
---+---+---     ---+---+---
   | X |         4 | 5 | 6
---+---+---     ---+---+---
   |   |         7 | 8 | 9

Computer (O) picks square 7.

 O |   | X       1 | 2 | 3
---+---+---     ---+---+---
   | X |         4 | 5 | 6
---+---+---     ---+---+---
 O |   |         7 | 8 | 9

Player X, pick a square (1-9): 8
...
Computer (O) picks square 4.

 O |   | X       1 | 2 | 3
---+---+---     ---+---+---
 O | X |         4 | 5 | 6
---+---+---     ---+---+---
 O | X |         7 | 8 | 9

The computer (O) wins! MACHINES RULE!! Better luck next time.
Score -> You (X): 0   Computer (O, Hard): 1   Draws: 0
```

Messages change with the mode. In 2-player mode it's `Player X wins! Congratulations!`.
Against the computer it's "You" vs. "Computer", and a draw on Hard gets a special
shout-out, since a draw is the best anyone can do against it.

## How it works

| Part | What it does |
|---|---|
| Board | A list of 9 squares (`"X"`, `"O"`, or `" "`). Square *n* is `board[n - 1]`. |
| `ask_human_move` | Loops until the input is a number 1–9 for an empty square |
| `get_winner` | Checks the 8 possible lines (3 rows, 3 columns, 2 diagonals) |
| `minimax` | Scores every possible future: win = +, loss = −, draw = 0. Faster wins score higher. |
| `main` | Mode menu, game loop, scoreboard, play again |

## Resources I used

- [UT Austin CS303E — Tic-Tac-Toe project spec](https://www.cs.utexas.edu/~byoung/cs303e/project2-TicTacToe.html)
- [w3resource — Python Tic Tac Toe project](https://www.w3resource.com/projects/python/python-tic-tac-toe-game-project.php)
- [python-online.ch — Tic Tac Toe with GameGrid](https://python-online.ch/en/gamegrid/tictactoe/)
- [WebTigerPython](https://webtigerpython.ethz.ch/)
