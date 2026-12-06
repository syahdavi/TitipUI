"""Blueprint autentikasi: registrasi, login, dan logout (Anggota 1 — CP2)."""

import sqlite3
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from constants import FAKULTAS_LIST
from database import get_db
from services.validators import (
    is_strong_password,
    is_valid_npm,
    is_valid_ui_email,
    is_valid_wa,
    normalize_wa,
)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Halaman registrasi akun mahasiswa UI dengan validasi regex dan hashing."""
    if "user_id" in session:
        return redirect(url_for("broadcast.feed"))

    form_data = {}
    errors = []

    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        npm = request.form.get("npm", "").strip()
        email_ui = request.form.get("email_ui", "").strip().lower()
        fakultas = request.form.get("fakultas", "").strip()
        no_wa_raw = request.form.get("no_wa", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Simpan isian (tanpa password) agar tidak hilang jika validasi gagal
        form_data = {
            "nama": nama,
            "npm": npm,
            "email_ui": email_ui,
            "fakultas": fakultas,
            "no_wa": no_wa_raw,
        }

        if len(nama) < 2:
            errors.append("Nama lengkap minimal 2 karakter.")
        if not is_valid_npm(npm):
            errors.append("NPM wajib berupa tepat 10 digit angka.")
        if not is_valid_ui_email(email_ui):
            errors.append("Email wajib berformat valid dan berakhiran @ui.ac.id.")
        if fakultas not in FAKULTAS_LIST:
            errors.append("Silakan pilih fakultas yang tersedia pada daftar.")
        if not is_valid_wa(no_wa_raw):
            errors.append("Nomor WhatsApp harus diawali 08 atau 628 (10–14 digit).")
        if not is_strong_password(password):
            errors.append("Password minimal 8 karakter serta mengandung huruf dan angka.")
        elif password != confirm_password:
            errors.append("Konfirmasi password tidak cocok.")

        db = get_db()
        if not errors:
            existing_email = db.execute(
                "SELECT id FROM users WHERE email_ui = ?",
                (email_ui,),
            ).fetchone()
            if existing_email:
                errors.append("Email @ui.ac.id tersebut sudah terdaftar.")

            existing_npm = db.execute(
                "SELECT id FROM users WHERE npm = ?",
                (npm,),
            ).fetchone()
            if existing_npm:
                errors.append("NPM tersebut sudah terdaftar.")

        if not errors:
            no_wa_clean = normalize_wa(no_wa_raw)
            password_hash = generate_password_hash(password)
            try:
                db.execute(
                    """
                    INSERT INTO users (nama, npm, email_ui, password_hash, fakultas, no_wa)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (nama, npm, email_ui, password_hash, fakultas, no_wa_clean),
                )
                db.commit()
            except sqlite3.IntegrityError:
                errors.append("Email atau NPM sudah terdaftar. Silakan login.")
            else:
                flash("Registrasi berhasil! Silakan login dengan akun barumu.", "success")
                return redirect(url_for("auth.login"))

    return render_template(
        "auth/register.html",
        fakultas_list=FAKULTAS_LIST,
        form_data=form_data,
        errors=errors,
    )


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Halaman login berbasis session Flask."""
    if "user_id" in session:
        return redirect(url_for("broadcast.feed"))

    email_ui = ""
    if request.method == "POST":
        email_ui = request.form.get("email_ui", "").strip().lower()
        password = request.form.get("password", "")

        db = get_db()
        user = db.execute(
            "SELECT id, nama, email_ui, password_hash FROM users WHERE email_ui = ?",
            (email_ui,),
        ).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Email UI atau password salah. Silakan coba lagi.", "error")
        else:
            session.clear()
            session["user_id"] = user["id"]
            session["nama"] = user["nama"]
            flash(f"Selamat datang kembali, {user['nama']}!", "success")
            return redirect(url_for("broadcast.feed"))

    return render_template("auth/login.html", email_ui=email_ui)


@auth_bp.route("/logout")
def logout():
    """Hapus session login dan arahkan pengguna kembali ke beranda."""
    session.clear()
    flash("Kamu telah keluar dari akun TitipUI.", "success")
    return redirect(url_for("index"))
