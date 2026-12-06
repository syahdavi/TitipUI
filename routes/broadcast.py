"""Blueprint Mode 1: Menu Siaran / Request Titip (milik Anggota 2).

Placeholder awal dari fondasi CP1. Pertahankan nama `broadcast_bp`,
`url_prefix="/broadcast"`, dan endpoint `feed` saat mengisi fitur.
"""

from flask import Blueprint, render_template

broadcast_bp = Blueprint("broadcast", __name__, url_prefix="/broadcast")


@broadcast_bp.route("/")
def feed():
    """Halaman feed Menu Siaran (dikerjakan Anggota 2 di CP4)."""
    return render_template(
        "placeholder.html",
        page_title="Menu Siaran (Request Titip)",
        owner="Anggota 2 (Mode 1)",
        description="Daftar pesanan titip terbuka lengkap dengan pencarian, filter, ambil langsung, dan tawar fee.",
    )
