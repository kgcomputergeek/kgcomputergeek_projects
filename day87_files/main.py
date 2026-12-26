"""

day 87 - breakout game


sources: https://www.facebook.com/fb-answers/python-turtle-vs-pygame/

https://www.geeksforgeeks.org/python/create-breakout-game-using-python/

https://www.101computing.net/breakout-tutorial-using-pygame-getting-started/
https://github.com/kumaylm/BreakoutGame

https://www.youtube.com/watch?v=VHOX7q234r0

https://www.pygame.org/docs/
"""

import turtle as tr
from paddle import Paddle, PADDLE_WIDTH, PADDLE_Y
from ball import Ball, BALL_RADIUS
from scoreboard import Scoreboard
from ui import UI
from bricks import Bricks, BRICK_WIDTH, BRICK_HEIGHT

FRAME_MS = 15        # one frame every 15 milliseconds (~60 frames a second)
LIVES = 5

screen = tr.Screen()
screen.setup(width=1200, height=600)
# Make the drawing area match the window. Without this, Turtle's default
# 400 x 300 canvas leaves (0, 0) off-center, pushing the game right and down.
screen.screensize(1200, 600)
screen.bgcolor("black")
screen.title("Breakout")
screen.tracer(0)     # draw only when we call screen.update() (no flicker)

ui = UI()
score = Scoreboard(lives=LIVES)
paddle = Paddle()
bricks = Bricks()
ball = Ball()

game_paused = False
playing_game = True


def pause_game():
    global game_paused
    if not playing_game:
        return
    game_paused = not game_paused
    if game_paused:
        ui.paused()
    else:
        ui.header()
    screen.update()


def restart_game():
    global playing_game, game_paused
    if playing_game:
        return           # R only works after the game ends
    bricks.reset_bricks()
    score.reset_score()
    ball.reset_position()
    ui.change_color()
    game_paused = False
    playing_game = True


def end_game(win):
    global playing_game
    playing_game = False
    score.save_high_score()
    ui.game_over(win=win)


# Remember which arrow keys are held down. The game loop moves the paddle
# every frame while a key is held, so it's smooth and fast (no waiting
# for the keyboard's key-repeat delay).
keys_held = {"Left": False, "Right": False}


def hold(key, is_down):
    keys_held[key] = is_down


screen.listen()
screen.onkeypress(lambda: hold("Left", True), "Left")
screen.onkeyrelease(lambda: hold("Left", False), "Left")
screen.onkeypress(lambda: hold("Right", True), "Right")
screen.onkeyrelease(lambda: hold("Right", False), "Right")
screen.onkey(pause_game, "space")
screen.onkey(restart_game, "r")


def check_collision_with_walls():
    # Left / right walls. Checking the direction too stops the ball
    # from getting stuck "inside" a wall and bouncing back and forth.
    if ball.xcor() < -590 and ball.x_move_dist < 0:
        ball.go_right()
    elif ball.xcor() > 580 and ball.x_move_dist > 0:
        ball.go_left()

    # Top wall
    if ball.ycor() > 280 and ball.y_move_dist > 0:
        ball.go_down()

    # Bottom: the player missed the ball, so they lose a life
    if ball.ycor() < -300:
        ball.reset_position()
        score.decrease_lives()
        if score.lives == 0:
            end_game(win=False)
        else:
            ui.change_color()


def check_collision_with_paddle():
    # Only when the ball is falling, so it can't bounce twice on one hit
    if ball.y_move_dist > 0:
        return

    paddle_top = PADDLE_Y + 10
    distance_from_center = ball.xcor() - paddle.xcor()

    if (paddle_top - 20 < ball.ycor() - BALL_RADIUS <= paddle_top
            and abs(distance_from_center) < PADDLE_WIDTH / 2 + BALL_RADIUS):
        ball.go_up()
        # Same idea as the tutorial: hit the left half and it goes left,
        # hit the right half and it goes right
        if distance_from_center < 0:
            ball.go_left()
        elif distance_from_center > 0:
            ball.go_right()


def check_collision_with_bricks():
    for brick in bricks.bricks:
        dx = ball.xcor() - brick.xcor()
        dy = ball.ycor() - brick.ycor()
        reach_x = BRICK_WIDTH / 2 + BALL_RADIUS
        reach_y = BRICK_HEIGHT / 2 + BALL_RADIUS

        if abs(dx) < reach_x and abs(dy) < reach_y:
            # Whichever side overlaps LESS is the side the ball came through
            if reach_x - abs(dx) < reach_y - abs(dy):
                ball.go_right() if dx > 0 else ball.go_left()   # hit a side
            else:
                ball.go_up() if dy > 0 else ball.go_down()      # hit top/bottom

            score.increase_score()
            if brick.hit():
                bricks.bricks.remove(brick)
            return   # one brick per frame (also safe after removing from the list)


def game_loop():
    if playing_game and not game_paused:
        if keys_held["Left"]:
            paddle.move_left()
        if keys_held["Right"]:
            paddle.move_right()
        ball.move()
        check_collision_with_walls()
        check_collision_with_paddle()
        check_collision_with_bricks()

        if playing_game and len(bricks.bricks) == 0:
            end_game(win=True)

    screen.update()
    # Schedule the next frame. Unlike a while loop + time.sleep(),
    # this keeps the window responsive to key presses.
    screen.ontimer(game_loop, FRAME_MS)


game_loop()
tr.mainloop()
