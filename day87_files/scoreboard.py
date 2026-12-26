from pathlib import Path
from turtle import Turtle

FONT = ("arial", 18, "normal")
# Save next to this file, so it works no matter which folder you run from
HIGH_SCORE_FILE = Path(__file__).resolve().parent / "highestScore.txt"


def load_high_score():
    try:
        return int(HIGH_SCORE_FILE.read_text())
    except (FileNotFoundError, ValueError):
        return 0


class Scoreboard(Turtle):
    def __init__(self, lives):
        super().__init__()
        self.color("white")
        self.penup()
        self.hideturtle()
        self.starting_lives = lives
        self.lives = lives
        self.score = 0
        self.high_score = load_high_score()
        self.goto(x=-580, y=260)
        self.update_score()

    def update_score(self):
        self.clear()
        self.write(f"Score: {self.score}   |   High Score: {self.high_score}"
                   f"   |   Lives: {self.lives}", align="left", font=FONT)

    def increase_score(self):
        self.score += 1
        if self.score > self.high_score:
            self.high_score = self.score
        self.update_score()

    def decrease_lives(self):
        self.lives -= 1
        self.update_score()

    def save_high_score(self):
        HIGH_SCORE_FILE.write_text(str(self.high_score))

    def reset_score(self):
        """Start a new game. (Not named reset: Turtle already has a reset() method.)"""
        self.score = 0
        self.lives = self.starting_lives
        self.update_score()
