"""
day 88 - cafe & wifi website

A Flask site that lists laptop-friendly cafes (wifi, power sockets, etc.)
from the course's cafes.db. Visitors can filter cafes and add new ones.
Deleting a cafe needs the admin key.

sources:
https://www.geeksforgeeks.org/mongodb/project-idea-cafewifi/
https://www.cm-web.dev/posts/caf%C3%A9-wifi-finder-web-app
"""

import hmac
import os
import secrets
import shutil
from pathlib import Path

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect, FlaskForm
from sqlalchemy import Boolean, String, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from wtforms import BooleanField, PasswordField, SelectField, StringField, SubmitField
from wtforms.validators import URL, DataRequired, Length, Optional, Regexp, ValidationError

BASE_DIR = Path(__file__).resolve().parent
SEED_DB = BASE_DIR / "cafes.db"   # the course's starter data (committed to git)

SEAT_CHOICES = ["0-10", "10-20", "20-30", "30-40", "40-50", "50+"]

# Filter name in the URL -> (column on Cafe, label shown on the page)
AMENITIES = {
    "wifi": ("has_wifi", "Wi-Fi"),
    "sockets": ("has_sockets", "Power sockets"),
    "calls": ("can_take_calls", "OK for calls"),
    "toilet": ("has_toilet", "Toilet"),
}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

# The app works on a COPY of the seed database (in the instance/ folder),
# so adding or deleting cafes never changes the file that's in git.
Path(app.instance_path).mkdir(exist_ok=True)
DB_FILE = Path(app.instance_path) / "cafes.db"
if not DB_FILE.exists():
    shutil.copy(SEED_DB, DB_FILE)
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_FILE}"

csrf = CSRFProtect(app)


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)
db.init_app(app)


class Cafe(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(250), unique=True, nullable=False)
    map_url: Mapped[str] = mapped_column(String(500), nullable=False)
    img_url: Mapped[str] = mapped_column(String(500), nullable=False)
    location: Mapped[str] = mapped_column(String(250), nullable=False)
    seats: Mapped[str] = mapped_column(String(250), nullable=True)
    has_toilet: Mapped[bool] = mapped_column(Boolean, nullable=False)
    has_wifi: Mapped[bool] = mapped_column(Boolean, nullable=False)
    has_sockets: Mapped[bool] = mapped_column(Boolean, nullable=False)
    can_take_calls: Mapped[bool] = mapped_column(Boolean, nullable=False)
    coffee_price: Mapped[str] = mapped_column(String(250), nullable=True)

    def to_dict(self):
        return {column.name: getattr(self, column.name) for column in self.__table__.columns}


# ---------- FORMS ----------

def web_link(form, field):
    """WTForms' URL check accepts any scheme, even javascript:, which could
    run code when someone clicks the link. Only allow normal web links."""
    if not field.data.lower().startswith(("http://", "https://")):
        raise ValidationError("Links must start with http:// or https://")


class CafeForm(FlaskForm):
    name = StringField("Cafe name", validators=[DataRequired(), Length(max=250)])
    location = StringField("Neighborhood", validators=[DataRequired(), Length(max=250)])
    map_url = StringField("Google Maps link",
                          validators=[DataRequired(), Length(max=500), URL(), web_link])
    img_url = StringField("Photo link (URL of an image)",
                          validators=[DataRequired(), Length(max=500), URL(), web_link])
    seats = SelectField("Seats", choices=SEAT_CHOICES)
    coffee_price = StringField(
        "Price of a black coffee",
        validators=[Optional(), Regexp(r"^£?\d{1,2}(\.\d{2})?$",
                                       message="Use a price like £2.50")])
    has_wifi = BooleanField("Wi-Fi")
    has_sockets = BooleanField("Power sockets")
    can_take_calls = BooleanField("OK to take calls")
    has_toilet = BooleanField("Toilet")
    submit = SubmitField("Add cafe")


