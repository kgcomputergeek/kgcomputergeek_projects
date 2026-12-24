"""
Day 86: Typing Speed Test

A Tkinter desktop app that measures how fast you type.

How it works:
    - Random words appear in the box. Type them, pressing SPACE after each word.
    - The 60-second timer starts on your first keypress.
    - Each word turns green (correct) or red (wrong) as you go.
    - When time runs out you get your WPM (words per minute) and accuracy.
    - Your best score is saved to high_score.txt.

How to run:
    python3 typing_speed_test.py

sources i've used
https://www.youtube.com/watch?v=0KARw6R2Jlk
https://www.youtube.com/watch?v=e2TF8upUjPg
https://www.geeksforgeeks.org/python/how-to-test-typing-speed-using-python/
"""

import random
import tkinter as tk
from pathlib import Path

TEST_SECONDS = 60
WORDS_PER_TEST = 150          # more than anyone can type in a minute
HIGH_SCORE_FILE = Path(__file__).resolve().parent / "high_score.txt"

# Colors - every widget sets these explicitly, so the app looks the same in
# macOS Light AND Dark Mode (otherwise Tkinter borrows Dark Mode's white text).
# Each text/background pair passes WCAG AA contrast (4.5:1 or higher).
BG = "#ffffff"          # window background
BOX_BG = "#f2f2f2"      # word box background
TEXT = "#1f1f1f"        # main text (16.5:1 on white)
MUTED = "#595959"       # secondary text (7.0:1 on white)
GREEN = "#1b6e34"       # correct word (5.6:1 on the word box)
RED = "#b3261e"         # wrong word / typo / last 10 seconds (5.8:1)
HIGHLIGHT = "#ffd84d"   # current word background (text on it: 11.9:1)

# Common English words to build tests from (a new random mix every round).
WORD_BANK = """
the be to of and a in that have it for not on with he as you do at this but his by
from they we say her she or an will my one all would there their what so up out if
about who get which go me when make can like time no just him know take people into
year your good some could them see other than then now look only come its over think
also back after use two how our work first well way even new want because any these
give day most us is was are been has had were said did made find here thing many
great where through long down should own world still last while might another must
life part school place week case point home water room mother area money story fact
month lot right study book eye job word business issue side kind head house service
friend father power hour game line end member law car city community name president
team minute idea kid body information back parent face others level office door health
person art war history party result change morning reason research girl guy moment air
teacher force education foot boy age policy music market sense nation plan college
""".split()


# ---------------------------------------------------------------------------
# SCORING (no window code here, so it's easy to understand and test)
# WPM = correctly typed words per minute.
# Accuracy = correct words / all words typed.
# ---------------------------------------------------------------------------
def calculate_results(correct_words, typed_words, seconds):
    minutes = seconds / 60
    wpm = round(correct_words / minutes) if minutes > 0 else 0
    accuracy = round(correct_words / typed_words * 100) if typed_words else 0
    return wpm, accuracy


def load_high_score():
    try:
        return int(HIGH_SCORE_FILE.read_text())
    except (FileNotFoundError, ValueError):
        return 0


def save_high_score(score):
    HIGH_SCORE_FILE.write_text(str(score))


