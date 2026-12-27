"""
day 89 - to-do list website

A Flask + SQLAlchemy to-do list. Like flask.io, each list gets its own
private link (no sign-up needed), so visitors never see each other's tasks.

sources:
https://www.youtube.com/watch?v=4kD-GRF5VPs
https://tichung.com/blog/2021/20200323_flask/
https://pusher.com/tutorials/todo-app-flask/
"""

import os
import secrets
from datetime import date, datetime, timezone
from pathlib import Path

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect, FlaskForm
from sqlalchemy import ForeignKey, String, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from wtforms import DateField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, Optional

MAX_TASKS_PER_LIST = 200
MAX_RECENT_LISTS = 5
SAMPLE_TASKS = [
    ("Try checking off this task", 0),
    ("Add your own task with a due date", 1),
    ("Rename this list (click the title)", None),
    ("Bookmark this page to come back later", None),
]

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

# The database lives in the instance/ folder (gitignored), so tasks never end up in git
Path(app.instance_path).mkdir(exist_ok=True)
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{Path(app.instance_path) / 'todo.db'}"

csrf = CSRFProtect(app)


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)
db.init_app(app)


def utc_now():
    return datetime.now(timezone.utc)


class TodoList(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    # The random part of the list's link, e.g. /list/Xq3b9LkT2aM
    slug: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(100), default="My to-do list")
    created_at: Mapped[datetime] = mapped_column(default=utc_now)
    # delete-orphan: deleting a list also deletes its tasks
    tasks: Mapped[list["Task"]] = relationship(back_populates="todo_list",
                                               cascade="all, delete-orphan")


class Task(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    list_id: Mapped[int] = mapped_column(ForeignKey("todo_list.id"), index=True)
    text: Mapped[str] = mapped_column(String(200))
    done: Mapped[bool] = mapped_column(default=False)
    due: Mapped[date | None] = mapped_column(default=None)
    created_at: Mapped[datetime] = mapped_column(default=utc_now)
    todo_list: Mapped[TodoList] = relationship(back_populates="tasks")

    def status(self, today):
        """Label used for the colored badge next to a task."""
        if self.done or self.due is None:
            return None
        if self.due < today:
            return "overdue"
        if self.due == today:
            return "today"
        return "upcoming"


with app.app_context():
    db.create_all()


# ---------- FORMS ----------

class TaskForm(FlaskForm):
    text = StringField("New task", validators=[DataRequired(), Length(max=200)])
    due = DateField("Due date (optional)", validators=[Optional()])
    submit = SubmitField("Add task")


class RenameForm(FlaskForm):
    title = StringField("List name", validators=[DataRequired(), Length(max=100)])
    submit = SubmitField("Save")


class ButtonForm(FlaskForm):
    """An empty form for buttons like New list / Done / Delete. Validating it
    just checks the CSRF token (templates add it with csrf_token())."""


# ---------- HELPERS ----------

def get_list(slug):
    return db.first_or_404(select(TodoList).where(TodoList.slug == slug))


def get_task(todo_list, task_id):
    task = db.get_or_404(Task, task_id)
    # Make sure the task really belongs to THIS list, so nobody can change
    # another list's task just by guessing a number in the URL
    if task.list_id != todo_list.id:
        abort(404)
    return task


def remember_list(slug):
    """Keep the visitor's recent lists in their (signed) session cookie."""
    recent = [s for s in session.get("recent", []) if s != slug]
    session["recent"] = [slug] + recent[:MAX_RECENT_LISTS - 1]


def sorted_tasks(todo_list):
    """Unfinished first. Then tasks with due dates (soonest first), then newest."""
    return sorted(todo_list.tasks,
                  key=lambda t: (t.done, t.due is None, t.due or date.max, -t.id))


def back_to(todo_list):
    show = request.args.get("show", "all")
    return redirect(url_for("show_list", slug=todo_list.slug, show=show))


# ---------- PAGES ----------

@app.route("/")
def home():
    slugs = session.get("recent", [])
    recent = db.session.scalars(select(TodoList).where(TodoList.slug.in_(slugs))).all()
    recent.sort(key=lambda lst: slugs.index(lst.slug))   # keep most-recent-first order
    return render_template("home.html", recent=recent)


@app.route("/new", methods=["POST"])
def new_list():
    if not ButtonForm().validate_on_submit():
        abort(400)
    todo_list = TodoList(slug=secrets.token_urlsafe(8))
    if request.form.get("sample"):
        todo_list.title = "Sample list"
        for text, days in SAMPLE_TASKS:
            due = date.fromordinal(date.today().toordinal() + days) if days is not None else None
            todo_list.tasks.append(Task(text=text, due=due))
    db.session.add(todo_list)
    db.session.commit()
    remember_list(todo_list.slug)
    flash("Your new list is ready. Bookmark this page: its link is the only way back to it.", "info")
    return redirect(url_for("show_list", slug=todo_list.slug))


@app.route("/list/<slug>")
def show_list(slug):
    todo_list = get_list(slug)
    remember_list(slug)
    show = request.args.get("show", "all")
    tasks = sorted_tasks(todo_list)
    left = sum(not t.done for t in tasks)
    if show == "active":
        tasks = [t for t in tasks if not t.done]
    elif show == "done":
        tasks = [t for t in tasks if t.done]
    else:
        show = "all"

    return render_template("list.html", todo_list=todo_list, tasks=tasks, show=show,
                           left=left, total=len(todo_list.tasks), today=date.today(),
                           task_form=TaskForm(), rename_form=RenameForm(title=todo_list.title))


@app.route("/list/<slug>/tasks", methods=["POST"])
def add_task(slug):
    todo_list = get_list(slug)
    form = TaskForm()
    if len(todo_list.tasks) >= MAX_TASKS_PER_LIST:
        flash(f"A list can hold up to {MAX_TASKS_PER_LIST} tasks. Clear some finished ones first.", "warning")
    elif form.validate_on_submit():
        todo_list.tasks.append(Task(text=form.text.data.strip(), due=form.due.data))
        db.session.commit()
    else:
        for field_errors in form.errors.values():
            for error in field_errors:
                flash(error, "warning")
    return back_to(todo_list)


@app.route("/list/<slug>/tasks/<int:task_id>/toggle", methods=["POST"])
def toggle_task(slug, task_id):
    todo_list = get_list(slug)
    task = get_task(todo_list, task_id)
    if ButtonForm().validate_on_submit():
        task.done = not task.done
        db.session.commit()
    return back_to(todo_list)


@app.route("/list/<slug>/tasks/<int:task_id>/delete", methods=["POST"])
def delete_task(slug, task_id):
    todo_list = get_list(slug)
    task = get_task(todo_list, task_id)
    if ButtonForm().validate_on_submit():
        db.session.delete(task)
        db.session.commit()
    return back_to(todo_list)


@app.route("/list/<slug>/clear-done", methods=["POST"])
def clear_done(slug):
    todo_list = get_list(slug)
    if ButtonForm().validate_on_submit():
        finished = [t for t in todo_list.tasks if t.done]
        for task in finished:
            db.session.delete(task)
        db.session.commit()
        flash(f"Cleared {len(finished)} finished task{'s' if len(finished) != 1 else ''}.", "success")
    return back_to(todo_list)


@app.route("/list/<slug>/rename", methods=["POST"])
def rename_list(slug):
    todo_list = get_list(slug)
    form = RenameForm()
    if form.validate_on_submit():
        todo_list.title = form.title.data.strip()
        db.session.commit()
    else:
        flash("List names can be 1 to 100 characters.", "warning")
    return back_to(todo_list)


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True, port=5002)
