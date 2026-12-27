"""
day 90 - disappearing text writing app

Keep typing! If you stop for 5 seconds, everything you wrote burns into ash.
Write until the session timer runs out and your words are safe to save.

sources:
https://www.squibler.io/dangerous-writing-prompt-app
https://salmanadnan.com/projects/disappearing-text-app.html (ash + embers idea)
Ash particle animation: based on a Tkinter AshAnimation snippet I found online (sine-wave sway, ash/ember colors)
"""

import math
import random
import time
import tkinter as tk
from tkinter import filedialog, messagebox

# ---------- SETTINGS ----------
IDLE_LIMIT = 5          # seconds without typing before the text burns
WARN_AFTER = 2          # seconds without typing before the text starts dimming
GOAL_CHOICES = [1, 3, 5, 10]   # session lengths, in minutes
DEFAULT_GOAL = 3
TICK_MS = 100           # how often the timer checks (10 times a second)
FRAME_MS = 33           # animation frame (~30 fps)
BURN_SWEEP = 1.2        # seconds for the fire to sweep from the bottom to the top
GLOW_TIME = 0.15        # seconds a letter glows orange before crumbling
MAX_PARTICLES = 600     # keeps the animation smooth even for long texts
FADE_STEPS = 8          # particles fade out in this many color steps

# ---------- COLORS (dark theme, every pair checked for WCAG AA contrast) ----------
BG = "#18181b"          # window
SURFACE = "#27272a"     # writing area
TEXT = "#f4f4f5"        # main text
MUTED = "#a1a1aa"       # secondary text
DIM = "#52525b"         # what the text fades toward as a warning (on purpose: hard to read!)
BUTTON_BG = "#3f3f46"
ACCENT = "#fb923c"      # orange: warnings + selected goal
ACCENT_TEXT = "#18181b" # dark text on the orange
SUCCESS = "#4ade80"
EMBER = "#ea580c"
GLOW = "#fdba74"
# Ash particle colors and how common each is (from the AshAnimation snippet)
ASH_COLORS = ["#d4d4d8", "#a1a1aa", "#71717a", "#52525b", EMBER]
ASH_WEIGHTS = [30, 30, 20, 15, 5]

FONT = ("Georgia", 18)
UI_FONT = ("Helvetica", 14)
TITLE_FONT = ("Helvetica", 22, "bold")