# ---------------------------------------------------------------------------
# THE WINDOW
# ---------------------------------------------------------------------------
class TypingTest:
    def __init__(self, window):
        self.window = window
        self.window.title("Typing Speed Test")
        self.window.config(padx=20, pady=20, bg=BG)

        # R0: timer, live stats, high score
        self.timer_label = tk.Label(window, font=("Arial", 24, "bold"), bg=BG, fg=TEXT)
        self.timer_label.grid(row=0, column=0, sticky="w")
        self.stats_label = tk.Label(window, font=("Arial", 14), bg=BG, fg=TEXT)
        self.stats_label.grid(row=0, column=1)
        self.high_label = tk.Label(window, font=("Arial", 14), bg=BG, fg=MUTED)
        self.high_label.grid(row=0, column=2, sticky="e")

        # R1: the words to type (read-only text box so we can color words)
        self.text_box = tk.Text(window, height=6, width=60, wrap="word",
                                font=("Arial", 18), padx=10, pady=10,
                                bg=BOX_BG, fg=TEXT, relief="flat",
                                highlightthickness=0)
        self.text_box.grid(row=1, column=0, columnspan=3, pady=15)
        self.text_box.tag_config("current", background=HIGHLIGHT, foreground=TEXT)
        self.text_box.tag_config("correct", foreground=GREEN)
        self.text_box.tag_config("wrong", foreground=RED)

        # R2: where you type
        self.entry = tk.Entry(window, font=("Arial", 18), width=30, justify="center",
                              bg="#ffffff", fg=TEXT, insertbackground=TEXT,   # insertbackground = cursor color
                              disabledbackground=BOX_BG, disabledforeground=MUTED,
                              highlightthickness=2, highlightcolor=TEXT, highlightbackground=MUTED)
        self.entry.grid(row=2, column=0, columnspan=3)
        self.entry.bind("<KeyPress>", self.on_keypress)
        self.entry.bind("<space>", self.on_space)

        # R3: messages + restart
        self.message = tk.Label(window, font=("Arial", 14), bg=BG, fg=TEXT)
        self.message.grid(row=3, column=0, columnspan=3, pady=10)
        tk.Button(window, text="Restart", command=self.reset,
                  fg=TEXT, highlightbackground=BG).grid(row=4, column=0, columnspan=3)

        self.timer_id = None
        self.reset()

    def reset(self):
        """Start a fresh test with a new set of random words."""
        if self.timer_id:                      # stop a timer that's still running
            self.window.after_cancel(self.timer_id)
            self.timer_id = None

        self.words = [random.choice(WORD_BANK) for _ in range(WORDS_PER_TEST)]
        self.word_index = 0                    # which word you're on
        self.correct = 0
        self.typed = 0
        self.time_left = TEST_SECONDS
        self.started = False

        # Put the words in the text box and remember where each one sits,
        # so we can color it later. "1.0+5c" means "5 characters from the start".
        self.text_box.config(state="normal")
        self.text_box.delete("1.0", "end")
        self.positions = []
        offset = 0
        for word in self.words:
            self.positions.append((f"1.0+{offset}c", f"1.0+{offset + len(word)}c"))
            offset += len(word) + 1            # +1 for the space between words
        self.text_box.insert("1.0", " ".join(self.words))
        self.text_box.config(state="disabled") # read-only
        self.highlight_current()

        self.entry.config(state="normal", fg=TEXT)
        self.entry.delete(0, "end")
        self.entry.focus_set()
        self.timer_label.config(text=f"{TEST_SECONDS}s", fg=TEXT)
        self.stats_label.config(text="WPM: 0   Accuracy: 0%")
        self.high_label.config(text=f"Best: {load_high_score()} WPM")
        self.message.config(text="Start typing to begin. Press SPACE after each word.", fg=MUTED)

    def highlight_current(self):
        self.text_box.tag_remove("current", "1.0", "end")
        start, end = self.positions[self.word_index]
        self.text_box.tag_add("current", start, end)
        self.text_box.see(end)                 # scroll so the current word is visible

    def on_keypress(self, event):
        # The first key you press starts the clock.
        if not self.started and event.keysym != "space":
            self.started = True
            self.message.config(text="")
            self.tick()
        # Turn the typed text red as soon as it stops matching the word.
        self.window.after(1, self.check_partial)

    def check_partial(self):
        typed = self.entry.get().strip()
        target = self.words[self.word_index]
        self.entry.config(fg=TEXT if target.startswith(typed) else RED)

    def on_space(self, event):
        typed = self.entry.get().strip()
        self.entry.delete(0, "end")
        if not typed or not self.started:      # ignore extra spaces
            return "break"

        start, end = self.positions[self.word_index]
        if typed == self.words[self.word_index]:
            self.correct += 1
            self.text_box.tag_add("correct", start, end)
        else:
            self.text_box.tag_add("wrong", start, end)
        self.typed += 1
        self.word_index += 1

        # Live stats. WPM swings wildly in the first few seconds (3 quick
        # words in 1 second = "180 WPM"), so wait 5 seconds before showing it.
        elapsed = TEST_SECONDS - self.time_left
        wpm, accuracy = calculate_results(self.correct, self.typed, max(elapsed, 1))
        wpm_text = wpm if elapsed >= 5 else "--"
        self.stats_label.config(text=f"WPM: {wpm_text}   Accuracy: {accuracy}%")

        if self.word_index == len(self.words):   # typed every word!
            self.finish()
        else:
            self.highlight_current()
        return "break"                          # stop the space from going into the box

    def tick(self):
        """Count down one second at a time using after() (not time.sleep,
        which would freeze the window)."""
        self.timer_label.config(text=f"{self.time_left}s",
                                fg=RED if self.time_left <= 10 else TEXT)
        if self.time_left == 0:
            self.finish()
            return
        self.time_left -= 1
        self.timer_id = self.window.after(1000, self.tick)

    def finish(self):
        if self.timer_id:
            self.window.after_cancel(self.timer_id)
            self.timer_id = None
        self.entry.config(state="disabled")
        self.text_box.tag_remove("current", "1.0", "end")

        elapsed = TEST_SECONDS - self.time_left
        wpm, accuracy = calculate_results(self.correct, self.typed, max(elapsed, 1))
        self.stats_label.config(text=f"WPM: {wpm}   Accuracy: {accuracy}%")

        result = f"You typed {wpm} WPM with {accuracy}% accuracy."
        if wpm > load_high_score():
            save_high_score(wpm)
            self.high_label.config(text=f"Best: {wpm} WPM")
            result = "New high score! 🎉 " + result
        # The average typist is around 40 WPM (from the assignment).
        if wpm >= 40:
            result += "  That's above average!"
        self.message.config(text=result + "  Press Restart to try again.", fg=TEXT)


if __name__ == "__main__":
    root = tk.Tk()
    TypingTest(root)
    root.mainloop()
