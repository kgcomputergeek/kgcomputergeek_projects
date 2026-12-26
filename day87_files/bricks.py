from turtle import Turtle
import random

BRICK_WIDTH = 60
BRICK_HEIGHT = 30

# How many hits a brick takes. Repeats make 1-hit bricks the most common.
WEIGHTS = [1, 1, 1, 1, 1, 2, 2, 2, 3, 3, 4]

# Color shows hits left, so you can tell tough bricks apart.
# All of these are bright enough to stand out on the black background.
HIT_COLORS = {
    4: "deep pink",
    3: "tomato",
    2: "sandy brown",
    1: "light sky blue",
}


class Brick(Turtle):
    def __init__(self, x_cor, y_cor):
        super().__init__()
        self.penup()
        self.shape("square")
        # A turtle square is 20 x 20 px, so 1.5 x 3 makes it 30 tall x 60 wide
        self.shapesize(stretch_wid=BRICK_HEIGHT / 20, stretch_len=BRICK_WIDTH / 20)
        self.goto(x=x_cor, y=y_cor)
        self.refill()

    def refill(self):
        """Give the brick a fresh random number of hits (used on restart too)."""
        self.quantity = random.choice(WEIGHTS)
        self.color(HIT_COLORS[self.quantity])
        self.showturtle()

    def hit(self):
        """Take one hit. Returns True if the brick is destroyed."""
        self.quantity -= 1
        if self.quantity == 0:
            self.hideturtle()
            return True
        self.color(HIT_COLORS[self.quantity])
        return False


class Bricks:
    def __init__(self):
        self.y_start = 0
        self.y_end = 240
        self.all_bricks = []   # every brick ever made (reused on restart)
        self.bricks = []       # bricks still standing
        self.create_all_lanes()

    def create_lane(self, y_cor):
        # 19 bricks, 63 px apart, from -567 to 567: evenly centered on x = 0
        for x_cor in range(-567, 568, 63):
            self.all_bricks.append(Brick(x_cor, y_cor))

    def create_all_lanes(self):
        for y_cor in range(self.y_start, self.y_end, 32):
            self.create_lane(y_cor)
        self.bricks = list(self.all_bricks)

    def reset_bricks(self):
        """Bring every brick back for a new game."""
        for brick in self.all_bricks:
            brick.refill()
        self.bricks = list(self.all_bricks)
