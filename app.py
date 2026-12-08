"""Titik masuk utama (entry point) aplikasi web Flask TitipUI."""

import sqlite3
from flask import Flask, flash, redirect, render_template, request, url_for

from constants import SLOT_OPEN, SOURCE_BROADCAST, STATUS_NEGOSIASI, STATUS_TERBUKA
from database import close_db, get_db, upgrade_slot_dates
from helpers import current_user
from routes.auth import auth_bp
from routes.broadcast import broadcast_bp
from routes.peta import peta_bp
from routes.dashboard import dashboard_bp
from routes.jastip import jastip_bp
from routes.orders import orders_bp
from routes.profile import profile_bp

app = Flask(__name__)
app.config.from_object("config")
app.cli.command("upgrade-jadwal")(upgrade_slot_dates)

# Tutup koneksi SQLite otomatis setiap selesai menangani request
app.teardown_appcontext(close_db)

# Daftarkan modul halaman dan layanan TitipUI.
app.register_blueprint(auth_bp)
app.register_blueprint(profile_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(peta_bp)
app.register_blueprint(broadcast_bp)
app.register_blueprint(jastip_bp)
app.register_blueprint(orders_bp)


@app.context_processor
def inject_user():
    """Suntikkan variabel `user` ke seluruh template Jinja2 secara otomatis."""
    try:
        return {"user": current_user()}
    except sqlite3.OperationalError:
        return {"user": None}


@app.template_filter("rupiah")
def format_rupiah(value):
    """Format angka bulat menjadi string Rupiah, misal 25000 -> 'Rp25.000'."""
    if value is None:
        return "Rp0"
    try:
        return f"Rp{int(value):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "Rp0"


@app.errorhandler(413)
def handle_file_too_large(_error):
    """Tangani upload file yang melebihi MAX_CONTENT_LENGTH (2 MB)."""
    flash("Ukuran file terlalu besar. Maksimal 2 MB.", "error")
    return redirect(request.referrer or url_for("index"))


@app.route("/")
def index():
    """Halaman utama (landing page) TitipUI dengan ringkasan data aktif."""
    stats = {"canteens": 0, "open_orders": 0, "open_slots": 0}
    db_ready = True
    try:
        db = get_db()
        stats["canteens"] = db.execute(
            "SELECT COUNT(*) FROM canteens"
        ).fetchone()[0]
        stats["open_orders"] = db.execute(
            "SELECT COUNT(*) FROM orders WHERE source_type = ? AND status IN (?, ?)",
            (SOURCE_BROADCAST, STATUS_TERBUKA, STATUS_NEGOSIASI),
        ).fetchone()[0]
        stats["open_slots"] = db.execute(
            "SELECT COUNT(*) FROM open_jastips WHERE status = ? AND service_date = date('now', '+7 hours')",
            (SLOT_OPEN,),
        ).fetchone()[0]
    except sqlite3.OperationalError:
        db_ready = False

    return render_template("index.html", stats=stats, db_ready=db_ready)


if __name__ == "__main__":
    app.run(debug=True)
