"""registration.py — new user registration (first user becomes Admin)."""
from flask import Blueprint, render_template, request, jsonify
from werkzeug.security import generate_password_hash

from db.connection import fetch_one, execute_insert

registration_bp = Blueprint("registration", __name__)


@registration_bp.route("/registration")
def registration_page():
    return render_template("registration.html")


@registration_bp.route("/api/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    first_name = (data.get("first_name") or "").strip()
    last_name = (data.get("last_name") or "").strip()
    designation = (data.get("designation") or "Operator").strip()

    if not username or not password or not first_name:
        return jsonify(ok=False, error="Username, password and first name are required"), 400
    if len(password) < 4:
        return jsonify(ok=False, error="Password must be at least 4 characters"), 400

    try:
        if fetch_one("SELECT user_id FROM dbo.Users WHERE username = ?;", (username,)):
            return jsonify(ok=False, error="Username already exists"), 409

        # first registered user becomes Admin automatically
        count = fetch_one("SELECT COUNT(*) AS n FROM dbo.Users;")["n"]
        role = "Admin" if count == 0 else "Operator"

        new_id = execute_insert(
            "INSERT INTO dbo.Users (username, password_hash, first_name, last_name, "
            "designation, role) VALUES (?, ?, ?, ?, ?, ?);",
            (username, generate_password_hash(password),
             first_name, last_name, designation, role))
        return jsonify(ok=True, user_id=new_id, role=role,
                       message=f"User '{username}' registered as {role}. Please login.")
    except Exception as exc:                              # noqa: BLE001
        return jsonify(ok=False, error="Database operation failed. Check the local database configuration."), 500
