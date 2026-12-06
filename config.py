"""Konfigurasi dasar aplikasi web TitipUI."""

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Gunakan environment variable SECRET_KEY saat produksi;
# nilai default di bawah hanya untuk pengembangan lokal.
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-titipui-ganti-saat-produksi")

DATABASE = os.path.join(BASE_DIR, "titipui.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # Batas ukuran upload foto struk: 2 MB
