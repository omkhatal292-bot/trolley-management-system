"""
mainwindow.py — scan screen backend.

Endpoints
  GET  /                      main window (sidebar + sections)
  GET  /video_feed            MJPEG live camera stream
  GET  /api/scan/latest       poll latest camera scan  (?after=<unix ts>)
  POST /api/scan/manual       manual barcode entry -> same scan channel
  GET  /api/trolley/status/<no>  open movement / last movement of a trolley
  POST /api/trolley/out       save dispatch  (INSERT movement, status OUT)
  POST /api/trolley/in        save return    (UPDATE movement -> RETURNED)
"""
import os
import time
import configparser

from flask import (Blueprint, render_template, request, session,
                   jsonify, Response)

from db.connection import fetch_one, execute, execute_insert
from login import login_required, api_login_required
from vision.camera import camera_service

mainwindow_bp = Blueprint("mainwindow", __name__)

_BASE = os.path.dirname(os.path.abspath(__file__))
_cfg = configparser.ConfigParser()
_cfg.read(os.path.join(_BASE, "config.ini"))
SHOW_DELAY = int(_cfg.get("app", "show_delay_ms", fallback="2000"))
SAVE_DELAY = int(_cfg.get("app", "save_delay_ms", fallback="1000"))
PENDING_DAYS = int(_cfg.get("app", "pending_days", fallback="30"))


# ---------------------------------------------------------------- page
@mainwindow_bp.route("/")
@login_required
def main_page():
    return render_template(
        "mainwindow.html",
        first_name=session.get("first_name", "?"),
        designation=session.get("designation", ""),
        username=session.get("username", ""),
        show_delay=SHOW_DELAY,
        save_delay=SAVE_DELAY,
        pending_days=PENDING_DAYS,
        camera_status=camera_service.status_text,
    )


# ---------------------------------------------------------------- camera
@mainwindow_bp.route("/video_feed")
@login_required
def video_feed():
    def gen():
        while True:
            jpg = camera_service.get_jpeg()
            if jpg:
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n")
            time.sleep(0.07)          # ~14 fps
    return Response(gen(), mimetype="multipart/x-mixed-replace; boundary=frame")


@mainwindow_bp.route("/api/scan/latest")
@api_login_required
def scan_latest():
    after = float(request.args.get("after", 0) or 0)
    scan = camera_service.get_scan(after_ts=after)
    return jsonify(ok=True, scan=scan, camera=camera_service.status_text)


@mainwindow_bp.route("/api/scan/manual", methods=["POST"])
@api_login_required
def scan_manual():
    d = request.get_json(silent=True) or {}
    value = (d.get("value") or "").strip()
    if not value:
        return jsonify(ok=False, error="Enter a trolley number / barcode"), 400
    camera_service.push_manual(value)
    return jsonify(ok=True)


# ---------------------------------------------------------------- helpers
def _get_or_create_trolley(trolley_no: str) -> int:
    row = fetch_one("SELECT trolley_id FROM dbo.Trolleys WHERE trolley_no = ?;",
                    (trolley_no,))
    if row:
        return row["trolley_id"]
    return execute_insert("INSERT INTO dbo.Trolleys (trolley_no) VALUES (?);",
                          (trolley_no,))


def _open_movement(trolley_no: str) -> dict | None:
    return fetch_one(
        "SELECT m.movement_id, t.trolley_no, c.customer_name, k.truck_no, "
        "m.operator_name, m.supervisor_name, m.out_time, "
        "DATEDIFF(DAY, m.out_time, SYSDATETIME()) AS days_out "
        "FROM dbo.TrolleyMovements m "
        "JOIN dbo.Trolleys t  ON t.trolley_id = m.trolley_id "
        "JOIN dbo.Customers c ON c.customer_id = m.customer_id "
        "JOIN dbo.Trucks k    ON k.truck_id = m.truck_id "
        "WHERE t.trolley_no = ? AND m.status = 'OUT';",
        (trolley_no,))


