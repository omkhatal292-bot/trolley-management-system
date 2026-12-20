"""login.py — user authentication (session based)."""
from functools import wraps

from flask import (Blueprint, render_template, request, session,
                   jsonify, redirect, url_for)
from werkzeug.security import check_password_hash

from db.connection import fetch_one

login_bp = Blueprint("login", __name__)


def login_required(fn):
    """Protect pages: redirect to login if no session."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login.login_page"))
        return fn(*args, **kwargs)
    return wrapper


def api_login_required(fn):
    """Protect JSON APIs: 401 if no session."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return jsonify(ok=False, error="Not logged in"), 401
        return fn(*args, **kwargs)
    return wrapper


@login_bp.route("/login")
def login_page():
    if "user_id" in session:
        return redirect(url_for("mainwindow.main_page"))
    return render_template("login.html")


@login_bp.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    if not username or not password:
        return jsonify(ok=False, error="Enter username and password"), 400

    try:
        user = fetch_one(
            "SELECT user_id, username, password_hash, first_name, last_name, "
            "designation, role FROM dbo.Users WHERE username = ? AND active = 1;",
            (username,))
    except Exception as exc:                              # noqa: BLE001
        return jsonify(ok=False, error="Database operation failed. Check the local database configuration."), 500

    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify(ok=False, error="Invalid username or password"), 401

    session.clear()
    session["user_id"] = user["user_id"]
    session["username"] = user["username"]
    session["first_name"] = user["first_name"]
    session["designation"] = user["designation"]
    session["role"] = user["role"]
    return jsonify(ok=True, redirect=url_for("mainwindow.main_page"))


@login_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login.login_page"))
