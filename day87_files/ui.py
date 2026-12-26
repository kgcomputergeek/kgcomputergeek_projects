from turtle import Turtle
import random

FONT = ("Courier", 52, "normal")
SMALL_FONT = ("Calibri", 16, "normal")
ALIGNMENT = "center"

# Every color here has at least 4.5:1 contrast on black (WCAG AA for text).
# (The tutorial's "purple" and "royal blue" were too dark, so they're out.)
COLOR_LIST = ["light blue", "light steel blue", "steel blue",
              "light cyan", "light sky blue", "violet", "salmon",
              "tomato", "sandy brown", "deep pink",
              "medium sea green", "khaki"]
TEXT_COLOR = "white"


class UI(Turtle):
    def __init__(self):
        super().__init__()
        self.hideturtle()
        self.penup()
        self.color(random.choice(COLOR_LIST))
        self.header()

    def header(self):
        self.clear()
        self.goto(x=0, y=-150)
        self.write("Breakout", align=ALIGNMENT, font=FONT)
        self.goto(x=0, y=-180)
        self.write("← → to move   |   SPACE to pause or resume",
                   align=ALIGNMENT, font=SMALL_FONT)

    def change_color(self):
        """Flash a new title color (used when you lose a life)."""
        self.color(random.choice(COLOR_LIST))
        self.header()

    def paused(self):
        self.clear()
        self.goto(x=0, y=-150)
        self.write("PAUSED", align=ALIGNMENT, font=FONT)
        self.goto(x=0, y=-180)
        self.write("Press SPACE to resume", align=ALIGNMENT, font=SMALL_FONT)

    def game_over(self, win):
        self.clear()
        self.goto(x=0, y=-150)
        if win:
            self.write("You Cleared the Game!", align=ALIGNMENT, font=FONT)
        else:
            self.write("Game Over", align=ALIGNMENT, font=FONT)
        self.goto(x=0, y=-180)
        self.write("Press R to play again", align=ALIGNMENT, font=SMALL_FONT)
