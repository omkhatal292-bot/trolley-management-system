"""customer.py — customer master (list for dropdown + add)."""
from flask import Blueprint, request, jsonify

from db.connection import fetch_all, fetch_one, execute_insert
from login import api_login_required

customer_bp = Blueprint("customer", __name__)


@customer_bp.route("/api/customers", methods=["GET"])
@api_login_required
def list_customers():
    rows = fetch_all(
        "SELECT customer_id, customer_code, customer_name, address, gstin, "
        "contact_person, phone FROM dbo.Customers WHERE active = 1 "
        "ORDER BY customer_name;")
    return jsonify(ok=True, customers=rows)


@customer_bp.route("/api/customers", methods=["POST"])
@api_login_required
def add_customer():
    d = request.get_json(silent=True) or {}
    name = (d.get("customer_name") or "").strip()
    if not name:
        return jsonify(ok=False, error="Customer name is required"), 400
    code = (d.get("customer_code") or "").strip() or None
    try:
        if code and fetch_one(
                "SELECT customer_id FROM dbo.Customers WHERE customer_code = ?;", (code,)):
            return jsonify(ok=False, error=f"Customer code '{code}' already exists"), 409
        new_id = execute_insert(
            "INSERT INTO dbo.Customers (customer_code, customer_name, address, gstin, "
            "contact_person, phone) VALUES (?, ?, ?, ?, ?, ?);",
            (code, name,
             (d.get("address") or "").strip() or None,
             (d.get("gstin") or "").strip() or None,
             (d.get("contact_person") or "").strip() or None,
             (d.get("phone") or "").strip() or None))
        return jsonify(ok=True, customer_id=new_id,
                       message=f"Customer '{name}' saved")
    except Exception as exc:                              # noqa: BLE001
        return jsonify(ok=False, error="Database operation failed. Check the local database configuration."), 500
