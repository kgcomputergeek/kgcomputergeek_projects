"""
Day 94: Automate the Google Dinosaur Game
-----------------------------------------
A bot that plays the Chrome T-Rex game by looking at its pixels:
it grabs the strip of the game in front of the dinosaur, finds cacti and
birds with OpenCV, and presses Space (jump) or Down (duck) at the right moment.
A pygame window shows what the bot "sees" while it plays.

Selenium opens Chrome and plays the game at https://elgoog.im/t-rex/.
It reads the game's pixels straight from the page and presses keys inside
the browser, so macOS doesn't need Screen Recording or Accessibility permission.

How to run:
    pip install -r requirements.txt
    python3 dino_bot.py

Sources I used:
https://www.youtube.com/watch?v=ouyBsqHYBMo
https://www.hackster.io/mustafa74/python-dino-678885
    (screen grab -> threshold -> erode/dilate -> contours -> press Up when a cactus is close)
"""

import base64
import time

import cv2
import numpy as np
import pygame
from selenium import webdriver
from selenium.common.exceptions import WebDriverException

# ---------------------------------------------------------------- settings --
# Most distances are measured in "dino heights" (dh), so the bot works at any
# browser zoom level or screen resolution.

LEAD_TIME = 0.16          # seconds before an obstacle reaches the dino to jump ([ and ] change it)
DUCK_LEAD = 0.22          # seconds before a bird arrives to start ducking
FAST_DROP = True          # tap Down after clearing a cactus, to land sooner
AUTO_RESTART = True       # start a new game after a game over
START_SPEED = 7.5         # the game's starting speed, in dino heights per second
INK_DIFF = 50             # how different from the background a pixel must be to count
LOOK_AHEAD = 14           # how far ahead of the dino to look (dino heights)
LOOK_UP = 1.3             # how high above the ground to look (birds higher than this are ignored)
MIN_HEIGHT = 0.25         # smaller than this (in dino heights) = a bump in the ground, not an obstacle
GAME_OVER_STILL = 1.0     # if nothing moves for this long, the game is over
INTRO_SECONDS = 1.2       # the game's start animation (the dino runs to its spot)

GAME_URL = "https://elgoog.im/t-rex/"
CANVAS = "canvas.runner-canvas"

# Colors for the pygame window (each text/background pair passes WCAG AA)
BG = (24, 24, 27)
TEXT = (244, 244, 245)
MUTED = (161, 161, 170)
GOOD = (74, 222, 128)        # jump boxes / OK messages
WARN = (251, 146, 60)        # duck boxes / warnings
BAD = (248, 113, 113)        # problems
DINO = (96, 165, 250)        # the dino's box
ZONE = (161, 161, 170)       # the area being watched


# ------------------------------------------------------------- the vision --
# These functions only look at numbers in an image, so they can be tested
# with fake images (no browser needed).

def ink_mask(gray):
    """Pixels that stand out from the background. Comparing to the background
    (instead of looking for black) also works if the colors flip (night mode)."""
    background = np.median(gray)
    return (np.abs(gray.astype(np.int16) - background) > INK_DIFF).astype(np.uint8)


def find_ground(ink, below_row):
    """The ground is the long horizontal line under the dino: the row (below
    `below_row`) with the most ink. Returns its row number, or None."""
    counts = ink[below_row:].sum(axis=1)
    if counts.size == 0 or counts.max() < 0.4 * ink.shape[1]:
        return None
    return below_row + int(np.argmax(counts))


def find_dino(ink, ground_row):
    """The dino is the left-most dino-shaped blob standing on the ground.
    The ground line touches its feet, so the ground rows are cut off first
    (the hackster code had the same problem, and used erosion for it).
    Returns (x, y, w, h) or None."""
    if ground_row < 12:
        return None                                   # nothing above the "ground" to be a dino
    # The dino is drawn in pieces that don't quite touch (head, body, legs).
    # Dilating (growing every pixel by 1, like the hackster code) joins them.
    joined = cv2.dilate(ink[:ground_row], np.ones((3, 3), np.uint8), iterations=1)
    count, _, stats, _ = cv2.connectedComponentsWithStats(joined, connectivity=8)
    for x, y, w, h, _ in sorted(stats[1:count].tolist()):            # left to right
        if x > ink.shape[1] * 0.3:
            break                                     # the dino is near the left edge
        x, y, w, h = x + 1, y + 1, w - 2, h - 1       # undo the 1-pixel growth (not at the ground)
        if h >= 12 and 0.5 <= w / h <= 1.6 and ground_row - (y + h) <= h * 0.3:
            return int(x), int(y), int(w), int(h)
    return None


