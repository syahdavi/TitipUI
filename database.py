"""Modul koneksi dan inisialisasi database SQLite untuk TitipUI."""

import os
import sqlite3
from flask import Flask, current_app, g

import config

SCHEMA_PATH = os.path.join(config.BASE_DIR, "schema.sql")


def get_db():
    """Mengembalikan koneksi SQLite yang berlaku untuk request saat ini.

    Koneksi disimpan di objek `flask.g` agar satu request HTTP cukup
    membuka satu koneksi saja. `row_factory` diatur ke `sqlite3.Row`
    sehingga kolom dapat diakses dengan nama, misalnya `row["nama"]`.
    """
    if "db" not in g:
        db_path = current_app.config.get("DATABASE", config.DATABASE)
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(error=None):
    """Menutup koneksi database di akhir setiap request (teardown)."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def upgrade_slot_dates():
    """Isi tanggal jadwal lama dari waktu pembuatannya di zona WIB."""
    db = get_db()
    with db:
        db.execute("BEGIN IMMEDIATE")
        columns = db.execute("PRAGMA table_info(open_jastips)").fetchall()
        if not columns:
            raise ValueError("Database belum berisi tabel Open Jastip.")
        if "service_date" not in {column["name"] for column in columns}:
            db.execute("ALTER TABLE open_jastips ADD COLUMN service_date TEXT")
        db.execute("""
            UPDATE open_jastips SET service_date = date(created_at, '+7 hours')
            WHERE service_date IS NULL
        """)


def init_db():
    """Membuat ulang seluruh tabel berdasarkan file `schema.sql`."""
    db = get_db()
    with open(SCHEMA_PATH, "r", encoding="utf-8") as schema_file:
        db.executescript(schema_file.read())
    db.commit()


if __name__ == "__main__":
    temp_app = Flask(__name__)
    temp_app.config.from_object("config")
    temp_app.teardown_appcontext(close_db)
    with temp_app.app_context():
        init_db()
    print(f"Database berhasil diinisialisasi di: {config.DATABASE}")
