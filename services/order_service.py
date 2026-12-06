"""Aturan bersama untuk transaksi COD kedua mode TitipUI."""
import secrets

from constants import (
    STATUS_DIBATALKAN, STATUS_DISETUJUI, STATUS_NEGOSIASI, STATUS_SEDANG_DIBELI,
    STATUS_SELESAI, STATUS_SIAP_DIANTAR, STATUS_TERBUKA,
)
from database import get_db

ALLOWED_TRANSITIONS = {
    STATUS_TERBUKA: {STATUS_NEGOSIASI, STATUS_DISETUJUI, STATUS_DIBATALKAN},
    STATUS_NEGOSIASI: {STATUS_TERBUKA, STATUS_DISETUJUI, STATUS_DIBATALKAN},
    STATUS_DISETUJUI: {STATUS_SEDANG_DIBELI, STATUS_DIBATALKAN},
    STATUS_SEDANG_DIBELI: {STATUS_SIAP_DIANTAR, STATUS_DIBATALKAN},
    STATUS_SIAP_DIANTAR: {STATUS_SELESAI, STATUS_DIBATALKAN},
    STATUS_SELESAI: set(),
    STATUS_DIBATALKAN: set(),
}
IN_PROGRESS = (STATUS_DISETUJUI, STATUS_SEDANG_DIBELI, STATUS_SIAP_DIANTAR)


def generate_pin():
    """Hasilkan empat digit acak, termasuk kemungkinan nol di depan."""
    return f"{secrets.randbelow(10000):04d}"


def can_change_status(current, new):
    """Periksa transisi terhadap aturan kedua mode."""
    return new in ALLOWED_TRANSITIONS.get(current, set())


def can_see_contact(order):
    """Kontak dapat dibagikan ke peserta setelah pesanan disetujui."""
    return order["status"] in (*IN_PROGRESS, STATUS_SELESAI)


def should_penalize_cancel(status):
    """Pembatalan dikenai penalti selama kesepakatan sedang berlangsung."""
    return status in IN_PROGRESS


def verify_pin(saved_pin, entered_pin):
    """Cocokkan empat digit sebagai teks agar nol awal tetap bermakna."""
    entered = (entered_pin or "").strip()
    return bool(saved_pin and len(entered) == 4 and entered.isascii()
                and entered.isdigit() and secrets.compare_digest(saved_pin, entered))


def change_status(order_id, new_status):
    """Simpan transisi yang sah beserta perubahan sebelumnya pada koneksi ini."""
    db = get_db()
    row = db.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row is None or not can_change_status(row["status"], new_status):
        return False
    updated = db.execute(
        "UPDATE orders SET status = ? WHERE id = ? AND status = ?",
        (new_status, order_id, row["status"]),
    )
    if updated.rowcount != 1:
        return False
    db.commit()
    return True
