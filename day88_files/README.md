# Day 88 — Cafe & Wifi Website

A Flask website that lists **laptop-friendly cafes in London**: places with Wi-Fi,
power sockets, and room to work. It uses the course's `cafes.db` (21 cafes), the same
data as the Day 66 cafe API.

**Live site:** https://kgreen-cafe-wifi.onrender.com
*(free hosting: the first visit after ~15 minutes idle takes 30–60 seconds to wake up)*

<img src="added%20cafe%20-%20FILTER-local%20cafe.jpeg" alt="Cafe card for FILTER-Coffee Parlor, added through the form" width="320">

*A cafe I added with the **Add a cafe** form: all four amenities checked, and the
"No photo available" picture filling in for the photo.*

## Features

| Feature | Details |
|---|---|
| Cafe cards | Photo, neighborhood, seats, coffee price, and an **Open in Maps** button |
| Amenity tags | ✓ / ✗ for Wi-Fi, power sockets, OK for calls, and toilet. Shown with symbols *and* color, not color alone |
| Filters | Search by name, pick a neighborhood, and tick "must have" amenities. Filters are in the URL, so a filtered view can be bookmarked or shared |
| Add a cafe | A form with validation: required fields, real web links only, a price like £2.50, no duplicate names |
| Delete a cafe | Needs the **admin key**, so random visitors can't wipe the list |
| Missing photos | 5 of the starter photo links are dead, so those cards show a "No photo available" picture instead of a broken image |
| JSON API | [`/api/cafes`](https://kgreen-cafe-wifi.onrender.com/api/cafes) returns every cafe (the filters work here too, e.g. `/api/cafes?has=wifi&has=sockets`). `/api/cafes/1` returns one cafe |
| Accessible colors | Every text color passes WCAG AA contrast (4.5:1 or higher). Keyboard focus is clearly outlined |

## Run it locally

```bash
cd day88_files
pip install -r requirements.txt
python3 main.py
```

Then open http://127.0.0.1:5001

To try deleting, set an admin key first:

```bash
ADMIN_KEY=pick-a-password python3 main.py
```

Without `ADMIN_KEY`, deleting is turned off.

## How it works

| Part | What it does |
|---|---|
| `main.py` | The Flask app: database model, forms, and routes |
| `Cafe` model | Matches the `cafe` table in `cafes.db` (Flask-SQLAlchemy) |
| `CafeForm` / `DeleteForm` | Flask-WTF forms. They validate input and add a hidden **CSRF token**, so other websites can't submit forms on your behalf |
| `/` | Lists cafes. `filtered_cafes()` builds the database query from the filters in the URL |
| `/add` | Shows the form (GET) and saves a new cafe (POST) |
| `/cafe/<id>/delete` | POST only. Checks the admin key, then deletes |
| `/api/cafes` | Same data as JSON |
| `instance/cafes.db` | On first run, the app **copies** `cafes.db` into `instance/` and works on the copy, so the original starter data in git never changes |
| `templates/` | Jinja pages built on Bootstrap 5 (`base.html` has the nav and footer) |
| `static/styles.css` | The coffee color theme |

### Hosting on Render

The site runs on Render's free plan as a second service in the repo's `render.yaml`
Blueprint (next to the Day 83 portfolio). The free plan has no permanent disk, so cafes added
on the live site **reset to the starter 21** whenever the service restarts or redeploys.
That's fine for a demo. A real site would use a hosted database like PostgreSQL.

## Issues I ran into (and how I fixed them)

| Issue | Cause | Fix |
|---|---|---|
| **Broken images on 5 cafe cards** | Those photo links in `cafes.db` are dead now (404 Not Found / 403 Forbidden) | If an image fails to load, `onerror` swaps in a "No photo available" picture (`static/cafe-placeholder.svg`). `referrerpolicy="no-referrer"` also helps with sites that block hotlinking |
| **Seat counts didn't match**: "0 - 10" and "0-10" | Inconsistent typing in the starter data | Cleaned the data to "0-10", and the Add form uses a dropdown so new cafes always match |
| **The app crashed (500 error) when the coffee price was left blank** | Blank optional fields can come through as `None`, and `None.strip()` fails | `(form.coffee_price.data or "").strip()` |
| **A link like `javascript:alert(1)` passed the URL check** | WTForms' `URL()` validator accepts any scheme, and a `javascript:` link runs code when clicked | Added a `web_link` check: links must start with `http://` or `https://` |
| **Anyone could delete every cafe** | A delete button with no protection | Deleting needs an admin key (stored as the `ADMIN_KEY` environment variable, never in the code), only works by POST, and is CSRF-protected. Keys are compared with `hmac.compare_digest` |
| **Adding a cafe locally changed `cafes.db` in git** | The app wrote straight into the committed starter file | The app copies it to `instance/cafes.db` (gitignored) and works on the copy |
| **VS Code showed `';' expected` errors in `index.html`** | Jinja's `{{ url_for(...) }}` was inside the image's `onerror="..."` JavaScript, and VS Code checks that as JavaScript | Moved the Jinja part into a `data-fallback` attribute. `onerror` reads it with plain JavaScript: `this.src = this.dataset.fallback` |
| **Duplicate cafes** ("Social" vs "social") | The database's UNIQUE rule is case-sensitive | Check for an existing name, ignoring case, before saving |

## Resources I used

- [GeeksforGeeks — Project idea: CafeWifi](https://www.geeksforgeeks.org/mongodb/project-idea-cafewifi/)
- [cm-web.dev — Café Wifi Finder web app](https://www.cm-web.dev/posts/caf%C3%A9-wifi-finder-web-app)
- [Flask-SQLAlchemy docs](https://flask-sqlalchemy.readthedocs.io/)
- [Flask-WTF docs](https://flask-wtf.readthedocs.io/)
- [Bootstrap 5](https://getbootstrap.com/)
