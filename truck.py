"""truck.py — truck master (list for dropdown + add)."""
from flask import Blueprint, request, jsonify

from db.connection import fetch_all, fetch_one, execute_insert
from login import api_login_required

truck_bp = Blueprint("truck", __name__)


@truck_bp.route("/api/trucks", methods=["GET"])
@api_login_required
def list_trucks():
    rows = fetch_all(
        "SELECT truck_id, truck_no, transporter, driver_name, driver_phone, "
        "capacity_t FROM dbo.Trucks WHERE active = 1 ORDER BY truck_no;")
    for r in rows:                              # DECIMAL -> float for JSON
        if r["capacity_t"] is not None:
            r["capacity_t"] = float(r["capacity_t"])
    return jsonify(ok=True, trucks=rows)


@truck_bp.route("/api/trucks", methods=["POST"])
@api_login_required
def add_truck():
    d = request.get_json(silent=True) or {}
    truck_no = (d.get("truck_no") or "").strip().upper()
    if not truck_no:
        return jsonify(ok=False, error="Truck number is required"), 400
    capacity = d.get("capacity_t")
    try:
        capacity = float(capacity) if capacity not in (None, "",) else None
    except ValueError:
        return jsonify(ok=False, error="Capacity must be a number"), 400
    try:
        if fetch_one("SELECT truck_id FROM dbo.Trucks WHERE truck_no = ?;", (truck_no,)):
            return jsonify(ok=False, error=f"Truck '{truck_no}' already exists"), 409
        new_id = execute_insert(
            "INSERT INTO dbo.Trucks (truck_no, transporter, driver_name, driver_phone, "
            "capacity_t) VALUES (?, ?, ?, ?, ?);",
            (truck_no,
             (d.get("transporter") or "").strip() or None,
             (d.get("driver_name") or "").strip() or None,
             (d.get("driver_phone") or "").strip() or None,
             capacity))
        return jsonify(ok=True, truck_id=new_id, message=f"Truck '{truck_no}' saved")
    except Exception as exc:                              # noqa: BLE001
        return jsonify(ok=False, error="Database operation failed. Check the local database configuration."), 500