def blend(color_a, color_b, amount):
    """Mix two hex colors. amount=0 gives color_a, amount=1 gives color_b.
    (Tkinter has no transparency, so fading = blending toward the background.)"""
    amount = max(0.0, min(1.0, amount))
    a = [int(color_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(color_b[i:i + 2], 16) for i in (1, 3, 5)]
    mixed = [round(x + (y - x) * amount) for x, y in zip(a, b)]
    return "#{:02x}{:02x}{:02x}".format(*mixed)


def count_words(text):
    return len(text.split())


class DisappearingTextApp:
    def __init__(self, window):
        self.window = window
        self.window.title("Disappearing Text")
        self.window.config(bg=BG, padx=24, pady=20)
        self.window.minsize(640, 480)

        self.goal_minutes = DEFAULT_GOAL
        self.state = "ready"      # ready -> writing -> (burning | survived)
        self.start_time = 0.0
        self.last_key_time = 0.0
        self.letters = []         # letters on the canvas while burning
        self.particles = []

        self.build_window()
        self.reset_session()
        self.tick()

    # ---------- THE WINDOW ----------
    def make_button(self, parent, text, command):
        """A Label that acts like a button. macOS ignores colors on real
        tk.Buttons, so this is the only way to get readable, custom colors."""
        button = tk.Label(parent, text=text, font=UI_FONT, bg=BUTTON_BG, fg=TEXT,
                          padx=14, pady=6, cursor="hand2", takefocus=True)
        button.command = command
        button.enabled = True
        button.bind("<Button-1>", lambda event: button.enabled and command())
        # Keyboard users can Tab to it and press Return or space
        button.bind("<Return>", lambda event: button.enabled and command())
        button.bind("<space>", lambda event: button.enabled and command())
        return button

    @staticmethod
    def show_on_top(widget):
        """Raise a widget above the other one in the same grid cell.
        (Canvas.lift() means "raise a drawing ON the canvas", not the widget itself,
        so call Tkinter's widget version directly.)"""
        tk.Misc.tkraise(widget)

    def set_enabled(self, button, enabled):
        button.enabled = enabled
        button.config(fg=TEXT if enabled else MUTED, bg=BUTTON_BG if enabled else SURFACE,
                      cursor="hand2" if enabled else "arrow")

    def build_window(self):
        self.window.columnconfigure(0, weight=1)
        self.window.rowconfigure(2, weight=1)

        # Row 0: title + goal choices
        top = tk.Frame(self.window, bg=BG)
        top.grid(row=0, column=0, sticky="ew")
        tk.Label(top, text="🔥 Disappearing Text", font=TITLE_FONT, bg=BG, fg=TEXT).pack(side="left")
        self.goal_buttons = {}
        for minutes in reversed(GOAL_CHOICES):
            button = self.make_button(top, f"{minutes} min", lambda m=minutes: self.choose_goal(m))
            button.pack(side="right", padx=(6, 0))
            self.goal_buttons[minutes] = button
        tk.Label(top, text="Goal:", font=UI_FONT, bg=BG, fg=MUTED).pack(side="right", padx=(0, 4))

        # Row 1: status message, idle bar, stats
        status = tk.Frame(self.window, bg=BG)
        status.grid(row=1, column=0, sticky="ew", pady=(14, 8))
        status.columnconfigure(0, weight=1)
        self.message = tk.Label(status, font=UI_FONT, bg=BG, fg=MUTED, anchor="w")
        self.message.grid(row=0, column=0, sticky="w")
        self.stats = tk.Label(status, font=UI_FONT, bg=BG, fg=MUTED, anchor="e")
        self.stats.grid(row=0, column=1, sticky="e")
        # A bar that shrinks while you're not typing
        self.idle_bar = tk.Canvas(status, height=6, bg=SURFACE, highlightthickness=0)
        self.idle_bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.idle_fill = self.idle_bar.create_rectangle(0, 0, 0, 6, fill=SUCCESS, outline="")

        # Row 2: the writing area. The Text box and the ash Canvas sit in the SAME
        # grid cell; the canvas is raised on top only while the words burn.
        self.text = tk.Text(self.window, font=FONT, wrap="word", bg=SURFACE, fg=TEXT,
                            insertbackground=TEXT, selectbackground="#52525b",
                            selectforeground=TEXT, relief="flat", bd=0,
                            highlightthickness=0, padx=20, pady=16, undo=False)
        self.text.grid(row=2, column=0, sticky="nsew")
        self.text.bind("<KeyPress>", self.on_key)
        self.canvas = tk.Canvas(self.window, bg=SURFACE, highlightthickness=0, bd=0)
        self.canvas.grid(row=2, column=0, sticky="nsew")
        self.show_on_top(self.text)

        # Row 3: bottom buttons
        bottom = tk.Frame(self.window, bg=BG)
        bottom.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        self.save_button = self.make_button(bottom, "Save my writing", self.save)
        self.save_button.pack(side="right")
        self.new_button = self.make_button(bottom, "New session", self.reset_session)
        self.new_button.pack(side="right", padx=(0, 8))
        self.hint = tk.Label(bottom, font=("Helvetica", 12), bg=BG, fg=MUTED,
                             text=f"Stop typing for {IDLE_LIMIT} seconds and it all burns.")
        self.hint.pack(side="left")

    # ---------- SESSION ----------
    def now(self):
        return time.monotonic()

    def choose_goal(self, minutes):
        if self.state != "ready":
            self.show_message("Finish or restart the session to change the goal.", MUTED)
            return
        self.goal_minutes = minutes
        self.update_goal_buttons()
        self.update_stats()

    def update_goal_buttons(self):
        for minutes, button in self.goal_buttons.items():
            chosen = minutes == self.goal_minutes
            button.config(bg=ACCENT if chosen else BUTTON_BG, fg=ACCENT_TEXT if chosen else TEXT)

    def reset_session(self):
        self.state = "ready"
        self.stop_burning()
        self.text.config(state="normal", fg=TEXT)
        self.text.delete("1.0", "end")
        self.text.focus_set()
        self.set_enabled(self.save_button, False)
        self.update_goal_buttons()
        self.update_idle_bar(0)
        self.update_stats()
        self.show_message(f"Pick a goal, then start typing. Write for {self.goal_minutes} min to save.", MUTED)

    def show_message(self, text, color):
        self.message.config(text=text, fg=color)

    def update_stats(self):
        words = count_words(self.text.get("1.0", "end-1c"))
        goal_seconds = self.goal_minutes * 60
        if self.state == "writing":
            left = max(0, goal_seconds - (self.now() - self.start_time))
        elif self.state == "survived":
            left = 0
        else:
            left = goal_seconds
        minutes, seconds = divmod(math.ceil(left), 60)
        self.stats.config(text=f"{words} words  ·  {minutes}:{seconds:02d} left")

    def update_idle_bar(self, idle_seconds):
        width = self.idle_bar.winfo_width()
        left = max(0.0, 1 - idle_seconds / IDLE_LIMIT)
        color = SUCCESS if idle_seconds < WARN_AFTER else ACCENT
        self.idle_bar.coords(self.idle_fill, 0, 0, width * left, 6)
        self.idle_bar.itemconfig(self.idle_fill, fill=color)

    def on_key(self, event):
        if self.state in ("burning", "survived"):
            return "break" if self.state == "burning" else None
        # Only real typing counts (not Shift, arrow keys, etc.)
        if not (event.char or event.keysym in ("BackSpace", "Delete", "Return", "Tab")):
            return None
        if self.state == "ready":
            self.state = "writing"
            self.start_time = self.now()
            self.set_enabled(self.save_button, False)
        self.last_key_time = self.now()
        self.text.config(fg=TEXT)
        return None

    def tick(self):
        """Runs 10 times a second: checks the idle time and the session goal."""
        if self.state == "writing":
            idle = self.now() - self.last_key_time
            elapsed = self.now() - self.start_time
            if elapsed >= self.goal_minutes * 60:
                self.finish_session()
            elif idle >= IDLE_LIMIT:
                self.start_burning()
            else:
                if idle >= WARN_AFTER:
                    # Fade the words toward DIM as the deadline gets closer
                    fade = (idle - WARN_AFTER) / (IDLE_LIMIT - WARN_AFTER)
                    self.text.config(fg=blend(TEXT, DIM, fade))
                    self.show_message(f"Keep typing! Burning in {math.ceil(IDLE_LIMIT - idle)}…", ACCENT)
                else:
                    self.show_message("Writing… don't stop!", MUTED)
                self.update_idle_bar(idle)
            self.update_stats()
        self.window.after(TICK_MS, self.tick)

    def finish_session(self):
        self.state = "survived"
        self.text.config(fg=TEXT)
        self.update_idle_bar(0)
        self.set_enabled(self.save_button, True)
        self.update_stats()
        self.show_message(f"🎉 You made it! {self.goal_minutes} min of writing. Your words are safe now.", SUCCESS)

    def save(self):
        content = self.text.get("1.0", "end-1c")
        path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile="my_writing.txt",
                                            filetypes=[("Text file", "*.txt")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write(content)
        except OSError as error:
            messagebox.showerror("Couldn't save", f"The file couldn't be saved:\n{error}")
            return
        self.show_message("Saved! Press New session to write something else.", SUCCESS)

    # ---------- THE ASH ANIMATION ----------
    def start_burning(self):
        """Copy every visible letter onto the canvas, clear the Text box,
        then burn the letters from the bottom of the page up."""
        self.state = "burning"
        self.set_enabled(self.save_button, False)
        self.update_idle_bar(IDLE_LIMIT)
        self.show_message("🔥 Too slow! Your words are turning to ash…", ACCENT)

        content = self.text.get("1.0", "end-1c")
        color = self.text.cget("fg")
        start = self.now()
        height = max(1, self.text.winfo_height())
        self.canvas.delete("all")
        self.letters = []

        for line_number, line in enumerate(content.split("\n"), start=1):
            for column, char in enumerate(line):
                if char.isspace():
                    continue
                box = self.text.bbox(f"{line_number}.{column}")
                if box is None:      # scrolled out of view, so nothing to animate
                    continue
                x, y, width, char_height = box
                item = self.canvas.create_text(x, y, text=char, font=FONT, fill=color, anchor="nw")
                # Lower letters burn first, with a little randomness so it flickers
                burn_at = start + (1 - y / height) * BURN_SWEEP + random.uniform(0, 0.25)
                self.letters.append({"id": item, "x": x + width / 2, "y": y + char_height / 2,
                                     "burn_at": burn_at, "glowing": False})

        self.letters.sort(key=lambda letter: letter["burn_at"])
        # Long texts get fewer particles per letter so the animation stays smooth
        self.particles_per_letter = max(0.3, min(3.0, MAX_PARTICLES / max(1, len(self.letters))))
        self.particles = []

        self.text.delete("1.0", "end")
        self.text.config(state="disabled", fg=TEXT)
        self.show_on_top(self.canvas)
        self.burn_frame()

    def spawn_particles(self, x, y):
        count = int(self.particles_per_letter)
        if random.random() < self.particles_per_letter - count:
            count += 1
        for _ in range(count):
            if len(self.particles) >= MAX_PARTICLES:
                return
            size = random.uniform(2, 5)
            color = random.choices(ASH_COLORS, weights=ASH_WEIGHTS)[0]
            px, py = x + random.uniform(-6, 6), y + random.uniform(-8, 8)
            item = self.canvas.create_oval(px, py, px + size, py + size, fill=color, outline="")
            self.particles.append({
                "id": item, "color": color, "age": 0.0, "step": 0,
                "life": random.uniform(0.8, 1.8),             # seconds until it fades out
                "speed_y": -random.uniform(0.8, 2.5),         # negative = floats UP like rising ash
                "sway_offset": random.uniform(0, math.pi * 2),
                "sway_speed": random.uniform(0.1, 0.25),
                "sway_amp": random.uniform(0.5, 1.5),
            })

    def burn_frame(self):
        if self.state != "burning":
            return
        now = self.now()

        # 1. Letters: glow orange, then crumble into particles
        still_burning = []
        for letter in self.letters:
            if now >= letter["burn_at"] + GLOW_TIME:
                self.canvas.delete(letter["id"])
                self.spawn_particles(letter["x"], letter["y"])
            else:
                if now >= letter["burn_at"] and not letter["glowing"]:
                    self.canvas.itemconfig(letter["id"], fill=GLOW)
                    letter["glowing"] = True
                still_burning.append(letter)
        self.letters = still_burning

        # 2. Particles: drift up with a sine-wave sway and fade into the background
        frame_seconds = FRAME_MS / 1000
        alive = []
        for p in self.particles:
            p["age"] += frame_seconds
            if p["age"] >= p["life"]:
                self.canvas.delete(p["id"])
                continue
            p["sway_offset"] += p["sway_speed"]
            dx = math.sin(p["sway_offset"]) * p["sway_amp"]
            self.canvas.move(p["id"], dx, p["speed_y"])
            # Fade in 8 steps, and only recolor when the step changes
            # (recoloring hundreds of particles every frame made long texts stutter)
            step = int(p["age"] / p["life"] * FADE_STEPS)
            if step != p["step"]:
                p["step"] = step
                self.canvas.itemconfig(p["id"], fill=blend(p["color"], SURFACE, step / FADE_STEPS))
            alive.append(p)
        self.particles = alive

        if self.letters or self.particles:
            self.window.after(FRAME_MS, self.burn_frame)
        else:
            self.done_burning()

    def stop_burning(self):
        self.canvas.delete("all")
        self.letters = []
        self.particles = []
        self.show_on_top(self.text)

    def done_burning(self):
        self.stop_burning()
        self.state = "ready"
        self.text.config(state="normal")
        self.text.focus_set()
        self.update_idle_bar(0)
        self.update_stats()
        self.show_message("Your words turned to ash. 🪦 Start typing to try again.", ACCENT)


if __name__ == "__main__":
    root = tk.Tk()
    app = DisappearingTextApp(root)
    root.geometry("900x650")
    root.mainloop()
