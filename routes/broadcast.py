"""Blueprint Mode 1: Menu Siaran / Request Titip (milik Anggota 2).

Placeholder awal dari fondasi CP1. Pertahankan nama `broadcast_bp`,
`url_prefix="/broadcast"`, dan endpoint `feed` saat mengisi fitur.
"""

from flask import Blueprint, render_template
from fee_calculator import hitung_rekomendasi_fee, cek_batas_cod

broadcast_bp = Blueprint("broadcast", __name__, url_prefix="/broadcast")


@broadcast_bp.route("/")
def feed():
    """Halaman feed Menu Siaran (dikerjakan Anggota 2 di CP4)."""
    rekomendasi_fee = hitung_rekomendasi_fee(30000, 2)
    status_cod = cek_batas_cod(30000)
    info_kalkulator = f" | Rekomendasi Fee: Rp{rekomendasi_fee:,} | COD: {status_cod['pesan']}"
    return render_template(
        "broadcast/feed.html",
        page_title="Menu Siaran (Request Titip)",
        owner="Anggota 2 (Mode 1)",
        description="Daftar pesanan titip terbuka lengkap dengan pencarian, filter, ambil langsung, dan tawar fee." + info_kalkulator,
        rekomendasi_fee=rekomendasi_fee,
        status_cod=status_cod,
    )
