from flask import Flask, render_template, request
from dotenv import load_dotenv
from pathlib import Path
import os
import secrets
import smtplib
from email.message import EmailMessage
import requests

'''
Day 83 - Portfolio Website
---------------------------
Built reusing the format & features from Day 65/67 (the BootstrapMade "iPortfolio"
template running on Flask), reinterpreted as a personal portfolio.

Make sure the required packages are installed:
    pip3 install -r requirements.txt   (macOS)
    python -m pip install -r requirements.txt   (Windows)

Optional: to enable the contact form email, create a creds.env file next to this
file (or set these as environment variables on your host, e.g. Render):
    EMAIL=your_email@gmail.com          (where contact messages are delivered)

  then EITHER (recommended, and required on Render's free plan):
    RESEND_API_KEY=re_xxxxxxxx          (free key from https://resend.com)
  OR (works locally; Render's free plan blocks SMTP):
    EMAIL_PASSWORD=your_gmail_app_password

    SECRET_KEY=any_long_random_string   (optional)
'''

# creds.env sits next to this file (same pattern as day60 / day67).
script_dir = Path(__file__).resolve().parent
load_dotenv(script_dir / "creds.env")

app = Flask(__name__)
# Never hard-code a secret key in source control - read it from creds.env,
# or fall back to a random one generated each time the app starts.
app.config['SECRET_KEY'] = os.environ.get("SECRET_KEY", secrets.token_hex(32))


# ---------------------------------------------------------------------------
# PROJECTS  -  listed by name only (no photos / no code snippets).
# Add or remove projects by editing this list.
# ---------------------------------------------------------------------------
PROJECTS = [
    {"name": "Recipe Recommender", "tagline": "Suggests recipes based on the ingredients you have."},
    {"name": "Morse Code Word Translator", "tagline": "Converts plain text to and from Morse code."},
    {"name": "Flash Card Generator", "tagline": "Study tool that builds and quizzes you with flash cards."},
    # Add more of your projects here, e.g.:
    # {"name": "Blackjack Game", "tagline": "Command-line casino classic."},
    # {"name": "Coffee Machine", "tagline": "Simulated coffee machine with resource tracking."},
]


# ---------------------------------------------------------------------------
# READING  -  "Avid Reader" bookshelf, organised by category.
# Just paste your book titles into the lists below. Each book is a dict:
#   {"title": "Book Title", "author": "Author Name"}
# "author" is optional - leave it as "" if you don't want to show one yet.
# The "id" is used for the filter tabs on the Reading page - don't change those.
# ---------------------------------------------------------------------------
BOOK_CATEGORIES = [
    {
        "id": "scifi",
        "label": "Sci-Fi / Dystopian Fiction",
        "books": [
            {"title": "In the Algorithm We Trust", "author": "Ryan David Ginsberg"},
            {"title": "Dry", "author": "Neal & Jarrod Shusterman"},
            {"title": "Kindred", "author": "Octavia Butler"},
        ],
    },
    {
        "id": "nonfiction",
        "label": "Non-Fiction",
        "books": [
            {"title": "One Day, Everyone Will Have Always Been Against This", "author": "Omar El-Akkad"},
            {"title": "We Could Not Fail: The First African-Americans in the Space Program", "author": "Richard Paul & Stephen Moss"},
            {"title": "The Kingdom, the Power, and the Glory: American Evangelicals in an Age of Extremism", "author": "Tim Alberta"},
        ],
    },
    {
        "id": "fiction",
        "label": "Fiction / YA Fiction",
        "books": [
            {"title": "Girls Like Girls", "author": "Hayley Kiyoko"},
            {"title": "The Fault in Our Stars", "author": "John Green"},
            {"title": "Turtles All the Way Down", "author": "John Green"},
        ],
    },
    {
        "id": "christian",
        "label": "Christian / Self-Help",
        "books": [
            {"title": "The Ruthless Elimination of Hurry", "author": "John Mark Comer"},
            {"title": "Hell Bent", "author": "Brian Wrecker"},
            {"title": "Master of One", "author": "Jordan Raynor"},
        ],
    },
    {
        "id": "business",
        "label": "Business / Entrepreneurial",
        "books": [
            {"title": "Your Next Five Moves", "author": "Patrick Bet-David"},
            {"title": "The Lean Startup", "author": "Eric Ries"},
            {"title": "The Steve Jobs Way", "author": "Jay Elliot"},
        ],
    },
]


