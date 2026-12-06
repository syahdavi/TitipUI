"""Aturan batas maksimal estimasi belanja COD berdasarkan reputasi akun.

Dipakai bersama oleh Mode 1 (`routes/broadcast.py`) dan Mode 2 (`routes/jastip.py`).
"""

from services.trust import get_user_stats

COD_LIMIT_NEW = 50_000
COD_LIMIT_TRUSTED = 150_000
TRUSTED_MIN_COMPLETED = 3
TRUSTED_MIN_RATING = 4.0


def limit_from_stats(completed_count, avg_rating):
    """Menentukan batas belanja COD (fungsi murni tanpa database).

    Akun naik dari Rp50.000 ke Rp150.000 setelah memiliki minimal 3 transaksi
    selesai dengan rata-rata rating >= 4.0.
    """
    if completed_count >= TRUSTED_MIN_COMPLETED and avg_rating >= TRUSTED_MIN_RATING:
        return COD_LIMIT_TRUSTED
    return COD_LIMIT_NEW


def get_cod_limit(user_id):
    """Mengembalikan batas maksimal estimasi belanja COD (int, rupiah) untuk `user_id`."""
    stats = get_user_stats(user_id)
    return limit_from_stats(stats["completed_count"], stats["avg_rating"])


def is_within_cod_limit(user_id, estimated_price):
    """True jika `estimated_price` berada dalam batas COD milik `user_id`."""
    if estimated_price < 0:
        raise ValueError("Estimasi harga tidak boleh negatif.")
    return estimated_price <= get_cod_limit(user_id)
