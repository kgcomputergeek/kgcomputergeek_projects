# Day 83 — Portfolio Website

A personal portfolio site built with **Flask** and the BootstrapMade "iPortfolio"
template. It has four pages:

- **Home**: intro and a list of my projects
- **About**: background and skills
- **Reading**: an "Avid Reader" bookshelf, with filter tabs for each category
- **Contact**: a contact form that emails me (via Gmail SMTP)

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

Create a `creds.env` file next to `main.py` (it is git-ignored, so it never gets committed):

```
EMAIL=your_email@gmail.com
EMAIL_PASSWORD=your_gmail_app_password
SECRET_KEY=any_long_random_string
```

Without this file the site still works. The contact form just shows a
"not set up yet" message.

## Run it in Google Colab

Open `portfolio-website-colab/Day83_Portfolio_Website.ipynb` in Colab and run all cells.
`build_notebook.py` regenerates the notebook from the Flask app if you change it.

## Deploy it (Render)

The repo root contains a `render.yaml` that deploys this app. See the main
[README](../README.md) or the steps in `render.yaml`.
