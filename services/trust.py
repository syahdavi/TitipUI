"""Layanan statistik reputasi dan Trust Score pengguna.

Versi awal (CP1): menghitung rata-rata rating, jumlah transaksi selesai,
dan jumlah pembatalan. Aturan lengkap badge akan ditambahkan pada CP5.
"""

from constants import STATUS_SELESAI
from database import get_db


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
        "badge": "🆕 Pengguna Baru",  # Dilengkapi dengan determine_badge() di CP5
    }
