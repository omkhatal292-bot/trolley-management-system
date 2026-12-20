"""
masters.py — cross-master queries:
  /api/notifications        -> trolleys OUT for more than [app]pending_days days
  /api/trolley/history/<no> -> complete movement history of one trolley
  (Operator / supervisor are free-text on the movement per current requirement;
   promote to master tables here later if the deployment asks for dropdowns.)
"""
import os
import configparser

from flask import Blueprint, jsonify

from db.connection import fetch_all
from login import api_login_required

masters_bp = Blueprint("masters", __name__)

_BASE = os.path.dirname(os.path.abspath(__file__))
_cfg = configparser.ConfigParser()
_cfg.read(os.path.join(_BASE, "config.ini"))
PENDING_DAYS = int(_cfg.get("app", "pending_days", fallback="30"))


@masters_bp.route("/api/notifications", methods=["GET"])
@api_login_required
def notifications():
    """Trolleys still not received after PENDING_DAYS days."""
    rows = fetch_all(
        "SELECT movement_id, trolley_no, customer_name, truck_no, operator_name, "
        "supervisor_name, out_time, days_out FROM dbo.vw_PendingTrolleys "
        "WHERE days_out >= ? ORDER BY days_out DESC;",
        (PENDING_DAYS,))
    for r in rows:
        r["out_time"] = r["out_time"].strftime("%d-%m-%Y %H:%M")
    return jsonify(ok=True, pending_days=PENDING_DAYS, count=len(rows), items=rows)


@masters_bp.route("/api/trolley/history/<trolley_no>", methods=["GET"])
@api_login_required
def trolley_history(trolley_no: str):
    """Everything tracked against one trolley number (and vice-versa via joins)."""
    rows = fetch_all(
        "SELECT movement_id, customer_name, truck_no, operator_name, supervisor_name, "
        "out_time, in_time, status, cycle_days FROM dbo.vw_TrolleyHistory "
        "WHERE trolley_no = ? ORDER BY out_time DESC;",
        (trolley_no.strip(),))
    for r in rows:
        r["out_time"] = r["out_time"].strftime("%d-%m-%Y %H:%M")
        r["in_time"] = r["in_time"].strftime("%d-%m-%Y %H:%M") if r["in_time"] else None
    return jsonify(ok=True, trolley_no=trolley_no, movements=rows)
