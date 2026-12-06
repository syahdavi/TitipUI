"""Blueprint dashboard analitik kantin dengan Chart.js (Anggota 1)."""

from flask import Blueprint, render_template

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("/")
def index():
    """Halaman dashboard analitik interaktif (dilengkapi di A1-CP6)."""
    return render_template(
        "placeholder.html",
        page_title="Dashboard Analitik",
        owner="Anggota 1 (CP6)",
        description="Grafik Chart.js kantin paling ramai, distribusi status/jam, dan ringkasan pribadi.",
    )