# ---------------------------------------------------------------- status
@mainwindow_bp.route("/api/trolley/status/<trolley_no>")
@api_login_required
def trolley_status(trolley_no: str):
    trolley_no = trolley_no.strip()
    open_mov = _open_movement(trolley_no)
    if open_mov:
        open_mov["out_time"] = open_mov["out_time"].strftime("%d-%m-%Y %H:%M")
        return jsonify(ok=True, state="OUT", movement=open_mov)

    last = fetch_one(
        "SELECT TOP 1 status, out_time, in_time, customer_name, truck_no "
        "FROM dbo.vw_TrolleyHistory WHERE trolley_no = ? ORDER BY out_time DESC;",
        (trolley_no,))
    if last:
        return jsonify(ok=True, state="RETURNED",
                       message=f"Trolley {trolley_no} is already inside (last returned "
                               f"{last['in_time'].strftime('%d-%m-%Y %H:%M') if last['in_time'] else '—'})")
    return jsonify(ok=True, state="NEW",
                   message=f"Trolley {trolley_no} has no movement history yet")


# ---------------------------------------------------------------- OUT
@mainwindow_bp.route("/api/trolley/out", methods=["POST"])
@api_login_required
def trolley_out():
    d = request.get_json(silent=True) or {}
    trolley_no = (d.get("trolley_no") or "").strip()
    method = (d.get("entry_method") or "MANUAL").upper()
    customer_id = d.get("customer_id")
    truck_id = d.get("truck_id")
    operator = (d.get("operator_name") or "").strip()
    supervisor = (d.get("supervisor_name") or "").strip()

    if not trolley_no:
        return jsonify(ok=False, error="No trolley number scanned"), 400
    if not customer_id or not truck_id:
        return jsonify(ok=False, error="Select customer and truck"), 400
    if not operator or not supervisor:
        return jsonify(ok=False, error="Enter operator and supervisor name"), 400
    if method not in ("QR", "BARCODE", "MANUAL"):
        method = "MANUAL"

    try:
        already = _open_movement(trolley_no)
        if already:
            return jsonify(ok=False, error=f"Trolley {trolley_no} is already OUT "
                           f"(to {already['customer_name']} since "
                           f"{already['out_time'].strftime('%d-%m-%Y')})"), 409

        trolley_id = _get_or_create_trolley(trolley_no)
        movement_id = execute_insert(
            "INSERT INTO dbo.TrolleyMovements (trolley_id, customer_id, truck_id, "
            "operator_name, supervisor_name, out_entry_method, out_by_user, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 'OUT');",
            (trolley_id, int(customer_id), int(truck_id),
             operator, supervisor, method, session["user_id"]))
        return jsonify(ok=True, movement_id=movement_id,
                       message=f"Trolley {trolley_no} dispatched — movement #{movement_id} saved")
    except Exception as exc:                              # noqa: BLE001
        return jsonify(ok=False, error="Database operation failed. Check the local database configuration."), 500


# ---------------------------------------------------------------- IN
@mainwindow_bp.route("/api/trolley/in", methods=["POST"])
@api_login_required
def trolley_in():
    d = request.get_json(silent=True) or {}
    trolley_no = (d.get("trolley_no") or "").strip()
    method = (d.get("entry_method") or "MANUAL").upper()
    if not trolley_no:
        return jsonify(ok=False, error="No trolley number scanned"), 400
    if method not in ("QR", "BARCODE", "MANUAL"):
        method = "MANUAL"

    try:
        mov = _open_movement(trolley_no)
        if not mov:
            return jsonify(ok=False,
                           error=f"Trolley {trolley_no} has no open OUT record — "
                                 "nothing to receive"), 404
        execute(
            "UPDATE dbo.TrolleyMovements SET status='RETURNED', "
            "in_time=SYSDATETIME(), in_by_user=?, in_entry_method=? "
            "WHERE movement_id=?;",
            (session["user_id"], method, mov["movement_id"]))
        return jsonify(ok=True, movement=dict(
            movement_id=mov["movement_id"],
            trolley_no=mov["trolley_no"],
            customer_name=mov["customer_name"],
            truck_no=mov["truck_no"],
            operator_name=mov["operator_name"],
            supervisor_name=mov["supervisor_name"],
            out_time=mov["out_time"].strftime("%d-%m-%Y %H:%M"),
            days_out=mov["days_out"]),
            message=f"Trolley {trolley_no} received back — status updated to RETURNED")
    except Exception as exc:                              # noqa: BLE001
        return jsonify(ok=False, error="Database operation failed. Check the local database configuration."), 500
