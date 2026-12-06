"""Blueprint pelacakan pesanan / Pesanan Saya (milik Anggota 3).

Placeholder awal dari fondasi CP1. Pertahankan nama `orders_bp`,
`url_prefix="/orders"`, dan endpoint `my_orders` saat mengisi fitur.
"""

from flask import Blueprint, render_template

orders_bp = Blueprint("orders", __name__, url_prefix="/orders")


@orders_bp.route("/")
def my_orders():
    """Halaman Pesanan Saya dengan 2 tab (dikerjakan Anggota 3 di CP6)."""
    return render_template(
        "placeholder.html",
        page_title="Pesanan Saya",
        owner="Anggota 3 (Tracking COD)",
        description="Pelacakan status pesanan sebagai Penitip maupun Agen, upload struk, dan PIN 4-digit.",
    )
