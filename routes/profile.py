"""Blueprint profil, reputasi, dan rating/ulasan (Anggota 1 — CP3 & CP4)."""

from datetime import datetime
from flask import Blueprint, render_template, session

from constants import STATUS_SELESAI
from database import get_db
from helpers import login_required
from services.trust import get_user_stats

profile_bp = Blueprint("profile", __name__)

BULAN_ID = (
    "",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "Mei",
    "Jun",
    "Jul",
    "Agu",
    "Sep",
    "Okt",
    "Nov",
    "Des",
)


def _format_tanggal_id(timestamp_str):
    """Ubah string timestamp SQLite (`YYYY-MM-DD HH:MM:SS`) ke format `6 Des 2026`."""
    if not timestamp_str:
        return "-"
    raw = str(timestamp_str).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(raw[:19], fmt)
            return f"{dt.day} {BULAN_ID[dt.month]} {dt.year}"
        except ValueError:
            continue
    return raw


def _get_initials(nama):
    """Ambil maksimal 2 huruf inisial kapital dari nama pengguna."""
    parts = [part for part in str(nama).strip().split() if part]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][0].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def _badge_style(badge_text):
    """Kembalikan class Tailwind yang sesuai dengan jenis Trust Badge."""
    if "Hati-hati" in badge_text:
        return "bg-rose-50 border-rose-300 text-rose-800"
    if "Terpercaya" in badge_text:
        return "bg-makara-soft border-makara text-navy"
    if "Aktif" in badge_text:
        return "bg-emerald-50 border-emerald-300 text-emerald-800"
    return "bg-canvas border-line text-ink-muted"


def _render_user_profile(user_id):
    """Ambil data reputasi & 5 ulasan terbaru lalu render halaman profil.

    Demi privasi, query secara eksplisit TIDAK mengambil kolom `no_wa`
    maupun `password_hash`.
    """
    db = get_db()
    profile_user = db.execute(
        """
        SELECT id, nama, fakultas, cancel_count, created_at
        FROM users
        WHERE id = ?
        """,
        (user_id,),
    ).fetchone()

    if profile_user is None:
        return (
            render_template(
                "placeholder.html",
                page_title="Pengguna Tidak Ditemukan",
                owner="Profil",
                description=f"Akun dengan ID #{user_id} tidak ditemukan di sistem TitipUI.",
            ),
            404,
        )

    stats = get_user_stats(user_id)

    review_count = db.execute(
        "SELECT COUNT(*) FROM reviews WHERE reviewee_id = ?",
        (user_id,),
    ).fetchone()[0]

    completed_as_requester = db.execute(
        "SELECT COUNT(*) FROM orders WHERE status = ? AND requester_id = ?",
        (STATUS_SELESAI, user_id),
    ).fetchone()[0]

    completed_as_runner = db.execute(
        "SELECT COUNT(*) FROM orders WHERE status = ? AND runner_id = ?",
        (STATUS_SELESAI, user_id),
    ).fetchone()[0]

    total_tracked = stats["completed_count"] + stats["cancel_count"]
    completion_rate = (
        round((stats["completed_count"] / total_tracked) * 100)
        if total_tracked > 0
        else None
    )

    recent_rows = db.execute(
        """
        SELECT
            r.id,
            r.rating,
            r.comment,
            r.created_at,
            r.reviewer_id,
            u.nama AS reviewer_nama,
            u.fakultas AS reviewer_fakultas,
            o.runner_id AS order_runner_id
        FROM reviews r
        JOIN users u ON u.id = r.reviewer_id
        JOIN orders o ON o.id = r.order_id
        WHERE r.reviewee_id = ?
        ORDER BY r.created_at DESC, r.id DESC
        LIMIT 5
        """,
        (user_id,),
    ).fetchall()

    recent_reviews = [
        {
            "reviewer_id": row["reviewer_id"],
            "reviewer_nama": row["reviewer_nama"],
            "reviewer_fakultas": row["reviewer_fakultas"],
            "role_label": (
                "Sebagai Agen"
                if row["order_runner_id"] == user_id
                else "Sebagai Penitip"
            ),
            "rating": int(row["rating"]),
            "comment": (row["comment"] or "").strip(),
            "tanggal": _format_tanggal_id(row["created_at"]),
        }
        for row in recent_rows
    ]

    is_own_profile = session.get("user_id") == user_id

    return render_template(
        "profile/profile.html",
        profile_user=profile_user,
        initials=_get_initials(profile_user["nama"]),
        joined_date=_format_tanggal_id(profile_user["created_at"]),
        stats=stats,
        badge_class=_badge_style(stats["badge"]),
        review_count=review_count,
        completed_as_requester=completed_as_requester,
        completed_as_runner=completed_as_runner,
        completion_rate=completion_rate,
        recent_reviews=recent_reviews,
        is_own_profile=is_own_profile,
    )


@profile_bp.route("/profile")
@login_required
def my_profile():
    """Halaman profil pengguna yang sedang login."""
    return _render_user_profile(session["user_id"])


@profile_bp.route("/profile/<int:user_id>")
def view_profile(user_id):
    """Halaman profil publik pengguna lain (tanpa nomor WhatsApp)."""
    return _render_user_profile(user_id)


@profile_bp.route("/review/<int:order_id>")
def review(order_id):
    """Form rating dan ulasan setelah pesanan selesai (dilengkapi di A1-CP4)."""
    return render_template(
        "placeholder.html",
        page_title=f"Beri Ulasan Pesanan #{order_id}",
        owner="Anggota 1 (CP4)",
        description="Pemberian rating 1–5 bintang dan komentar singkat antara penitip & agen.",
    )
