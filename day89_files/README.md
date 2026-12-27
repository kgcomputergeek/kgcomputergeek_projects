# Day 89 — HazLo Listas!

A to-do list website built with **Flask + SQLAlchemy**. Like [flask.io](https://flask.io/new),
there's no sign-up: every list gets its own private link, so visitors never see each
other's tasks.

**The name:** Spanish for fun. *Hazlo* means "do it", and *listas* means "lists" (and
*¡Listo!*, which shows when every task is done, means "done!").

**Live site:** https://kgreen-todo.onrender.com
*(free hosting: the first visit after ~15 minutes idle takes 30–60 seconds to wake up)*

<!-- Screenshot: add one here, e.g. ![To-do list screenshot](screenshot.png) -->

## Features

| Feature | Details |
|---|---|
| Private lists | **Start a new list** makes a list with a random link like `/list/8-FCD03KPx0`. Bookmark it to come back |
| Sample list | **Try a sample list** fills in a few example tasks to play with |
| Tasks | Add a task with an optional **due date**, check it off (crossed out), or delete it |
| Due-date badges | **Overdue** (red), **Due today** (yellow), and upcoming dates (blue), with words, not just color |
| Smart order | Unfinished tasks first, soonest due date at the top. Finished tasks drop to the bottom |
| Filters | All / To do / Done tabs |
| Clear finished | Removes every checked-off task in one click |
| Rename | Click the list's title to rename it |
| Recent lists | The home page remembers your last 5 lists (saved in your browser's cookie, not shared) |
| Accessible | Every text color passes WCAG AA contrast (4.5:1+). Buttons have screen-reader labels like "Mark done: Buy milk", and keyboard focus is outlined |

## Run it locally

```bash
cd day89_files
pip install -r requirements.txt
python3 main.py
```

Then open http://127.0.0.1:5002

## How it works

| Part | What it does |
|---|---|
| `TodoList` model | A list: its random `slug` (the private link), title, and its tasks |
| `Task` model | Text, done or not, optional due date. `ForeignKey` links each task to its list |
| `cascade="all, delete-orphan"` | Deleting a list deletes its tasks too |
| `secrets.token_urlsafe(8)` | Makes each list's random link (about 18 billion billion possibilities, so links can't be guessed) |
| `get_task()` | Checks that a task belongs to the list in the URL before changing it |
| Flask-WTF | Validates the forms and adds a **CSRF token** to every button, so other websites can't click them for you |
| `session["recent"]` | Your recent lists, stored in Flask's signed session cookie |
| `instance/todo.db` | The SQLite database, created automatically on first run (gitignored) |
| Every change is a POST | Then a redirect back to the list (the *Post/Redirect/Get* pattern), so refreshing the page never adds a task twice |

The site works without any JavaScript. Even renaming uses a plain HTML `<details>` element.

### Hosting on Render

A third service in the repo's `render.yaml` Blueprint. The free plan has no permanent disk,
so lists are **wiped when the service restarts or redeploys**. Fine for a demo. A real
app would use a hosted database like PostgreSQL.

## Issues I ran into (and how I fixed them)

| Issue | Cause | Fix |
|---|---|---|
| **One shared list on a public site** would let every visitor see and edit everyone's tasks | A basic to-do app has a single list | Each list gets its own random, unguessable link, like flask.io. No accounts needed |
| **Tasks due today would show "Overdue" every evening** on the live site | Render's servers run on UTC. At 6:30 PM in Chicago it's already the next day in UTC | Set `TZ=America/Chicago` in `render.yaml`, so "today" means Central time |
| **Someone could change another list's task** by putting its number in their own list's URL | Tasks were looked up by id only | `get_task()` returns 404 unless the task belongs to that list |
| **Refreshing the page could re-add a task** | The browser re-sends the last form | Every action redirects after saving (Post/Redirect/Get) |
| **Checking off a task jumped back to the "All" tab** | Redirects didn't remember the filter | Each form passes `show=` along, and the redirect keeps it |
| **Due dates could crash on Windows** | `strftime("%-d")` (day without a leading zero) only works on Mac/Linux | Use `due.day` instead |
| **Very long tasks stretched the page sideways** | Long words don't wrap by default | CSS `overflow-wrap: anywhere`, plus a 200-character limit |

## Resources I used

- [YouTube: Flask to-do app](https://www.youtube.com/watch?v=4kD-GRF5VPs)
- [tichung.com — Flask tutorial](https://tichung.com/blog/2021/20200323_flask/)
- [Pusher — Build a to-do app with Flask](https://pusher.com/tutorials/todo-app-flask/)
- [Flask-SQLAlchemy docs](https://flask-sqlalchemy.readthedocs.io/)
- [flask.io](https://flask.io/new) (inspiration from the assignment)
