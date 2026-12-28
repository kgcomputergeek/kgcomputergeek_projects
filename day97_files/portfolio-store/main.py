from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timezone
from urllib.parse import urlparse
from dotenv import load_dotenv
from pathlib import Path
import os
import secrets
import smtplib
from email.message import EmailMessage
import requests
import stripe

from products import PRODUCTS, MAX_QUANTITY, money

'''
Day 97 - An Online Shop
------------------------
My Day 83 portfolio website, cloned, with a music production store added:
  - Store page with 4 products (tones, theme songs, short and medium songs)
  - Cart (add, change how many, remove), saved in the visitor's session
  - Register / log in / log out (Flask-Login, passwords hashed with Werkzeug)
  - Checkout with Stripe Checkout (TEST MODE ONLY - this app refuses live keys)
  - "My orders" page, where a buyer describes what they want made

Day 83 notes (still true):
Built reusing the format & features from Day 65/67 (the BootstrapMade "iPortfolio"
template running on Flask), reinterpreted as a personal portfolio.

Make sure the required packages are installed:
    pip3 install -r requirements.txt   (macOS)
    python -m pip install -r requirements.txt   (Windows)

Create a creds.env file next to this file (or set these as environment variables
on your host, e.g. Render). creds.env is in .gitignore - never commit it.
    STRIPE_SECRET_KEY=sk_test_xxxxxxxx  (Stripe dashboard > Test mode > Developers > API keys)
    STRIPE_WEBHOOK_SECRET=whsec_xxxxxx  (optional, see README)

Optional: to enable the contact form email (and new-order emails):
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

# Render sits in front of the app and talks to it over plain http. ProxyFix trusts
# Render's "X-Forwarded-*" headers so the links sent to Stripe start with https://.
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# The database: SQLite file in the "instance" folder, unless DATABASE_URL is set.
Path(app.instance_path).mkdir(parents=True, exist_ok=True)
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
    "DATABASE_URL", f"sqlite:///{Path(app.instance_path) / 'store.db'}")
app.config['SESSION_COOKIE_SAMESITE'] = "Lax"
app.config['SESSION_COOKIE_SECURE'] = bool(os.environ.get("RENDER"))   # https-only cookie on Render

db = SQLAlchemy(app)
csrf = CSRFProtect(app)          # every form needs {{ csrf_token() }} - blocks forged form posts
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to see that page."
login_manager.login_message_category = "info"


# ---------------------------------------------------------------------------
# DATABASE TABLES
# ---------------------------------------------------------------------------
def utc_now():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(254), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)
    orders = db.relationship("Order", back_populates="user", order_by="Order.id.desc()")


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    stripe_session_id = db.Column(db.String(255), unique=True)
    status = db.Column(db.String(20), default="pending")          # pending -> paid
    total_cents = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)
    paid_at = db.Column(db.DateTime(timezone=True))
    brief = db.Column(db.Text)                                   # what the buyer wants made
    brief_at = db.Column(db.DateTime(timezone=True))
    user = db.relationship("User", back_populates="orders")
    items = db.relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=False)
    product_slug = db.Column(db.String(40), nullable=False)
    name = db.Column(db.String(80), nullable=False)               # copied, so old orders keep their names
    unit_cents = db.Column(db.Integer, nullable=False)            # copied, so price changes don't rewrite history
    quantity = db.Column(db.Integer, nullable=False)
    order = db.relationship("Order", back_populates="items")


with app.app_context():
    db.create_all()


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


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


# ---------------------------------------------------------------------------
# STRIPE + CART HELPERS
# ---------------------------------------------------------------------------
def stripe_key():
    """The Stripe secret key, but ONLY a test-mode key. Live keys are refused."""
    key = os.environ.get("STRIPE_SECRET_KEY", "").strip()
    if key.startswith(("sk_test_", "rk_test_")):
        return key
    if key:
        app.logger.error("STRIPE_SECRET_KEY is not a test-mode key - checkout is turned off.")
    return None


def get_cart():
    """The cart lives in the session cookie as {"tone": 2, "short-song": 1}."""
    cart = session.get("cart", {})
    # Drop anything that isn't a real product / sensible amount (old or edited cookies).
    return {slug: qty for slug, qty in cart.items()
            if slug in PRODUCTS and isinstance(qty, int) and 1 <= qty <= MAX_QUANTITY}


def save_cart(cart):
    session["cart"] = cart


def cart_lines(cart):
    lines = []
    for slug, qty in cart.items():
        product = PRODUCTS[slug]
        lines.append({"slug": slug, "product": product, "quantity": qty,
                      "line_cents": product["price_cents"] * qty})
    return lines


def read_quantity(value, default=1):
    try:
        return max(0, min(int(value), MAX_QUANTITY))
    except (TypeError, ValueError):
        return default


def safe_next(target):
    """Only follow ?next= links that stay on this site (stops "open redirect" tricks)."""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        parts = urlparse(target)
        if not parts.scheme and not parts.netloc:
            return target
    return None


@app.context_processor
def store_globals():
    """Available in every template (the header shows the cart count)."""
    return {"cart_count": sum(get_cart().values()), "test_mode": bool(stripe_key()), "money": money}


# ---------------------------------------------------------------------------
# PORTFOLIO PAGES (from Day 83)
# ---------------------------------------------------------------------------
@app.route('/')
def home():
    return render_template(
        "index.html",
        projects=PROJECTS,
        products=PRODUCTS,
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


def send_to_me(subject, body, reply_to):
    """Email me (used by the contact form and by new order briefs)."""
    to_addr = os.environ["EMAIL"]  # where messages are delivered
    if os.environ.get("RESEND_API_KEY"):
        send_via_resend(to_addr, subject, body, reply_to=reply_to)
    else:
        send_via_gmail(to_addr, subject, body, reply_to=reply_to)


def send_contact_email(name, email, phone, subject, message):
    body = f"Name: {name}\nEmail: {email}\nPhone: {phone}\n\n{message}"
    send_to_me(f"Portfolio contact: {subject}", body, reply_to=email)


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


# ---------------------------------------------------------------------------
# STORE + CART
# ---------------------------------------------------------------------------
@app.route("/store")
def store():
    return render_template("store.html", products=PRODUCTS, max_quantity=MAX_QUANTITY,
                           body_class="starter-page-page", title="Store")


@app.post("/cart/add/<slug>")
def cart_add(slug):
    if slug not in PRODUCTS:
        abort(404)
    cart = get_cart()
    wanted = cart.get(slug, 0) + max(1, read_quantity(request.form.get("quantity")))
    cart[slug] = min(wanted, MAX_QUANTITY)
    save_cart(cart)
    if wanted > MAX_QUANTITY:
        flash(f"You can order up to {MAX_QUANTITY} of each item, so your cart has {MAX_QUANTITY}.", "info")
    else:
        flash(f"Added {PRODUCTS[slug]['name']} to your cart.", "success")
    return redirect(url_for("store"))


@app.route("/cart")
def cart():
    lines = cart_lines(get_cart())
    total = sum(line["line_cents"] for line in lines)
    return render_template("cart.html", lines=lines, total=total, max_quantity=MAX_QUANTITY,
                           body_class="starter-page-page", title="Cart")


@app.post("/cart/update")
def cart_update():
    cart = get_cart()
    for slug in list(cart):
        quantity = read_quantity(request.form.get(f"qty-{slug}"), default=cart[slug])
        if quantity == 0:
            del cart[slug]
        else:
            cart[slug] = quantity
    save_cart(cart)
    flash("Cart updated.", "success")
    return redirect(url_for("cart"))


@app.post("/cart/remove/<slug>")
def cart_remove(slug):
    cart = get_cart()
    if cart.pop(slug, None):
        flash(f"Removed {PRODUCTS[slug]['name']}.", "success")
    save_cart(cart)
    return redirect(url_for("cart"))


# ---------------------------------------------------------------------------
# REGISTER / LOG IN / LOG OUT
# ---------------------------------------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("store"))
    next_page = safe_next(request.values.get("next"))
    form = {"name": "", "email": ""}
    if request.method == "POST":
        name = request.form.get("name", "").strip()[:80]
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        form = {"name": name, "email": email}
        if not name or "@" not in email or len(email) > 254:
            flash("Please enter your name and a valid email.", "danger")
        elif len(password) < 8:
            flash("Your password needs at least 8 characters.", "danger")
        elif password != confirm:
            flash("The two passwords don't match.", "danger")
        else:
            user = User(name=name, email=email, password_hash=generate_password_hash(password))
            db.session.add(user)
            try:
                db.session.commit()
            except IntegrityError:          # email already has an account
                db.session.rollback()
                flash("That email already has an account. Please log in instead.", "danger")
                return redirect(url_for("login", next=next_page))
            login_user(user)
            flash(f"Welcome, {user.name}! Your account is ready.", "success")
            return redirect(next_page or url_for("store"))
    return render_template("auth.html", mode="register", form=form, next_page=next_page,
                           body_class="starter-page-page", title="Create account")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("store"))
    next_page = safe_next(request.values.get("next"))
    form = {"email": ""}
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        form = {"email": email}
        user = db.session.execute(db.select(User).filter_by(email=email)).scalar_one_or_none()
        # Same message either way, so nobody can test which emails have accounts.
        if user and check_password_hash(user.password_hash, request.form.get("password", "")):
            login_user(user, remember=bool(request.form.get("remember")))
            flash(f"Welcome back, {user.name}!", "success")
            return redirect(next_page or url_for("store"))
        flash("Wrong email or password.", "danger")
    return render_template("auth.html", mode="login", form=form, next_page=next_page,
                           body_class="starter-page-page", title="Log in")


@app.post("/logout")
@login_required
def logout():
    logout_user()
    session.pop("cart", None)
    flash("You're logged out.", "success")
    return redirect(url_for("home"))


# ---------------------------------------------------------------------------
# CHECKOUT (Stripe Checkout - Stripe hosts the payment page, so card numbers
# never touch my server)
# ---------------------------------------------------------------------------
@app.post("/checkout")
def checkout():
    if not current_user.is_authenticated:
        flash("Please log in or create an account to check out. Your cart is saved.", "info")
        return redirect(url_for("login", next=url_for("cart")))
    lines = cart_lines(get_cart())
    if not lines:
        flash("Your cart is empty.", "info")
        return redirect(url_for("store"))
    key = stripe_key()
    if not key:
        flash("Checkout isn't set up yet (no Stripe test key). Please try again later.", "danger")
        return redirect(url_for("cart"))

    # Save the order first (as "pending"), using the server's prices.
    order = Order(user=current_user, total_cents=sum(line["line_cents"] for line in lines))
    for line in lines:
        order.items.append(OrderItem(product_slug=line["slug"], name=line["product"]["name"],
                                     unit_cents=line["product"]["price_cents"],
                                     quantity=line["quantity"]))
    db.session.add(order)
    db.session.commit()

    try:
        checkout_session = stripe.checkout.Session.create(
            api_key=key,
            mode="payment",
            customer_email=current_user.email,
            client_reference_id=str(order.id),
            metadata={"order_id": str(order.id)},
            line_items=[{
                "quantity": item.quantity,
                "price_data": {
                    "currency": "usd",
                    "unit_amount": item.unit_cents,
                    "product_data": {"name": f"{item.name} ({PRODUCTS[item.product_slug]['length']})",
                                     "description": PRODUCTS[item.product_slug]["description"]},
                },
            } for item in order.items],
            # Stripe fills in {CHECKOUT_SESSION_ID} itself when it sends the buyer back.
            success_url=url_for("checkout_success", _external=True) + "?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=url_for("cart", _external=True),
        )
    except stripe.StripeError as error:
        app.logger.error("Stripe checkout failed: %r", error)
        db.session.delete(order)
        db.session.commit()
        flash("Sorry, checkout couldn't start. Please try again in a minute.", "danger")
        return redirect(url_for("cart"))

    order.stripe_session_id = checkout_session["id"]
    db.session.commit()
    return redirect(checkout_session["url"], code=303)


def mark_paid(checkout_session):
    """Mark an order paid - only if Stripe says it's paid AND the amount matches."""
    order = db.session.execute(
        db.select(Order).filter_by(stripe_session_id=checkout_session["id"])).scalar_one_or_none()
    if (order and order.status != "paid" and checkout_session["payment_status"] == "paid"
            and checkout_session["amount_total"] == order.total_cents):
        order.status = "paid"
        order.paid_at = utc_now()
        db.session.commit()
    return order


@app.route("/checkout/success")
@login_required
def checkout_success():
    session_id = request.args.get("session_id", "")
    order = db.session.execute(db.select(Order).filter_by(
        stripe_session_id=session_id, user_id=current_user.id)).scalar_one_or_none()
    key = stripe_key()
    if not order or not key:
        abort(404)
    if order.status != "paid":
        try:
            # Ask Stripe directly - never trust the visitor's URL alone.
            mark_paid(stripe.checkout.Session.retrieve(session_id, api_key=key))
        except stripe.StripeError as error:
            app.logger.error("Couldn't check Stripe session %s: %r", session_id, error)
    if order.status == "paid":
        session.pop("cart", None)
        flash("Payment received - thank you! Tell me about your track(s) below.", "success")
    else:
        flash("Your payment isn't finished yet. If you paid, refresh this page in a moment.", "info")
    return redirect(url_for("order_detail", order_id=order.id))


@app.post("/stripe/webhook")
@csrf.exempt
def stripe_webhook():
    """Optional: Stripe tells me about payments directly (works even if the buyer
    closes the tab before coming back). Only on if STRIPE_WEBHOOK_SECRET is set."""
    secret = os.environ.get("STRIPE_WEBHOOK_SECRET")
    if not secret or not stripe_key():
        abort(404)
    try:
        event = stripe.Webhook.construct_event(
            request.get_data(), request.headers.get("Stripe-Signature", ""), secret)
    except (ValueError, stripe.SignatureVerificationError):
        abort(400)
    if event["type"] in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        mark_paid(event["data"]["object"])
    return "", 200


# ---------------------------------------------------------------------------
# MY ORDERS
# ---------------------------------------------------------------------------
@app.route("/orders")
@login_required
def orders():
    paid = [order for order in current_user.orders if order.status == "paid"]
    return render_template("orders.html", orders=paid, products=PRODUCTS,
                           body_class="starter-page-page", title="My orders")


@app.route("/orders/<int:order_id>", methods=["GET", "POST"])
@login_required
def order_detail(order_id):
    order = db.session.get(Order, order_id)
    if not order or order.user_id != current_user.id:     # you can only see your own orders
        abort(404)
    if request.method == "POST":
        brief = request.form.get("brief", "").strip()
        if order.status != "paid":
            flash("You can describe your track(s) once the payment goes through.", "info")
        elif not brief:
            flash("Please tell me a little about what you want.", "danger")
        else:
            order.brief = brief[:3000]
            order.brief_at = utc_now()
            db.session.commit()
            notify_new_brief(order)
            flash("Got it! I'll reach out by email about your track(s).", "success")
        return redirect(url_for("order_detail", order_id=order.id))
    return render_template("order.html", order=order, products=PRODUCTS,
                           body_class="starter-page-page", title=f"Order #{order.id}")


def notify_new_brief(order):
    """Email me the order + brief, if email is set up. Never breaks the page if it isn't."""
    items = "\n".join(f"- {item.quantity} x {item.name}" for item in order.items)
    body = (f"Order #{order.id} from {order.user.name} ({order.user.email})\n"
            f"Paid: {money(order.total_cents)}\n\n{items}\n\nBrief:\n{order.brief}")
    try:
        send_to_me(f"New music order #{order.id}", body, reply_to=order.user.email)
    except (KeyError, smtplib.SMTPException, requests.RequestException, OSError, ValueError) as exc:
        app.logger.info("Order email not sent (%r) - the brief is still saved.", exc)


@app.errorhandler(404)
def not_found(error):
    return render_template("message.html", heading="Page not found",
                           text="That page doesn't exist.", body_class="starter-page-page",
                           title="Not found"), 404


if __name__ == "__main__":
    app.run(debug=True, port=5097)
