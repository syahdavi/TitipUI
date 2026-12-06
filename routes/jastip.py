"""Blueprint Mode 2: Open Jastip / Jadwal Agen (milik Anggota 3).

Placeholder awal dari fondasi CP1. Pertahankan nama `jastip_bp`,
`url_prefix="/jastip"`, dan endpoint `list_agents` saat mengisi fitur.
"""

from flask import Blueprint, render_template

jastip_bp = Blueprint("jastip", __name__, url_prefix="/jastip")


@jastip_bp.route("/")
def list_agents():
    """Halaman daftar agen jastip tersedia (dikerjakan Anggota 3 di CP4)."""
    return render_template(
        "placeholder.html",
        page_title="Open Jastip (Agen Tersedia)",
        owner="Anggota 3 (Mode 2)",
        description="Daftar jadwal agen aktif di kantin UI lengkap dengan kuota dan filter jam.",
    )
