"""Periksa ekstensi, batas ukuran, dan penyimpanan byte foto."""
from io import BytesIO

import pytest
from werkzeug.datastructures import FileStorage

from app import app
from services.upload import MAX_FILE_BYTES, is_allowed_file, save_receipt


@pytest.mark.parametrize("name,allowed", [
    ("struk.JPG", True), ("struk.jpeg", True), ("s.png", True), ("a.webp", True),
    ("s.pdf", False), ("s.exe", False), ("struk.jpg.php", False), ("struk", False),
])
def test_ekstensi(name, allowed):
    assert is_allowed_file(name) is allowed


def test_simpan(tmp_path, monkeypatch):
    monkeypatch.setitem(app.config, "UPLOAD_FOLDER", str(tmp_path))
    data = b"\xff\xd8\xff" + bytes(MAX_FILE_BYTES - 3)
    with app.app_context():
        def store(data):
            return save_receipt(FileStorage(stream=BytesIO(data), filename="IMG_01.jpg"))

        first, second = store(data), store(data)
        assert first != second
        assert (tmp_path / first).read_bytes() == data
        for invalid in (data + b"x", b"data teks", b""):
            with pytest.raises(ValueError):
                store(invalid)
        with pytest.raises(ValueError):
            save_receipt(None)
        assert len(list(tmp_path.iterdir())) == 2
