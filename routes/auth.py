"""Blueprint autentikasi: registrasi, login, dan logout (Anggota 1)."""

from flask import Blueprint, render_template

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register")
def register():
    """Halaman registrasi akun mahasiswa UI (dilengkapi di A1-CP2)."""
    return render_template(
        "placeholder.html",
        page_title="Daftar Akun",
        owner="Anggota 1 (CP2)",
        description="Form registrasi dengan validasi email @ui.ac.id, NPM 10 digit, dan password hashing.",
    )


@auth_bp.route("/login")
def login():
    """Halaman login berbasis session (dilengkapi di A1-CP2)."""
    return render_template(
        "placeholder.html",
        page_title="Masuk",
        owner="Anggota 1 (CP2)",
        description="Form login akun TitipUI dengan verifikasi password hash.",
    )


@auth_bp.route("/logout")
def logout():
    """Logout dan hapus session (dilengkapi di A1-CP2)."""
    return render_template(
        "placeholder.html",
        page_title="Keluar",
        owner="Anggota 1 (CP2)",
        description="Penghapusan session login pengguna.",
    )
