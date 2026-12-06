"""Fungsi bantu bersama yang dipakai oleh seluruh route Flask."""

from functools import wraps
from flask import flash, redirect, session, url_for

from database import get_db


def login_required(view):
    """Decorator: hanya pengguna yang sudah login yang boleh membuka halaman."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Silakan login terlebih dahulu.", "error")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped_view


def current_user():
    """Mengembalikan baris user (`sqlite3.Row`) yang sedang login, atau `None`."""
    user_id = session.get("user_id")
    if user_id is None:
        return None
    return get_db().execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