class DeleteForm(FlaskForm):
    admin_key = PasswordField("Admin key", validators=[DataRequired()])
    submit = SubmitField("Delete")


# ---------- PAGES ----------

def filtered_cafes():
    """Build the cafe query from the filters in the URL (?location=...&has=wifi...)."""
    query = select(Cafe).order_by(Cafe.name)

    location = request.args.get("location", "")
    if location:
        query = query.where(Cafe.location == location)

    search = request.args.get("q", "").strip()
    if search:
        query = query.where(Cafe.name.icontains(search))

    chosen = [key for key in request.args.getlist("has") if key in AMENITIES]
    for key in chosen:
        column = getattr(Cafe, AMENITIES[key][0])
        query = query.where(column.is_(True))

    return db.session.scalars(query).all(), location, search, chosen


@app.route("/")
def home():
    cafes, location, search, chosen = filtered_cafes()
    locations = db.session.scalars(select(Cafe.location).distinct().order_by(Cafe.location)).all()
    total = db.session.scalar(select(func.count(Cafe.id)))
    return render_template("index.html", cafes=cafes, locations=locations, total=total,
                           location=location, search=search, chosen=chosen,
                           amenities=AMENITIES, delete_form=DeleteForm())


@app.route("/add", methods=["GET", "POST"])
def add_cafe():
    form = CafeForm()
    if request.method == "GET":
        form.has_wifi.data = True   # most cafes on this site have wifi

    if form.validate_on_submit():
        name = form.name.data.strip()
        duplicate = db.session.scalar(select(Cafe).where(func.lower(Cafe.name) == name.lower()))
        if duplicate:
            form.name.errors.append("That cafe is already listed.")
        else:
            # Blank optional fields can come through as None, so default to ""
            price = (form.coffee_price.data or "").strip()
            if price and not price.startswith("£"):
                price = "£" + price
            cafe = Cafe(
                name=name,
                location=form.location.data.strip(),
                map_url=form.map_url.data.strip(),
                img_url=form.img_url.data.strip(),
                seats=form.seats.data,
                coffee_price=price or None,
                has_wifi=form.has_wifi.data,
                has_sockets=form.has_sockets.data,
                can_take_calls=form.can_take_calls.data,
                has_toilet=form.has_toilet.data,
            )
            db.session.add(cafe)
            db.session.commit()
            flash(f"Added {cafe.name}. Thanks for sharing!", "success")
            return redirect(url_for("home", _anchor=f"cafe-{cafe.id}"))

    locations = db.session.scalars(select(Cafe.location).distinct().order_by(Cafe.location)).all()
    return render_template("add.html", form=form, locations=locations)


@app.route("/cafe/<int:cafe_id>/delete", methods=["POST"])
def delete_cafe(cafe_id):
    cafe = db.get_or_404(Cafe, cafe_id)
    form = DeleteForm()
    admin_key = os.environ.get("ADMIN_KEY")

    if not admin_key:
        flash("Deleting is turned off on this site.", "warning")
    elif not form.validate_on_submit():
        flash("Please enter the admin key to delete a cafe.", "warning")
    # compare_digest takes the same time for any wrong key, so the key can't be guessed by timing
    elif not hmac.compare_digest(form.admin_key.data.encode(), admin_key.encode()):
        flash("Wrong admin key. Nothing was deleted.", "danger")
    else:
        db.session.delete(cafe)
        db.session.commit()
        flash(f"Deleted {cafe.name}.", "success")
    return redirect(url_for("home"))


# ---------- JSON API (read-only, like the Day 66 cafe API) ----------

@app.route("/api/cafes")
def api_cafes():
    cafes, *_ = filtered_cafes()
    return jsonify(cafes=[cafe.to_dict() for cafe in cafes])


@app.route("/api/cafes/<int:cafe_id>")
def api_cafe(cafe_id):
    cafe = db.session.get(Cafe, cafe_id)
    if cafe is None:
        return jsonify(error="No cafe with that id."), 404
    return jsonify(cafe=cafe.to_dict())


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True, port=5001)