@app.route('/')
def home():
    return render_template(
        "index.html",
        projects=PROJECTS,
        body_class="index-page",
    )


@app.route("/about")
def about():
    return render_template("about.html", body_class="starter-page-page")


@app.route("/reading")
def reading():
    return render_template(
        "reading.html",
        categories=BOOK_CATEGORIES,
        body_class="starter-page-page",
    )


def send_via_resend(to_addr, subject, body, reply_to):
    """Send through Resend's web API (plain HTTPS - works on Render's free plan,
    which blocks the SMTP email ports)."""
    response = requests.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {os.environ['RESEND_API_KEY']}"},
        json={
            # Until you verify your own domain with Resend, mail must come from
            # onboarding@resend.dev and can only go to your Resend sign-up email.
            "from": os.environ.get("RESEND_FROM", "Portfolio Contact Form <onboarding@resend.dev>"),
            "to": [to_addr],
            "subject": subject,
            "text": body,
            "reply_to": reply_to,
        },
        timeout=10,
    )
    response.raise_for_status()


def send_via_gmail(to_addr, subject, body, reply_to):
    """Send through Gmail SMTP (handy when running locally)."""
    password = os.environ["EMAIL_PASSWORD"]

    # EmailMessage handles non-ASCII text (emoji, accents) and strips newlines
    # out of header values, so a visitor can't inject extra email headers.
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = to_addr
    msg["To"] = to_addr
    msg["Reply-To"] = reply_to
    msg.set_content(body)

    # timeout=10 so a blocked/unreachable server fails fast instead of hanging.
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=10) as connection:
        connection.starttls()
        connection.login(user=to_addr, password=password)
        connection.send_message(msg)


def send_contact_email(name, email, phone, subject, message):
    to_addr = os.environ["EMAIL"]  # where contact messages are delivered
    full_subject = f"Portfolio contact: {subject}"
    body = f"Name: {name}\nEmail: {email}\nPhone: {phone}\n\n{message}"

    if os.environ.get("RESEND_API_KEY"):
        send_via_resend(to_addr, full_subject, body, reply_to=email)
    else:
        send_via_gmail(to_addr, full_subject, body, reply_to=email)


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        try:
            send_contact_email(
                name=request.form.get("name", ""),
                email=request.form.get("email", ""),
                phone=request.form.get("phone", ""),
                subject=request.form.get("subject", ""),
                message=request.form.get("message", ""),
            )
        except KeyError as missing:
            # EMAIL (or EMAIL_PASSWORD / RESEND_API_KEY) isn't configured
            app.logger.error("Contact form not configured - missing environment variable %s", missing)
            error = "The contact form isn't set up yet. Please email me directly instead."
            return render_template("contact.html", body_class="starter-page-page", msg_sent=False, error=error)
        except (smtplib.SMTPException, requests.RequestException, OSError, ValueError) as exc:
            # Log the real reason (shows up in Render's "Logs" tab). For Resend,
            # its JSON reply explains exactly what it rejected.
            details = getattr(getattr(exc, "response", None), "text", "")
            method = "Resend" if os.environ.get("RESEND_API_KEY") else "Gmail SMTP"
            app.logger.error("Contact email failed via %s: %r %s", method, exc, details)
            error = "Sorry, your message couldn't be sent right now. Please try again later."
            return render_template("contact.html", body_class="starter-page-page", msg_sent=False, error=error)
        return render_template("contact.html", body_class="starter-page-page", msg_sent=True)
    return render_template("contact.html", body_class="starter-page-page", msg_sent=False)


if __name__ == "__main__":
    app.run(debug=True, port=5002)
