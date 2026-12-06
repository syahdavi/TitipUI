"""Blueprint profil, reputasi, dan rating/ulasan (Anggota 1)."""

from flask import Blueprint, render_template

profile_bp = Blueprint("profile", __name__)


@profile_bp.route("/profile")
def my_profile():
    """Halaman profil pengguna yang sedang login (dilengkapi di A1-CP3)."""
    return render_template(
        "placeholder.html",
        page_title="Profil Saya",
        owner="Anggota 1 (CP3)",
        description="Statistik rating bintang, jumlah transaksi selesai, jumlah batal, dan Trust Badge.",
    )


@profile_bp.route("/profile/<int:user_id>")
def view_profile(user_id):
    """Halaman profil publik pengguna lain (dilengkapi di A1-CP3)."""
    return render_template(
        "placeholder.html",
        page_title=f"Profil Pengguna #{user_id}",
        owner="Anggota 1 (CP3)",
        description="Reputasi dan ulasan terbaru pengguna lain (tanpa nomor WhatsApp).",
    )


@profile_bp.route("/review/<int:order_id>")
def review(order_id):
    """Form rating dan ulasan setelah pesanan selesai (dilengkapi di A1-CP4)."""
    return render_template(
        "placeholder.html",
        page_title=f"Beri Ulasan Pesanan #{order_id}",
        owner="Anggota 1 (CP4)",
        description="Pemberian rating 1–5 bintang dan komentar singkat antara penitip & agen.",
    )
