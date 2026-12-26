from turtle import Turtle

MOVE_DIST = 15   # pixels per frame while an arrow key is held (~1000 px/second)
PADDLE_WIDTH = 200
PADDLE_Y = -280
EDGE = 600 - PADDLE_WIDTH / 2   # farthest the paddle's center can go


class Paddle(Turtle):
    def __init__(self):
        super().__init__()
        self.color("steel blue")
        self.shape("square")
        self.penup()
        self.shapesize(stretch_wid=1, stretch_len=PADDLE_WIDTH / 20)
        self.goto(x=0, y=PADDLE_Y)

    def move_left(self):
        # max() stops the paddle at the left wall instead of sliding off-screen
        self.setx(max(self.xcor() - MOVE_DIST, -EDGE))

    def move_right(self):
        self.setx(min(self.xcor() + MOVE_DIST, EDGE))
