from turtle import Turtle
import random

MOVE_DIST = 8
BALL_RADIUS = 10   # turtle's circle is 20 px across


class Ball(Turtle):
    def __init__(self):
        super().__init__()
        self.shape("circle")
        self.color("white")
        self.penup()
        self.x_move_dist = MOVE_DIST
        self.y_move_dist = MOVE_DIST
        self.reset_position()

    def move(self):
        new_y = self.ycor() + self.y_move_dist
        new_x = self.xcor() + self.x_move_dist
        self.goto(x=new_x, y=new_y)

    def bounce(self, x_bounce, y_bounce):
        if x_bounce:
            self.x_move_dist *= -1
        if y_bounce:
            self.y_move_dist *= -1

    def go_left(self):
        self.x_move_dist = -MOVE_DIST

    def go_right(self):
        self.x_move_dist = MOVE_DIST

    def go_up(self):
        self.y_move_dist = MOVE_DIST

    def go_down(self):
        self.y_move_dist = -MOVE_DIST

    def reset_position(self):
        """Put the ball above the paddle, heading up at a random angle.
        (Named reset_position, not reset, because Turtle already has a reset() method.)"""
        self.goto(x=0, y=-240)
        self.go_up()
        self.x_move_dist = random.choice([-MOVE_DIST, MOVE_DIST])
