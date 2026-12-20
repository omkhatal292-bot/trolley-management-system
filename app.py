"""
app.py — entry point.

Normal run  :  python app.py            -> Flask in a thread + pywebview desktop window
Dev run     :  python app.py --browser  -> Flask only; open http://127.0.0.1:8060/login
"""
import os
import sys
import time
import threading
import configparser

from flask import Flask, redirect, url_for

from db.connection import test_connection
from vision.camera import camera_service

from login import login_bp
from registration import registration_bp
from mainwindow import mainwindow_bp
from customer import customer_bp
from truck import truck_bp
from masters import masters_bp

BASE = os.path.dirname(os.path.abspath(__file__))
cfg = configparser.ConfigParser()
cfg.read(os.path.join(BASE, "config.ini"))
HOST = cfg.get("app", "host", fallback="127.0.0.1")
PORT = int(cfg.get("app", "port", fallback="8060"))
TITLE = cfg.get("app", "window_title", fallback="TMS Trolley Management System")


def create_app() -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.secret_key = os.environ.get("FLASK_SECRET_KEY")
    if not app.secret_key:
        raise RuntimeError("Set FLASK_SECRET_KEY before starting the application.")
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

    app.register_blueprint(login_bp)
    app.register_blueprint(registration_bp)
    app.register_blueprint(mainwindow_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(truck_bp)
    app.register_blueprint(masters_bp)

    @app.route("/home")
    def home():
        return redirect(url_for("login.login_page"))

    return app


def run_flask(app: Flask) -> None:
    app.run(host=HOST, port=PORT, debug=False, use_reloader=False, threaded=True)


def main() -> None:
    app = create_app()
    ok, msg = test_connection()
    print(("[DB OK] " if ok else "[DB FAIL] ") + msg)
    if not ok:
        print("        Check config.ini [database] and that SQL Server is running.")

    camera_service.start()

    if "--browser" in sys.argv:                       # development mode
        print(f"Open http://{HOST}:{PORT}/login")
        run_flask(app)
        return

    threading.Thread(target=run_flask, args=(app,), daemon=True).start()
    time.sleep(1.0)                                   # let Flask bind

    import webview                                    # pywebview desktop window
    webview.create_window(TITLE, f"http://{HOST}:{PORT}/login",
                          width=1380, height=840, min_size=(1024, 700))
    webview.start()


if __name__ == "__main__":
    main()
