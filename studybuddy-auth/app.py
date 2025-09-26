import os
import re
from datetime import datetime, date, timedelta
from pathlib import Path
from dotenv import load_dotenv

from flask import (
    Flask, render_template, request, jsonify, url_for, redirect, flash, abort
)
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user, login_required, current_user
)
import bcrypt

# load env
load_dotenv()

# app and config
app = Flask(__name__)
# Basic runtime config fallback - override with config.py or env
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL", f"sqlite:///{(Path(__file__).resolve().parent / 'data.db').as_posix()}"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
migrate = Migrate(app, db)
login_manager = LoginManager(app)
login_manager.login_view = "auth"
EMAIL_RE = re.compile(r"^[^@]+@[^@]+\.[^@]+$")

# --- Models ---
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(256), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=True)
    role = db.Column(db.String(32), default="student", nullable=False)
    auth_provider = db.Column(db.String(32), default="local", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    prefs = db.Column(db.JSON, default={})
    # derived/stored fields
    streak_days = db.Column(db.Integer, default=0)
    weekly_goal_progress = db.Column(db.Integer, default=0)
    minutes_today = db.Column(db.Integer, default=0)

    def set_password(self, raw_password: str):
        hashed = bcrypt.hashpw(raw_password.encode("utf-8"), bcrypt.gensalt())
        self.password_hash = hashed.decode("utf-8")

    def check_password(self, raw_password: str) -> bool:
        if not self.password_hash:
            return False
        return bcrypt.checkpw(raw_password.encode("utf-8"), self.password_hash.encode("utf-8"))

@login_manager.user_loader
def load_user(user_id):
    try:
        return User.query.get(int(user_id))
    except Exception:
        return None

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    subject = db.Column(db.String(64), nullable=True)
    due_at = db.Column(db.DateTime, nullable=True)
    priority = db.Column(db.Integer, default=3)
    duration_min = db.Column(db.Integer, default=25)
    progress = db.Column(db.Integer, default=0)
    completed = db.Column(db.Boolean, default=False)
    order_index = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    scheduled_date = db.Column(db.Date, nullable=True)
    last_completed_at = db.Column(db.DateTime, nullable=True)

    user = db.relationship("User", backref="tasks")

def serialize_task(t: Task):
    return {
        "id": t.id,
        "title": t.title,
        "subject": t.subject,
        "due_at": t.due_at.isoformat() if t.due_at else None,
        "priority": t.priority,
        "duration_min": t.duration_min,
        "progress": t.progress,
        "completed": t.completed,
        "order_index": t.order_index,
        "notes": t.notes,
        "scheduled_date": t.scheduled_date.isoformat() if t.scheduled_date else None,
        "created_at": t.created_at.isoformat()
    }

# --- Helpers ---
def validate_email_password(email: str, password: str, mode: str = "login"):
    email = (email or "").strip().lower()
    if not EMAIL_RE.match(email):
        return False, "Please enter a valid email address."
    if mode == "signup" and len(password or "") < 6:
        return False, "Password must be at least 6 characters."
    if mode == "login" and not password:
        return False, "Please enter your password."
    return True, ""

# --- Auth routes ---
@app.route("/auth/<mode>", methods=["GET"])
def auth(mode="login"):
    mode = mode if mode in ("login", "signup") else "login"
    return render_template("auth.html", mode=mode)

@app.route("/auth/<mode>", methods=["POST"])
def auth_post(mode="login"):
    mode = mode if mode in ("login", "signup") else "login"
    email = (request.form.get("email") or "").strip().lower()
    password = (request.form.get("password") or "")
    role = (request.form.get("role") or "student")
    remember = bool(request.form.get("remember"))
    ok, msg = validate_email_password(email, password, mode)
    if not ok:
        return jsonify({"status": "error", "message": msg}), 400
    user = User.query.filter_by(email=email).first()
    if mode == "signup":
        if user:
            return jsonify({"status": "error", "message": "An account with that email already exists."}), 409
        new_user = User(email=email, role=role, auth_provider="local")
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        login_user(new_user, remember=remember)
        return jsonify({"status": "ok", "redirect": url_for("dashboard")})
    else:
        if not user or not user.check_password(password):
            return jsonify({"status": "error", "message": "Wrong email or password."}), 401
        login_user(user, remember=remember)
        return jsonify({"status": "ok", "redirect": url_for("dashboard")})

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth", mode="login"))

"""
@app.route("/dashboard")
@login_required
def dashboard():
    tasks_today = Task.query.filter_by(user_id=current_user.id, completed=False).order_by(Task.order_index.asc()).all()
    next_deadlines = Task.query.filter(Task.user_id==current_user.id, Task.due_at != None).order_by(Task.due_at.asc()).limit(7).all()
    streak_info = {"count": getattr(current_user, "streak_days", 0)}
    weekly_goal_progress = getattr(current_user, "weekly_goal_progress", 0)
    minutes_today = getattr(current_user, "minutes_today", 0)
    return render_template(
        "dashboard.html",
        tasks_today=tasks_today,
        next_deadlines=next_deadlines,
        streak_info=streak_info,
        weekly_goal_progress=weekly_goal_progress,
        minutes_today=minutes_today
    )

# --- Dashboard view ---


from flask import redirect, url_for

@app.route("/auth")
def auth_root():
    # Redirect requests to /auth to the login page at /auth/login
    return redirect(url_for("auth", mode="login"))

from flask import redirect, url_for

@app.route("/")
def index():
    return redirect(url_for("dashboard"))

# --- API endpoints ---
@app.route("/api/tasks/today")
@login_required
def api_tasks_today():
    sort = request.args.get("sort", "order")
    q = Task.query.filter_by(user_id=current_user.id, completed=False)
    if sort == "priority":
        q = q.order_by(Task.priority.asc(), Task.order_index.asc())
    elif sort == "time":
        q = q.order_by(Task.due_at.asc().nulls_last(), Task.order_index.asc())
    else:
        q = q.order_by(Task.order_index.asc())
    tasks = q.all()
    return jsonify([serialize_task(t) for t in tasks])

@app.route("/api/tasks/<int:task_id>")
@login_required
def api_get_task(task_id):
    t = Task.query.get_or_404(task_id)
    if t.user_id != current_user.id:
        abort(403)
    return jsonify(serialize_task(t))

@app.route("/api/tasks", methods=["POST"])
@login_required
def api_create_task():
    data = request.get_json() or request.form or {}
    title = data.get("title") or "Untitled"
    subject = data.get("subject")
    duration_min = int(data.get("duration_min") or 25)
    new = Task(user_id=current_user.id, title=title, subject=subject, duration_min=duration_min)
    db.session.add(new)
    db.session.commit()
    return jsonify(serialize_task(new)), 201

@app.route("/api/tasks/<int:task_id>", methods=["PATCH"])
@login_required
def api_update_task(task_id):
    t = Task.query.get_or_404(task_id)
    if t.user_id != current_user.id:
        abort(403)
    data = request.get_json() or {}
    for field in ("title", "subject", "priority", "duration_min", "progress", "notes", "order_index"):
        if field in data:
            setattr(t, field, data[field])
    if "completed" in data:
        t.completed = bool(data["completed"])
        if t.completed:
            t.progress = 100
            t.last_completed_at = datetime.utcnow()
    if "due_at" in data:
        due = data.get("due_at")
        if due:
            try:
                # accept date or datetime ISO
                t.due_at = datetime.fromisoformat(due)
            except Exception:
                t.due_at = None
        else:
            t.due_at = None
    if "scheduled_date" in data:
        sd = data.get("scheduled_date")
        if sd:
            try:
                t.scheduled_date = date.fromisoformat(sd)
            except Exception:
                t.scheduled_date = None
    db.session.commit()
    return jsonify(serialize_task(t))

@app.route("/api/tasks/reorder", methods=["POST"])
@login_required
def api_reorder():
    data = request.get_json() or {}
    order = data.get("order") or []
    for idx, tid in enumerate(order):
        t = Task.query.get(int(tid))
        if t and t.user_id == current_user.id:
            t.order_index = idx
    db.session.commit()
    return jsonify({"status": "ok"})

@app.route("/api/undo_complete", methods=["POST"])
@login_required
def api_undo_complete():
    data = request.get_json() or {}
    tid = data.get("id")
    if not tid:
        return jsonify({"error": "missing id"}), 400
    t = Task.query.get_or_404(int(tid))
    if t.user_id != current_user.id:
        abort(403)
    t.completed = False
    t.progress = 0
    db.session.commit()
    return jsonify(serialize_task(t))

@app.route("/api/tasks/<int:task_id>/start_timer", methods=["POST"])
@login_required
def api_start_timer(task_id):
    t = Task.query.get_or_404(task_id)
    if t.user_id != current_user.id:
        abort(403)
    t.notes = (t.notes or "") + f"\nTimer started at {datetime.utcnow().isoformat()}Z"
    db.session.commit()
    return jsonify({"status": "started", "task": serialize_task(t)})

@app.route("/api/next-deadlines")
@login_required
def api_next_deadlines():
    today_dt = datetime.utcnow()
    upcoming = Task.query.filter(Task.user_id==current_user.id, Task.due_at != None, Task.due_at >= today_dt).order_by(Task.due_at.asc()).limit(7).all()
    return jsonify([serialize_task(t) for t in upcoming])

@app.route("/api/tips")
@login_required
def api_tips():
    tips = [
        {"id":1, "text":"Streak counts only study days > 20 minutes."},
        {"id":2, "text":"Break difficult tasks into 25-minute blocks."},
        {"id":3, "text":"Set one measurable goal for today."},
    ]
    return jsonify(tips)

@app.route("/api/plan-tomorrow", methods=["POST"])
@login_required
def api_plan_tomorrow():
    tomorrow = date.today() + timedelta(days=1)
    tasks = Task.query.filter_by(user_id=current_user.id, completed=False).order_by(Task.priority.asc(), Task.order_index.asc()).limit(8).all()
    suggestions = []
    hour = 9
    for t in tasks[:6]:
        suggestions.append({"task_id": t.id, "suggested_date": tomorrow.isoformat(), "suggested_time": f"{hour:02d}:00"})
        hour += 1
    return jsonify({"suggestions": suggestions})

# --- Run ---
if __name__ == "__main__":
    # create DB tables if they do not exist (dev convenience)
    with app.app_context():
        db.create_all()
    host = os.getenv("HOST", "127.0.0.1")
    try:
        port = int(os.getenv("PORT", "5000"))
    except ValueError:
        port = 5000
    debug_mode = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(host=host, port=port, debug=debug_mode)

with app.app_context():
    for rule in sorted(app.url_map.iter_rules(), key=lambda r: (r.rule, r.methods)):
        print(f"{rule.rule:30}  {','.join(sorted(rule.methods))}")
"""
# --- Run ---
if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    try:
        port = int(os.getenv("PORT", "5000"))
    except ValueError:
        port = 5000
    debug_mode = app.config.get("DEBUG", False)
    app.run(host=host, port=port, debug=debug_mode)