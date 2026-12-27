"""
Day 95: Space Invaders (pygame)
-------------------------------
"Lipstick Invaders": my take on the classic arcade shooter, with my own art and sounds.

Move the rocket left and right and shoot lipstick at the alien formation.
The aliens march side to side, step closer every time they reach an edge,
and speed up as you shoot them down. They shoot back. Hide behind the
barriers (they crumble), and grab bonus points from the alien head that
sometimes flies across the top. If the aliens reach you, it's game over.
Get a top-5 score and you can sign the scoreboard with your initials.

How to run:
    pip install pygame
    python3 lipstick_invaders.py

Controls: Left/Right (or A/D) to move, Space to shoot, P to pause,
          Enter to start / play again, Esc to quit
https://www.w3.org/WAI/WCAG2AA-Conformance   (WCAG AA is the standard for accessibility)
Sources I used:
https://www.geeksforgeeks.org/python/building-space-invaders-using-pygame-python/   (starting code)
https://github.com/Spyder-0/Space-Invaders-with-Python
https://www.youtube.com/watch?v=f4coFYbYQzw
https://elgoog.im/space-invaders/   (from the assignment)

https://pixabay.com/ for royalty-free images and sounds
"""

import json
import random
from pathlib import Path

import pygame

# ---------------------------------------------------------------- settings --

WIDTH, HEIGHT = 800, 600
FPS = 60
DATA = Path(__file__).resolve().parent / "data"
SCORES_FILE = Path(__file__).resolve().parent / "scores.json"
TOP_SCORES = 5              # how many names fit on the scoreboard
NAME_LENGTH = 3             # arcade-style initials

HUD_HEIGHT = 36             # scoreboard bar at the top
HELP_HEIGHT = 30            # directions bar at the bottom

PLAYER_SPEED = 320          # pixels per second
PLAYER_BULLET_SPEED = 560
ALIEN_BULLET_SPEED = 250
LIVES = 3

ROWS, COLUMNS = 5, 9
CELL_W, CELL_H = 62, 50     # spacing of the alien grid
STEP_X, STEP_DOWN = 10, 22  # how far the formation moves each step
SLOWEST_STEP = 0.65         # seconds between steps with a full formation...
FASTEST_STEP = 0.05         # ...and with only one alien left
ROW_POINTS = [30, 20, 20, 10, 10]   # top row is worth the most
MAX_ALIEN_BULLETS = 3

UFO_POINTS = [50, 100, 150, 300]
UFO_SPEED = 150
UFO_EVERY = (14, 24)        # seconds between bonus ships (random in this range)

# Colors (all text on the dark background passes WCAG AA)
SPACE = (11, 11, 26)
PANEL = (28, 28, 52)
KEYCAP = (52, 52, 84)
WHITE = (240, 240, 250)
MUTED = (165, 165, 190)
PINK = (255, 105, 180)
GREEN = (110, 231, 140)
GOLD = (250, 204, 21)
SHIELD = (110, 231, 140)
ALIEN_SHOT = (190, 255, 120)


# ------------------------------------------------------------------ assets --

def load_image(name, height):
    """Load one of my images and shrink it to `height` pixels tall (they're huge)."""
    image = pygame.image.load(DATA / name).convert_alpha()
    width = round(image.get_width() * height / image.get_height())
    return pygame.transform.smoothscale(image, (width, height))


class Sounds:
    """All the sound effects. If there's no sound device, the game stays silent."""
    FILES = {"shoot": "gunshot_firing.mp3", "ugh": "valley_girl_ugh.mp3",
             "no": "no_sound.mp3", "boom": "dragon_explosion.mp3"}

    def __init__(self):
        self.sounds = {}
        try:
            pygame.mixer.init()
            for name, file in self.FILES.items():
                self.sounds[name] = pygame.mixer.Sound(DATA / file)
            self.sounds["shoot"].set_volume(0.4)
        except pygame.error:
            self.sounds = {}

    def play(self, name):
        if name in self.sounds:
            self.sounds[name].play()


# -------------------------------------------------------------- scoreboard --

def load_scores():
    """The top scores, best first: [{"name": "KYM", "score": 1230, "level": 3}, ...]"""
    try:
        scores = json.loads(SCORES_FILE.read_text(encoding="utf-8"))
        scores = [s for s in scores if isinstance(s.get("score"), int) and isinstance(s.get("name"), str)]
        return sorted(scores, key=lambda s: -s["score"])[:TOP_SCORES]
    except (OSError, ValueError, AttributeError, TypeError):
        return []                               # no file yet, or it got damaged


