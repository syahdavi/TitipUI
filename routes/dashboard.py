"""Blueprint dashboard analitik kantin dengan Chart.js (Anggota 1 — CP6)."""

from flask import Blueprint, jsonify, render_template, session

from constants import (
    STATUS_DIBATALKAN,
    STATUS_DISETUJUI,
    STATUS_NEGOSIASI,
    STATUS_SEDANG_DIBELI,
    STATUS_SELESAI,
    STATUS_SIAP_DIANTAR,
    STATUS_TERBUKA,
)
from database import get_db
from helpers import login_required

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")

# Urutan, label tampilan, dan warna status mengikuti palette Variasi A
STATUS_META = (
    (STATUS_SELESAI, "Selesai", "#0F172A"),
    (STATUS_SIAP_DIANTAR, "Siap Diantar", "#FACC15"),
    (STATUS_SEDANG_DIBELI, "Sedang Dibeli", "#EAB308"),
    (STATUS_DISETUJUI, "Disetujui", "#334155"),
    (STATUS_NEGOSIASI, "Negosiasi", "#64748B"),
    (STATUS_TERBUKA, "Terbuka", "#94A3B8"),
    (STATUS_DIBATALKAN, "Dibatalkan", "#CBD5E1"),
)


def _get_personal_summary(db, user_id):
    """Hitung ringkasan transaksi selesai & total fee untuk user yang login."""
    selesai_penitip = db.execute(
        "SELECT COUNT(*) FROM orders WHERE status = ? AND requester_id = ?",
        (STATUS_SELESAI, user_id),
    ).fetchone()[0]

    agen_row = db.execute(
        """
        SELECT
            COUNT(*) AS selesai_agen,
            COALESCE(SUM(agreed_fee), 0) AS total_fee
        FROM orders
        WHERE status = ? AND runner_id = ?
        """,
        (STATUS_SELESAI, user_id),
    ).fetchone()

    return {
        "selesai_penitip": int(selesai_penitip),
        "selesai_agen": int(agen_row["selesai_agen"]),
        "total_fee": int(agen_row["total_fee"]),
    }


def build_hourly_series(hour_counts):
    """Susun deret jam 08:00–17:00 (plus jam luar rentang jika ada pesanan)."""
    hours = set(range(8, 18))
    parsed_counts = {}
    for hour_str, count in hour_counts.items():
        if hour_str and str(hour_str).isdigit():
            h = int(hour_str)
            if 0 <= h <= 23:
                hours.add(h)
                parsed_counts[h] = int(count)

    sorted_hours = sorted(hours)
    labels = [f"{h:02d}:00" for h in sorted_hours]
    values = [parsed_counts.get(h, 0) for h in sorted_hours]

    peak_count = max(values) if values else 0
    peak_hours = (
        [label for label, val in zip(labels, values) if val == peak_count]
        if peak_count > 0
        else []
    )
    return {
        "labels": labels,
        "values": values,
        "peak_hours": peak_hours,
        "peak_count": peak_count,
    }


@dashboard_bp.route("/")
@login_required
def index():
    """Halaman dashboard analitik interaktif (grafik dimuat via fetch JSON)."""
    db = get_db()
    ringkasan = _get_personal_summary(db, session["user_id"])
    return render_template("dashboard/index.html", ringkasan=ringkasan)


@dashboard_bp.route("/data")
@login_required
def data():
    """Endpoint JSON berisi data statistik kantin, status, jam, dan ringkasan."""
    db = get_db()
    user_id = session["user_id"]

    # 1. Jumlah pesanan per kantin (urut paling ramai)
    canteen_rows = db.execute(
        """
        SELECT
            c.nama_kantin,
            c.fakultas,
            COUNT(o.id) AS total
        FROM canteens c
        LEFT JOIN orders o ON o.canteen_id = c.id
        GROUP BY c.id
        ORDER BY total DESC, c.fakultas ASC
        """
    ).fetchall()

    per_kantin = {
        "labels": [row["fakultas"] for row in canteen_rows],
        "full_names": [row["nama_kantin"] for row in canteen_rows],
        "values": [int(row["total"]) for row in canteen_rows],
    }

    # 2. Distribusi pesanan per status
    status_rows = db.execute(
        "SELECT status, COUNT(*) AS total FROM orders GROUP BY status"
    ).fetchall()
    status_map = {row["status"]: int(row["total"]) for row in status_rows}
    total_orders = sum(status_map.values())

    per_status_labels = []
    per_status_keys = []
    per_status_values = []
    per_status_colors = []
    for key, label, color in STATUS_META:
        cnt = status_map.get(key, 0)
        if cnt > 0:
            per_status_keys.append(key)
            per_status_labels.append(label)
            per_status_values.append(cnt)
            per_status_colors.append(color)

    per_status = {
        "keys": per_status_keys,
        "labels": per_status_labels,
        "values": per_status_values,
        "colors": per_status_colors,
        "total": total_orders,
    }

    # 3. Distribusi pesanan per jam pengambilan ("HH:MM" -> "HH")
    hour_rows = db.execute(
        """
        SELECT substr(pickup_time, 1, 2) AS jam, COUNT(*) AS total
        FROM orders
        WHERE pickup_time IS NOT NULL AND length(pickup_time) >= 2
        GROUP BY jam
        ORDER BY jam ASC
        """
    ).fetchall()
    per_jam = build_hourly_series({row["jam"]: row["total"] for row in hour_rows})

    # 4. Ringkasan pribadi user yang sedang login
    ringkasan = _get_personal_summary(db, user_id)

    return jsonify(
        {
            "per_kantin": per_kantin,
            "per_status": per_status,
            "per_jam": per_jam,
            "ringkasan": ringkasan,
        }
    )
