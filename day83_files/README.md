# Day 83 — Portfolio Website

**Live site:** https://kgreen-portfolio.onrender.com
*(Hosted on Render's free plan. If it's been idle, the first load takes ~30–60 seconds to wake up.)*

A personal portfolio site built with **Flask** and the BootstrapMade "iPortfolio"
template. It has four pages:

- **Home**: intro and a list of my projects
- **About**: background and skills
- **Reading**: an "Avid Reader" bookshelf, with filter tabs for each category
- **Contact**: a contact form that emails me (via Resend, with Gmail SMTP as a local fallback)

## Folders

| Folder | What's in it |
|---|---|
| [`portfolio-website/`](portfolio-website/) | The Flask app (`main.py`, `templates/`, `static/`) |
| [`portfolio-website-colab/`](portfolio-website-colab/) | A Google Colab notebook version that runs the whole site without installing anything locally |

## Run it locally

```bash
cd day83_files/portfolio-website
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Then open http://127.0.0.1:5002.

### Optional: enable the contact form

Create a `creds.env` file next to `main.py` (it is git-ignored, so it never gets committed).
`EMAIL` is where messages are delivered. Then pick one way to send:

```
EMAIL=your_email@gmail.com

# Option A: Resend (free, works everywhere including Render's free plan)
RESEND_API_KEY=re_xxxxxxxx

# Option B: Gmail SMTP (works locally; blocked on Render's free plan)
EMAIL_PASSWORD=your_16_char_gmail_app_password

SECRET_KEY=any_long_random_string
```

If `RESEND_API_KEY` is set, it's used; otherwise the app falls back to Gmail.
Without this file the site still works. The contact form just shows a
"not set up yet" message.

**Resend setup:** sign up free at https://resend.com, create an API key, and use
the same email you signed up with as `EMAIL`. (Until you verify your own domain,
Resend only delivers to your sign-up email, which is exactly what a contact form needs.)
Simple & straight to the point, right? This is so cool btw!

> **Tip:** make sure you copy and save your API key right away. Resend only shows
> it once, and you'll never see it again after you close that screen.

## Run it in Google Colab

Open `portfolio-website-colab/Day83_Portfolio_Website.ipynb` in Colab and run all cells.
`build_notebook.py` regenerates the notebook from the Flask app if you change it.

## Deploy it (Render)

The repo root contains a [`render.yaml`](../render.yaml) that deploys this app on
Render's free plan. Sign in to https://render.com with GitHub, choose
**New → Blueprint**, pick this repo, and fill in `EMAIL` and `RESEND_API_KEY`
when prompted. The free plan sleeps after ~15 minutes idle, so the first visit
after that takes ~30–60 seconds to load.