def save_scores(scores):
    try:
        SCORES_FILE.write_text(json.dumps(scores, indent=2), encoding="utf-8")
    except OSError:
        pass


def makes_scoreboard(score, scores):
    return score > 0 and (len(scores) < TOP_SCORES or score > scores[-1]["score"])


# ----------------------------------------------------------------- sprites --

class Player(pygame.sprite.Sprite): #obstructions in the game
    def __init__(self, image):
        super().__init__()
        self.image = image
        self.mask = pygame.mask.from_surface(image)      # exact shape, for fair collisions
        self.rect = image.get_rect(midbottom=(WIDTH // 2, HEIGHT - HELP_HEIGHT - 6))
        self.x = float(self.rect.x)

    def move(self, direction, dt):
        self.x += direction * PLAYER_SPEED * dt
        self.x = max(10, min(WIDTH - 10 - self.rect.width, self.x))   # stay on screen
        self.rect.x = round(self.x)


class Bullet(pygame.sprite.Sprite):
    def __init__(self, image, center, speed):
        super().__init__()
        self.image = image
        self.mask = pygame.mask.from_surface(image)
        self.rect = image.get_rect(center=center)
        self.y = float(self.rect.y)
        self.speed = speed                                # negative = going up

    def update(self, dt):
        self.y += self.speed * dt
        self.rect.y = round(self.y)
        if self.rect.bottom < HUD_HEIGHT or self.rect.top > HEIGHT - HELP_HEIGHT:
            self.kill()


class Alien(pygame.sprite.Sprite):
    def __init__(self, image, x, y, row, column):
        super().__init__()
        self.image = image
        self.mask = pygame.mask.from_surface(image)
        self.rect = image.get_rect(topleft=(x, y))
        self.row, self.column = row, column
        self.points = ROW_POINTS[row]


class Ufo(pygame.sprite.Sprite):
    """The bonus alien head that flies across the top."""

    def __init__(self, image):
        super().__init__()
        self.direction = random.choice([-1, 1])
        self.image = image if self.direction == 1 else pygame.transform.flip(image, True, False)
        self.mask = pygame.mask.from_surface(self.image)
        start = -self.image.get_width() if self.direction == 1 else WIDTH
        self.rect = self.image.get_rect(topleft=(start, HUD_HEIGHT + 6))
        self.x = float(self.rect.x)
        self.points = random.choice(UFO_POINTS)

    def update(self, dt):
        self.x += self.direction * UFO_SPEED * dt
        self.rect.x = round(self.x)
        if self.rect.right < 0 or self.rect.left > WIDTH:
            self.kill()


class Block(pygame.sprite.Sprite):
    """One small square of a barrier. Barriers crumble one block at a time."""

    def __init__(self, x, y, size=6):
        super().__init__()
        self.image = pygame.Surface((size, size))
        self.image.fill(SHIELD)
        self.rect = self.image.get_rect(topleft=(x, y))


BARRIER_SHAPE = [
    "  xxxxxxx  ",
    " xxxxxxxxx ",
    "xxxxxxxxxxx",
    "xxxxxxxxxxx",
    "xxxxxxxxxxx",
    "xxx     xxx",
    "xx       xx",
]


def make_barriers():
    blocks = pygame.sprite.Group()
    for i in range(4):
        left = 95 + i * 185
        for r, line in enumerate(BARRIER_SHAPE):
            for c, char in enumerate(line):
                if char == "x":
                    blocks.add(Block(left + c * 6, 430 + r * 6))
    return blocks


def alien_shot_image():
    """A little zigzag bolt for the aliens' shots."""
    shot = pygame.Surface((6, 16), pygame.SRCALPHA)#SRCALPHA IS FOR TRANSPARENCY   allowing you to draw a jagged, glowing, or in our case, an angled zigzag bolt with a completely transparent background instead of a solid rectangle.
    pygame.draw.lines(shot, ALIEN_SHOT, False, [(1, 0), (5, 4), (1, 8), (5, 12), (1, 15)], 2)
    return shot


# -------------------------------------------------------------------- game --

class Game:
    """All the rules. update() takes the controls as plain values, so the game
    can be tested without a keyboard."""

    def __init__(self, sounds=None):
        self.sounds = sounds or Sounds()
        self.player_image = load_image("vector_rocket.svg", 62)
        self.life_icon = load_image("vector_rocket.svg", 22)
        self.alien_image = load_image("alien.png", 40)
        self.ufo_image = load_image("alien_head.png", 46) #if hit, you get bonus points
        self.bullet_image = load_image("lipstick_bullet.svg", 36)
        self.shot_image = alien_shot_image()
        self.stars = [(random.randrange(WIDTH), random.randrange(HEIGHT), random.choice([1, 1, 2]))
                      for _ in range(110)]
        self.scores = load_scores()
        self.high_score = self.scores[0]["score"] if self.scores else 0
        self.name = ""                  # initials being typed after a top-5 score
        self.my_rank = None             # your row on the scoreboard (to highlight it)
        self.state = "title"            # title / playing / paused / respawn / enter_name / over
        self.new_game()

    # ----- setting up

    def new_game(self):
        self.score = 0
        self.lives = LIVES
        self.level = 1
        self.my_rank = None
        self.player = Player(self.player_image)
        self.barriers = make_barriers()
        self.new_wave()

    def new_wave(self):
        """A fresh formation. Each level starts a little lower (max 4 levels' worth)."""
        self.aliens = pygame.sprite.Group()
        top = HUD_HEIGHT + 54 + min(self.level - 1, 4) * 18
        left = (WIDTH - COLUMNS * CELL_W) // 2
        for row in range(ROWS):
            for column in range(COLUMNS):
                x = left + column * CELL_W + (CELL_W - self.alien_image.get_width()) // 2
                self.aliens.add(Alien(self.alien_image, x, top + row * CELL_H, row, column))
        self.wave_size = len(self.aliens)
        self.direction = 1
        self.step_timer = 0.0
        self.player_bullet = pygame.sprite.GroupSingle()
        self.alien_bullets = pygame.sprite.Group()
        self.ufo = pygame.sprite.GroupSingle()
        self.ufo_timer = random.uniform(*UFO_EVERY)
        self.respawn_timer = 0.0
        self.message = ""
        self.message_timer = 0.0

    def step_time(self):
        """Seconds between formation steps: they speed up as you shoot them down."""
        left = len(self.aliens) / self.wave_size
        level_boost = 0.9 ** (self.level - 1)
        return (FASTEST_STEP + (SLOWEST_STEP - FASTEST_STEP) * left) * level_boost

    # ----- one frame

    def update(self, dt, move=0, fire=False):
        if self.state not in ("playing", "respawn"):
            return
        if self.message_timer > 0:
            self.message_timer -= dt
        if self.state == "respawn":                     # short pause after being hit
            self.respawn_timer -= dt
            if self.respawn_timer <= 0:
                self.state = "playing"
            return

        self.player.move(move, dt)
        if fire and not self.player_bullet:             # one lipstick at a time, like the classic
            self.player_bullet.add(Bullet(self.bullet_image, self.player.rect.midtop, -PLAYER_BULLET_SPEED))
            self.sounds.play("shoot")

        self.player_bullet.update(dt)
        self.alien_bullets.update(dt)
        self.ufo.update(dt)
        self.move_formation(dt)
        if self.state == "playing":
            self.maybe_send_ufo(dt)
            self.check_hits()

        if not self.aliens and self.state == "playing":   # wave cleared!
            self.level += 1
            self.new_wave()
            self.message, self.message_timer = f"Level {self.level}!", 2.0

    def move_formation(self, dt):
        """Every step: move sideways; at an edge, step down and turn around."""
        self.step_timer += dt
        if not self.aliens or self.step_timer < self.step_time():
            return
        self.step_timer = 0.0
        left = min(a.rect.left for a in self.aliens)
        right = max(a.rect.right for a in self.aliens)
        if (self.direction == 1 and right + STEP_X > WIDTH - 10) or \
           (self.direction == -1 and left - STEP_X < 10):
            for alien in self.aliens:
                alien.rect.y += STEP_DOWN
            self.direction *= -1
        else:
            for alien in self.aliens:
                alien.rect.x += STEP_X * self.direction
        self.alien_fires()
        # Aliens crush any barrier they walk into
        pygame.sprite.groupcollide(self.aliens, self.barriers, False, True)
        # Aliens reached the rocket's level? Game over.
        if max(a.rect.bottom for a in self.aliens) >= self.player.rect.top:
            self.game_over()

    def alien_fires(self):
        """The lowest alien in a random column shoots (only the front row can fire)."""
        if len(self.alien_bullets) >= MAX_ALIEN_BULLETS:
            return
        if random.random() > 0.35 + 0.05 * self.level:
            return
        front = {}
        for alien in self.aliens:
            if alien.column not in front or alien.rect.bottom > front[alien.column].rect.bottom:
                front[alien.column] = alien
        shooter = random.choice(list(front.values()))
        self.alien_bullets.add(Bullet(self.shot_image, shooter.rect.midbottom, ALIEN_BULLET_SPEED))

    def maybe_send_ufo(self, dt):
        if self.ufo:
            return
        self.ufo_timer -= dt
        if self.ufo_timer <= 0:
            self.ufo.add(Ufo(self.ufo_image))
            self.ufo_timer = random.uniform(*UFO_EVERY)

    def check_hits(self):
        collide = pygame.sprite.collide_mask
        # Lipstick hits an alien
        if self.player_bullet:
            hit = pygame.sprite.spritecollideany(self.player_bullet.sprite, self.aliens, collide)
            if hit:
                hit.kill()
                self.player_bullet.empty()
                self.add_points(hit.points)
                self.sounds.play("ugh")
        # Lipstick hits the bonus alien head
        if self.player_bullet and self.ufo and collide(self.player_bullet.sprite, self.ufo.sprite):
            points = self.ufo.sprite.points
            self.add_points(points)
            self.message, self.message_timer = f"Bonus +{points}!", 1.5
            self.ufo.empty()
            self.player_bullet.empty()
            self.sounds.play("ugh")
        # Any bullet hits a barrier: both lose a bit
        for bullets in (self.player_bullet, self.alien_bullets):
            for blocks in pygame.sprite.groupcollide(bullets, self.barriers, True, False).values():
                for block in blocks[:2]:
                    block.kill()
        # Lipstick and an alien shot cancel each other out
        if self.player_bullet:
            if pygame.sprite.spritecollide(self.player_bullet.sprite, self.alien_bullets, True, collide):
                self.player_bullet.empty()
        # An alien shot hits the rocket
        if pygame.sprite.spritecollide(self.player, self.alien_bullets, True, collide):
            self.player_hit()

    def add_points(self, points):
        self.score += points
        self.high_score = max(self.high_score, self.score)

    def player_hit(self):
        self.lives -= 1
        self.alien_bullets.empty()
        self.player_bullet.empty()
        if self.lives <= 0:
            self.game_over()
        else:
            self.sounds.play("no")
            self.state, self.respawn_timer = "respawn", 1.2

    def game_over(self):
        self.sounds.play("boom")
        if makes_scoreboard(self.score, self.scores):
            self.state, self.name = "enter_name", ""     # sign the scoreboard first
        else:
            self.state = "over"

    # ----- the scoreboard

    def type_letter(self, text):
        """A key typed while entering initials (letters and numbers only)."""
        if self.state == "enter_name" and text.isalnum() and text.isascii() and len(self.name) < NAME_LENGTH:
            self.name += text.upper()

    def erase_letter(self):
        if self.state == "enter_name":
            self.name = self.name[:-1]

    def save_name(self):
        """Put this score on the scoreboard (best first, top 5 only) and save it."""
        if self.state != "enter_name":
            return
        entry = {"name": self.name or "???", "score": self.score, "level": self.level}
        self.scores.append(entry)
        self.scores.sort(key=lambda s: -s["score"])
        self.scores = self.scores[:TOP_SCORES]
        self.my_rank = self.scores.index(entry) if entry in self.scores else None
        self.high_score = self.scores[0]["score"]
        save_scores(self.scores)
        self.state = "over"

    # ----- drawing

    def draw(self, screen, fonts):
        screen.fill(SPACE)
        for x, y, size in self.stars:
            pygame.draw.rect(screen, MUTED if size == 1 else WHITE, (x, y, size, size))
        if self.state == "title":
            self.draw_title(screen, fonts)
            return

        self.barriers.draw(screen)
        self.aliens.draw(screen)
        self.ufo.draw(screen)
        self.alien_bullets.draw(screen)
        self.player_bullet.draw(screen)
        blink = self.state == "respawn" and int(self.respawn_timer * 8) % 2 == 0
        if self.state not in ("over", "enter_name") and not blink:
            screen.blit(self.player.image, self.player.rect)
        self.draw_hud(screen, fonts)
        self.draw_help(screen, fonts)

        small, medium, big = fonts
        if self.message_timer > 0:
            center_text(screen, medium, self.message, GREEN, 300)
        if self.state in ("paused", "over", "enter_name"):
            shade = pygame.Surface((WIDTH, HEIGHT - HUD_HEIGHT - HELP_HEIGHT), pygame.SRCALPHA)
            shade.fill((*SPACE, 225))                   # darken the game so the text is readable
            screen.blit(shade, (0, HUD_HEIGHT))
        if self.state == "paused":
            center_text(screen, big, "PAUSED", WHITE, 220)
            center_text(screen, small, "Press P to keep playing", MUTED, 290)
        elif self.state == "enter_name":
            best = not self.scores or self.score > self.scores[0]["score"]
            center_text(screen, big, "NEW HIGH SCORE!" if best else "YOU MADE THE TOP 5!", GOLD, 140)
            center_text(screen, medium, f"{self.score} points", WHITE, 210)
            center_text(screen, small, "Type your initials, then press Enter", MUTED, 265)
            letters = (self.name + "_" * NAME_LENGTH)[:NAME_LENGTH]
            center_text(screen, big, "  ".join(letters), PINK, 305)
        elif self.state == "over":
            center_text(screen, big, "GAME OVER", PINK, 70)
            center_text(screen, medium, f"Score: {self.score}   Level: {self.level}", WHITE, 135)
            self.draw_scoreboard(screen, fonts, 185)
            center_text(screen, small, "Enter = play again     Esc = quit", GREEN, 440)

    def draw_hud(self, screen, fonts):
        """The scoreboard bar at the top: score, high score, level and lives."""
        small = fonts[0]
        pygame.draw.rect(screen, PANEL, (0, 0, WIDTH, HUD_HEIGHT))
        pygame.draw.line(screen, KEYCAP, (0, HUD_HEIGHT - 1), (WIDTH, HUD_HEIGHT - 1), 2)
        y = (HUD_HEIGHT - small.get_height()) // 2
        screen.blit(small.render("SCORE", True, MUTED), (12, y))
        screen.blit(small.render(f"{self.score:05d}", True, WHITE), (84, y))
        hi = small.render(f"HIGH  {self.high_score:05d}", True, GOLD)
        screen.blit(hi, (WIDTH // 2 - hi.get_width() // 2 - 40, y))
        level = small.render(f"LEVEL {self.level}", True, WHITE)
        screen.blit(level, (WIDTH // 2 + 90, y))
        for i in range(self.lives):                     # lives as little rockets
            screen.blit(self.life_icon, (WIDTH - 24 - i * 20, (HUD_HEIGHT - self.life_icon.get_height()) // 2))

    def draw_help(self, screen, fonts):
        """The directions bar at the bottom: little keyboard keys and what they do."""
        small = fonts[0]
        top = HEIGHT - HELP_HEIGHT
        pygame.draw.rect(screen, PANEL, (0, top, WIDTH, HELP_HEIGHT))
        items = [(["left", "right"], "Move"), (["Space"], "Shoot"), (["P"], "Pause"), (["Esc"], "Quit")]
        x = 18
        for keys, label in items:
            for key in keys:
                x = draw_key(screen, small, key, x, top + 4) + 4
            text = small.render(label, True, WHITE)
            screen.blit(text, (x + 4, top + (HELP_HEIGHT - text.get_height()) // 2))
            x += text.get_width() + 34

    def draw_scoreboard(self, screen, fonts, top):
        small, medium, _ = fonts
        center_text(screen, medium, "TOP SCORES", GOLD, top)
        if not self.scores:
            center_text(screen, small, "No scores yet. Be the first!", MUTED, top + 50)
            return
        for i, entry in enumerate(self.scores):
            color = PINK if i == self.my_rank else WHITE
            y = top + 44 + i * 30
            for text, x, align in [(f"{i + 1}.", 250, "right"), (entry["name"], 280, "left"),
                                   (f"{entry['score']:05d}", 470, "right"), (f"L{entry.get('level', 1)}", 550, "right")]:
                surface = small.render(text, True, color)
                screen.blit(surface, (x - surface.get_width() if align == "right" else x, y))

    def draw_title(self, screen, fonts):
        """The start screen: title, directions, points, and the scoreboard."""
        small, medium, big = fonts
        center_text(screen, big, "LIPSTICK INVADERS", PINK, 28)
        center_text(screen, small, "Shoot the aliens before they reach your rocket. Hide behind the barriers!",
                    MUTED, 92)

        # How to play (left side)
        screen.blit(medium.render("HOW TO PLAY", True, GOLD), (60, 135))
        rows = [(["left", "right"], "Move (or A / D)"), (["Space"], "Shoot lipstick"),
                (["P"], "Pause"), (["Esc"], "Quit")]
        for i, (keys, label) in enumerate(rows):
            y = 175 + i * 36
            x = 60
            for key in keys:
                x = draw_key(screen, small, key, x, y) + 4
            screen.blit(small.render(label, True, WHITE), (x + 8, y + 3))

        # Points (right side)
        screen.blit(medium.render("POINTS", True, GOLD), (470, 135))
        alien = pygame.transform.smoothscale(self.alien_image, (24, 33))
        head = pygame.transform.smoothscale(self.ufo_image, (32, 32))
        point_rows = [(alien, "Top row  = 30"), (alien, "Middle rows  = 20"),
                      (alien, "Bottom rows  = 10"), (head, "Bonus head  = 50 to 300")]
        for i, (icon, text) in enumerate(point_rows):
            y = 172 + i * 38
            screen.blit(icon, (470 + (32 - icon.get_width()) // 2, y))
            screen.blit(small.render(text, True, WHITE), (515, y + 7))

        self.draw_scoreboard(screen, fonts, 330)
        if pygame.time.get_ticks() // 500 % 2 == 0:    # blinking, like an arcade machine
            center_text(screen, medium, "Press Enter to start", GREEN, 555)


def draw_key(screen, font, key, x, y):
    """Draw a little keyboard key. Returns the x where it ends.
    (The game's font has no arrow symbols, so arrows are drawn as triangles.)"""
    height = 22
    if key in ("left", "right"):
        width = 28
        rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(screen, KEYCAP, rect, border_radius=5)
        pygame.draw.rect(screen, MUTED, rect, 1, border_radius=5)
        cx, cy = rect.center
        tip = -7 if key == "left" else 7
        pygame.draw.polygon(screen, WHITE, [(cx + tip, cy), (cx - tip, cy - 6), (cx - tip, cy + 6)])
    else:
        text = font.render(key, True, WHITE)
        width = max(28, text.get_width() + 14)
        rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(screen, KEYCAP, rect, border_radius=5)
        pygame.draw.rect(screen, MUTED, rect, 1, border_radius=5)
        screen.blit(text, text.get_rect(center=rect.center))
    return x + width


def center_text(screen, font, text, color, y):
    surface = font.render(text, True, color)
    screen.blit(surface, (WIDTH // 2 - surface.get_width() // 2, y))


# -------------------------------------------------------------- main loop --

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Lipstick Invaders")
    pygame.display.set_icon(load_image("alien.png", 32))
    fonts = (pygame.font.Font("freesansbold.ttf", 17),
             pygame.font.Font("freesansbold.ttf", 26),
             pygame.font.Font("freesansbold.ttf", 52))
    clock = pygame.time.Clock()
    game = Game()

    while True:
        dt = min(clock.tick(FPS) / 1000, 0.05)     # seconds since last frame (capped if the window lags)
        fire = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                game.save_name()                    # don't lose a top score if you quit mid-typing
                pygame.quit()
                return
            if event.type != pygame.KEYDOWN:
                continue
            if game.state == "enter_name":
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    game.save_name()
                elif event.key == pygame.K_BACKSPACE:
                    game.erase_letter()
                else:
                    game.type_letter(event.unicode)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and game.state in ("title", "over"):
                if game.state == "over":
                    game.new_game()
                game.state = "playing"
            elif event.key == pygame.K_p and game.state in ("playing", "paused"):
                game.state = "paused" if game.state == "playing" else "playing"
            elif event.key == pygame.K_SPACE:
                fire = True

        keys = pygame.key.get_pressed()             # held keys: smooth movement, both keys at once OK
        move = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        if game.state == "playing" and keys[pygame.K_SPACE]:
            fire = True                             # holding Space keeps shooting
        game.update(dt, move, fire)
        game.draw(screen, fonts)
        pygame.display.flip()


if __name__ == "__main__":
    main()