def calibrate(gray):
    """Find the dino and the ground in a full game frame, and the strip in front
    of the dino to watch. Returns a calibration dict, or None."""
    ink = ink_mask(gray)
    ground = find_ground(ink, gray.shape[0] // 2)
    dino = find_dino(ink, ground) if ground is not None else None
    if dino is None:
        return None
    x, _, w, dh = dino
    left = max(0, int(x - 0.3 * dh))
    top = max(0, int(ground - (LOOK_UP + 0.4) * dh))
    right = min(gray.shape[1], int(left + (LOOK_AHEAD + 1.5) * dh))
    bottom = min(gray.shape[0], ground + 3)
    return {
        "region": (left, top, right - left, bottom - top),   # x, y, width, height in the canvas
        "dh": dh,
        "ground": ground - top,                               # positions inside the region
        "dino_left": x - left,
        "dino_right": x + w - left,
    }


def find_obstacles(ink, cal):
    """Boxes (x, y, w, h) of everything in front of the dino, in region pixels."""
    top = max(0, cal["ground"] - int(LOOK_UP * cal["dh"]))
    left = cal["dino_right"] + int(0.4 * cal["dh"])   # ducking makes the dino wider
    strip = ink[top:cal["ground"] - 1, left:]
    count, _, stats, _ = cv2.connectedComponentsWithStats(strip, connectivity=8)
    min_area = max(4, int((0.12 * cal["dh"]) ** 2))
    boxes = []
    for x, y, w, h, area in stats[1:count]:
        if x == 0:
            continue        # cut off at the edge: it's already passing the dino, not coming at it
        if area >= min_area and h >= MIN_HEIGHT * cal["dh"]:
            boxes.append((int(x) + left, int(y) + top, int(w), int(h)))
    return sorted(boxes)


def on_ground(ink, cal):
    """Is the dino standing on the ground? Look for its feet: ink in the dino's
    columns just above the ground line. In the air, that patch is empty."""
    feet = ink[cal["ground"] - int(0.25 * cal["dh"]):cal["ground"] - 1,
               cal["dino_left"]:cal["dino_right"]]
    return bool(feet.any())


def classify(box, cal):
    """'jump' for things on the ground (cacti, low birds), 'duck' for birds at head
    height, 'ignore' for high birds that fly over the dino anyway."""
    x, y, w, h = box
    lift = cal["ground"] - (y + h)                    # gap between its bottom and the ground
    if lift < 0.3 * cal["dh"]:
        return "jump"
    return "duck" if lift < 0.85 * cal["dh"] else "ignore"


# --------------------------------------------------------------- the brain --

class Brain:
    """Decides when to jump and duck. Feed it obstacles every frame; it returns
    a list of key actions like [("tap", "jump")] or [("hold", "duck")]."""

    def __init__(self, cal):
        self.cal = cal
        self.speed = START_SPEED * cal["dh"]          # pixels per second, measured as we go
        self.last_x = None
        self.last_time = None
        self.ducking_until = 0.0
        self.drop_at = None
        self.last_jump = 0.0
        self.jumps = 0
        self.ducks = 0

    def track_speed(self, nearest_x, now):
        """Watch the nearest obstacle move left to measure how fast the game is going."""
        if self.last_x is not None and nearest_x is not None:
            moved = self.last_x - nearest_x
            if moved == 0:
                # Same picture as last time: the bot checks ~200 times a second, but the
                # game only redraws ~60. Keep the old time so the move is timed correctly.
                return
            dt = now - self.last_time
            if dt > 0 and 0 < moved < 3 * self.cal["dh"]:      # same obstacle, moving left
                self.speed = 0.85 * self.speed + 0.15 * (moved / dt)
        self.last_x, self.last_time = nearest_x, now

    def decide(self, obstacles, now, grounded=True):
        """grounded = the dino's feet are on the ground. Space only gets pressed then:
        in the real game, letting go of Space mid-air cuts the jump short."""
        cal = self.cal
        actions = []
        threats = [box for box in obstacles if classify(box, cal) != "ignore"]
        nearest = threats[0] if threats else None
        self.track_speed(nearest[0] if nearest else None, now)

        if self.ducking_until and now >= self.ducking_until:
            self.ducking_until = 0.0
            actions.append(("release", "duck"))
        if self.drop_at and now >= self.drop_at:
            self.drop_at = None
            if not self.ducking_until:
                actions.append(("tap", "duck"))           # fast drop: land sooner

        if nearest is None:
            return actions
        x, y, w, h = nearest
        seconds_away = (x - cal["dino_right"]) / max(self.speed, 1.0)
        passed_after = (x + w - cal["dino_left"]) / max(self.speed, 1.0)

        if classify(nearest, cal) == "jump":
            if seconds_away <= LEAD_TIME and grounded and now - self.last_jump > 0.05:
                if self.ducking_until:
                    self.ducking_until = 0.0
                    actions.append(("release", "duck"))
                actions.append(("tap", "jump"))
                if now - self.last_jump > 0.3:
                    self.jumps += 1
                self.last_jump = now
                if FAST_DROP:
                    self.drop_at = now + passed_after + 0.02
        elif seconds_away <= DUCK_LEAD and (grounded or self.ducking_until):
            # (Down in mid-air means "drop fast", so only start ducking on the ground)
            if not self.ducking_until:
                actions.append(("hold", "duck"))
                self.ducks += 1
            self.ducking_until = now + passed_after + 0.05
            self.drop_at = None
        return actions


# --the browser (Selenium) --

class BrowserGame:
    """Opens the game in Chrome with Selenium. Reads the game's pixels from the page
    (~5 ms a frame) and presses keys inside the browser (~6 ms a key), so no
    screen-recording or keyboard-control permissions are needed."""

    GRAB_JS = f"return document.querySelector('{CANVAS}').toDataURL('image/png');"
    KEYS = {"jump": (32, " ", "Space"), "duck": (40, "ArrowDown", "ArrowDown")}

    def __init__(self, headless=False):
        options = webdriver.ChromeOptions()
        options.add_argument("--window-size=900,600")
        if headless:
            options.add_argument("--headless=new")
        self.driver = webdriver.Chrome(options=options)
        self.driver.get(GAME_URL)
        # The game pauses when Chrome loses focus (like when you click the pygame
        # window). This makes the page think it always has focus.
        self.driver.execute_cdp_cmd("Emulation.setFocusEmulationEnabled", {"enabled": True})
        self.held = set()

    def frame(self):
        """The whole game canvas as a grayscale image."""
        data_url = self.driver.execute_script(self.GRAB_JS)
        png = np.frombuffer(base64.b64decode(data_url.split(",", 1)[1]), np.uint8)
        rgba = cv2.imdecode(png, cv2.IMREAD_UNCHANGED)
        alpha = rgba[..., 3:4] / 255.0                 # see-through canvas = white page behind it
        rgb = (rgba[..., :3] * alpha + 255 * (1 - alpha)).astype(np.uint8)
        return cv2.cvtColor(rgb, cv2.COLOR_BGR2GRAY)

    def grab(self, region):
        x, y, w, h = region
        return self.frame()[y:y + h, x:x + w]

    def key(self, name, direction):
        code, key, key_code = self.KEYS[name]
        self.driver.execute_cdp_cmd("Input.dispatchKeyEvent", {
            "type": direction, "key": key, "code": key_code,
            "windowsVirtualKeyCode": code, "nativeVirtualKeyCode": code})

    def do(self, action, name):
        if action == "tap":
            self.key(name, "keyDown")
            self.key(name, "keyUp")
        elif action == "hold" and name not in self.held:
            self.key(name, "keyDown")
            self.held.add(name)
        elif action == "release" and name in self.held:
            self.key(name, "keyUp")
            self.held.discard(name)

    def release_all(self):
        for name in list(self.held):
            self.do("release", name)

    def close(self):
        try:
            self.driver.quit()
        except WebDriverException:
            pass


# --the bot --

class DinoBot:
    """Everything that happens each frame, without any window code, so a fake
    game can test it. `game` needs grab(region), do(action, name), release_all()."""

    def __init__(self, game, cal, clock=time.monotonic):
        self.game, self.cal, self.clock = game, cal, clock
        self.brain = Brain(cal)
        self.games = 0
        self.best_time = 0.0
        self.game_start = clock()
        self.last_change = clock()
        self.previous = None
        self.over = False
        self.frame = None
        self.obstacles = []

    def step(self):
        now = self.clock()
        gray = self.game.grab(self.cal["region"])
        self.frame = gray
        ink = ink_mask(gray)

        # Game over? (nothing on screen has changed for a while). The game's pixels
        # never flicker, so ANY change - even just the dino's legs - means it's running.
        if self.previous is not None and np.any(ink != self.previous):
            self.last_change = now
        self.previous = ink
        if now - self.last_change > GAME_OVER_STILL:
            if not self.over:
                self.over = True
                self.game.release_all()
                self.best_time = max(self.best_time, self.last_change - self.game_start)
            if AUTO_RESTART and now - self.last_change > GAME_OVER_STILL + 0.5:
                self.restart(now)
            return

        self.obstacles = find_obstacles(ink, self.cal)
        for action, name in self.brain.decide(self.obstacles, now, on_ground(ink, self.cal)):
            self.game.do(action, name)

    def restart(self, now):
        self.game.do("tap", "jump")                   # Space starts a new game
        self.games += 1
        self.over = False
        self.game_start = self.last_change = now
        self.brain = Brain(self.cal)                  # speed starts slow again


# --the window --

class Window:
    WIDTH = 900

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((self.WIDTH, 300))
        pygame.display.set_caption("Dino Bot: robot vision")
        self.font = pygame.font.SysFont("Helvetica", 18)
        self.big = pygame.font.SysFont("Helvetica", 26, bold=True)

    def text(self, lines, top=20):
        """Draw (text, color, big?) lines on the dark background."""
        y = top
        for line, color, big in lines:
            surface = (self.big if big else self.font).render(line, True, color)
            self.screen.blit(surface, (24, y))
            y += surface.get_height() + 8
        return y

    def draw_vision(self, bot):
        """The strip the bot watches, scaled up, with the bot's boxes drawn on it."""
        gray = bot.frame
        scale = self.WIDTH / gray.shape[1]
        height = int(gray.shape[0] * scale)
        rgb = np.dstack([gray] * 3).swapaxes(0, 1)            # pygame wants (width, height, 3)
        image = pygame.transform.scale(pygame.surfarray.make_surface(rgb), (self.WIDTH, height))
        self.screen.blit(image, (0, 0))
        cal = bot.cal

        def rect(x, y, w, h, color, width=3):
            pygame.draw.rect(self.screen, color, (x * scale, y * scale, w * scale, h * scale), width)

        top = cal["ground"] - LOOK_UP * cal["dh"]
        rect(cal["dino_right"], top, gray.shape[1] - cal["dino_right"], LOOK_UP * cal["dh"], ZONE, 1)
        rect(cal["dino_left"], cal["ground"] - cal["dh"], cal["dino_right"] - cal["dino_left"], cal["dh"], DINO)
        colors = {"jump": GOOD, "duck": WARN, "ignore": MUTED}
        for box in bot.obstacles:
            rect(*box, colors[classify(box, cal)])
        return height


def start_game(game):
    """Press Space to start, then find the dino. This has to wait for the game's
    intro: before it starts, the dino stands at the far left, then it runs about
    50 px to the right to its playing spot."""
    time.sleep(1.5)                                   # let the page finish drawing
    game.do("tap", "jump")
    time.sleep(INTRO_SECONDS)
    for _ in range(20):                               # try a few frames in case it's mid-step
        cal = calibrate(game.frame())
        if cal:
            return cal
        time.sleep(0.1)
    return None


def run():
    global LEAD_TIME
    window = Window()
    window.screen.fill(BG)
    window.text([("Dino Bot", TEXT, True), ("Opening Chrome and the T-Rex game...", MUTED, False)])
    pygame.display.flip()

    game = BrowserGame()
    cal = start_game(game)
    if cal is None:
        game.close()
        raise SystemExit(f"Couldn't find the T-Rex on {GAME_URL}. Is the page loading?")

    bot = DinoBot(game, cal)
    paused = False
    clock = pygame.time.Clock()

    try:
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and
                                                 event.key in (pygame.K_ESCAPE, pygame.K_q)):
                    return
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_p:
                        paused = not paused
                        game.release_all()
                    elif event.key == pygame.K_LEFTBRACKET:
                        LEAD_TIME = max(0.05, round(LEAD_TIME - 0.01, 2))
                    elif event.key == pygame.K_RIGHTBRACKET:
                        LEAD_TIME = min(0.40, round(LEAD_TIME + 0.01, 2))

            if not paused:
                bot.step()
            window.screen.fill(BG)
            vision_height = window.draw_vision(bot)
            b = bot.brain
            if paused:
                status, color = "Paused (P to resume)", WARN
            elif bot.over:
                status, color = "Game over, restarting...", WARN
            else:
                status, color = "Playing", GOOD
            window.text([
                (status, color, True),
                (f"Speed: {b.speed / cal['dh']:.1f} dino-lengths/s   Jumps: {b.jumps}   Ducks: {b.ducks}   "
                 f"Games: {bot.games}   Best: {bot.best_time:.0f} s", TEXT, False),
                (f"Jump timing: {LEAD_TIME:.2f} s ([ / ])   FPS: {clock.get_fps():.0f}   "
                 "P = pause   Esc/Q = quit", MUTED, False),
                ("Green = jump over, orange = duck under, gray = flies over.", MUTED, False),
            ], top=vision_height + 16)
            pygame.display.flip()
            clock.tick(120)
    except WebDriverException:
        print("Chrome was closed, so the bot stopped.")
    finally:
        try:
            game.release_all()
        except WebDriverException:
            pass                                      # Chrome is already gone
        game.close()
        pygame.quit()


if __name__ == "__main__":
    run()
