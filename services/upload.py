"""Validasi foto struk dan simpan dengan nama unik."""
from pathlib import Path
from uuid import uuid4

from flask import current_app

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
MAX_FILE_BYTES = 2 * 1024 * 1024


def is_allowed_file(filename):
    """Periksa ekstensi terakhir, termasuk nama dari ponsel dengan huruf besar."""
    return Path(filename or "").suffix.lower()[1:] in ALLOWED_EXTENSIONS


def save_receipt(file_storage):
    """Periksa nama, ukuran dan penanda format sebelum menyimpan foto."""
    if not file_storage or not file_storage.filename:
        raise ValueError("File struk wajib dipilih.")
    if not is_allowed_file(file_storage.filename):
        raise ValueError("Format file harus PNG, JPG, JPEG, atau WEBP.")
    stream = file_storage.stream
    stream.seek(0, 2)
    size = stream.tell()
    stream.seek(0)
    if size > MAX_FILE_BYTES:
        raise ValueError("Ukuran file maksimal 2 MB.")
    header = stream.read(12)
    stream.seek(0)
    ext = Path(file_storage.filename).suffix.lower()
    signatures = {
        ".png": header.startswith(b"\x89PNG\r\n\x1a\n"),
        ".jpg": header.startswith(b"\xff\xd8\xff"),
        ".jpeg": header.startswith(b"\xff\xd8\xff"),
        ".webp": header.startswith(b"RIFF") and header[8:12] == b"WEBP",
    }
    if not signatures[ext]:
        raise ValueError("Isi file tidak sesuai dengan format foto.")
    folder = Path(current_app.config["UPLOAD_FOLDER"])
    folder.mkdir(parents=True, exist_ok=True)
    name = f"struk_{uuid4().hex}{ext}"
    path = folder / name
    try:
        file_storage.save(path)
    except OSError:
        path.unlink(missing_ok=True)
        raise
    return name
