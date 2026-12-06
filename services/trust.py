"""Layanan statistik reputasi dan Trust Score pengguna (Anggota 1 — CP1 & CP5).

Logika penentuan badge dipisahkan menjadi fungsi murni `determine_badge()`
agar mudah dibaca dan diuji dengan `pytest` tanpa perlu database.
"""

from constants import STATUS_SELESAI
from database import get_db

BADGE_WARNING = "⚠️ Perlu Hati-hati"
BADGE_TRUSTED = "🏅 Terpercaya"
BADGE_ACTIVE = "✅ Aktif"
BADGE_NEW = "🆕 Pengguna Baru"


def determine_badge(avg_rating, completed_count, cancel_count):
    """Menentukan Trust Badge berdasarkan riwayat reputasi pengguna.

    Urutan pengecekan penting: penalti pembatalan (`cancel_count >= 3`)
    selalu diperiksa lebih dulu agar akun yang sering membatalkan pesanan
    tidak tetap mendapat badge Terpercaya.
    """
    if cancel_count >= 3:
        return BADGE_WARNING
    if completed_count >= 5 and avg_rating >= 4.5:
        return BADGE_TRUSTED
    if completed_count >= 1:
        return BADGE_ACTIVE
    return BADGE_NEW


def get_user_stats(user_id):
    """Mengembalikan ringkasan reputasi pengguna dalam bentuk dict.

    Returns:
        dict: {
            "avg_rating": float,
            "completed_count": int,
            "cancel_count": int,
            "badge": str,
        }
    """
    db = get_db()

    rating_row = db.execute(
        "SELECT AVG(rating) AS avg_rating FROM reviews WHERE reviewee_id = ?",
        (user_id,),
    ).fetchone()
    avg_rating = (
        round(float(rating_row["avg_rating"]), 1)
        if rating_row and rating_row["avg_rating"] is not None
        else 0.0
    )

    completed_row = db.execute(
        """
        SELECT COUNT(*) AS total
        FROM orders
        WHERE status = ?
          AND (requester_id = ? OR runner_id = ?)
        """,
        (STATUS_SELESAI, user_id, user_id),
    ).fetchone()
    completed_count = int(completed_row["total"]) if completed_row else 0

    user_row = db.execute(
        "SELECT cancel_count FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    cancel_count = int(user_row["cancel_count"]) if user_row else 0

    return {
        "avg_rating": avg_rating,
        "completed_count": completed_count,
        "cancel_count": cancel_count,
        "badge": determine_badge(avg_rating, completed_count, cancel_count),
    }
