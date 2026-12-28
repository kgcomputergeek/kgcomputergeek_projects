# kgcomputergeek — Python Learning Projects

My work from the **100 Days of Code: The Complete Python Pro Bootcamp** course,
from beginner scripts up through Flask web apps.

## Featured

| Project | Day | What it is |
|---|---|---|
| [Portfolio Website](day83_files/) ([live site](https://kgreen-portfolio.onrender.com)) | 83 | Personal portfolio built with Flask + Bootstrap, with an "Avid Reader" bookshelf and a working contact form |
| [Tic Tac Toe](day84_files/) | 84 | Terminal game: 2 players or vs. an unbeatable minimax computer |
| [Image Watermarker](day85_files/) | 85 | Tkinter desktop app: add a text watermark to any image, with live preview |
| [Typing Speed Test](day86_files/) | 86 | Tkinter app: 60-second WPM test with live color feedback and a saved high score |
| [Breakout](day87_files/) | 87 | Turtle arcade game: paddle, ball, and 152 multi-hit bricks, with lives, pause, and a saved high score |
| [Cafe & Wifi Website](day88_files/) ([live site](https://kgreen-cafe-wifi.onrender.com)) | 88 | Flask + SQLite site listing laptop-friendly London cafes, with filters, an add form, and a JSON API |
| [HazLo Listas!](day89_files/) ([live site](https://kgreen-todo.onrender.com)) | 89 | Flask + SQLAlchemy to-do lists: private links, due dates with overdue badges, filters |
| [Disappearing Text](day90_files/) | 90 | Tkinter writing app: stop typing for 5 seconds and your words burn into an ash-and-ember animation |
| [PDF to Audiobook](day91_files/) | 91 | Tkinter app: reads a PDF aloud with your computer's own voices, with speed controls, sentence highlighting, and save-to-audio |
| [Color Palette Generator](day92_files/) | 92 | Tkinter app: finds an image's 10 most common colors with KMeans, click-to-copy HEX codes, and complementary colors |
| [Book Scraper](day93_files/) | 93 | Scrapy spider that collects 1,000 books (price, rating, stock, category) into a CSV, plus a pandas report |
| [Dino Bot](day94_files/) | 94 | Bot that plays the Chrome T-Rex game by reading its pixels (Selenium + OpenCV), with a pygame "robot vision" window |
| [Lipstick Invaders](day95_files/) | 95 | pygame space shooter with my own art and sounds: marching alien formation, crumbling barriers, bonus ship, and a Top 5 scoreboard |
| [Producer's Toolkit](day96_files/) ([live site](https://kgreen-producer-toolkit.onrender.com)) | 96 | Flask website + JSON API on the iTunes Search API: listens to any song's preview to estimate its key, BPM and chords, plus music-theory tools for producers and a K-pop corner |
| [Music Store](day97_files/) ([live site](https://kgreen-music-store.onrender.com)) | 97 | My portfolio site with a music production store added: cart, accounts (Flask-Login), and Stripe Checkout in test mode |
| [New Release Radar](day98_files/) | 98 | Weekly automation (GitHub Actions): finds new K-pop releases on iTunes, analyzes each with my Day 96 API, and emails me a key/BPM/chords digest |
| [Space Race Analysis](day99_files/) | 99 | Notebook (pandas + Plotly): 4,300+ launches since 1957, the Cold War race, costs, failure rates, plus launches up to 2026 from the Launch Library 2 API |
| [Fatal Force Analysis](day100_files/) | 100 | Notebook (pandas + Plotly + Seaborn): Washington Post police-shootings data combined with US Census poverty, education and race data |

## Course progress challenging but worth it

| Days | Topics | Where to look |
|---|---|---|
| 1–10 | Variables, conditionals, loops, functions, dictionaries | Top-level `.py` files (`tip-calculator.py`, `treasure-island.py`, `Day5-Password Generator.py`, …) and `day10-*` |
| 11–20 | Blackjack, debugging, higher/lower game, coffee machine, OOP, Turtle graphics | `Capstone1-Blackjack_files/`, `day13-*`, `day14-…` through `day20_files/` |
| 21–30 | Snake game, file handling, CSV / pandas, Tkinter GUIs, exception handling | `day21_files/` through `day30_files/` |
| 83 | Portfolio website (Flask) | [`day83_files/`](day83_files/) |
| 84 | Tic Tac Toe (terminal game + minimax AI) | [`day84_files/`](day84_files/) |
| 85 | Image watermarking desktop app (Tkinter + Pillow) | [`day85_files/`](day85_files/) |
| 86 | Typing speed test (Tkinter) | [`day86_files/`](day86_files/) |
| 87 | Breakout game (Turtle) | [`day87_files/`](day87_files/) |
| 88 | Cafe & Wifi website (Flask + SQLite, on Render) | [`day88_files/`](day88_files/) |
| 89 | HazLo Listas! to-do list website (Flask + SQLAlchemy, on Render) | [`day89_files/`](day89_files/) |
| 90 | Disappearing text writing app (Tkinter + Canvas animation) | [`day90_files/`](day90_files/) |
| 91 | PDF to audiobook converter (Tkinter + pyttsx3 + pypdf) | [`day91_files/`](day91_files/) |
| 92 | Image color palette generator (Tkinter + KMeans + artutils) | [`day92_files/`](day92_files/) |
| 93 | Custom web scraper (Scrapy + pandas) | [`day93_files/`](day93_files/) |
| 94 | Automating the Google Dinosaur Game (Selenium + OpenCV + pygame) | [`day94_files/`](day94_files/) |
| 95 | Space Invaders game (pygame) | [`day95_files/`](day95_files/) |
| 96 | Custom API based website (Flask + iTunes API + numpy audio analysis) | [`day96_files/`](day96_files/) |
| 97 | Online shop (Flask + Flask-Login + SQLAlchemy + Stripe Checkout) | [`day97_files/`](day97_files/) |
| 98 | Custom automation (iTunes API + my Producer's Toolkit API + GitHub Actions) | [`day98_files/`](day98_files/) |
| 99 | Analyse and visualise the Space Race (pandas + Plotly, Colab notebook) | [`day99_files/`](day99_files/) |
| 100 | Analyse deaths involving police in the US (pandas + Plotly + Seaborn, Colab notebook) | [`day100_files/`](day100_files/) |

More days will be added as I complete and clean them up.

## Running a project

Most projects are single Python files:

```bash
python3 "tip-calculator.py"
```

Flask projects (like Day 83) have their own `requirements.txt`. See the README in
that folder for setup steps.
