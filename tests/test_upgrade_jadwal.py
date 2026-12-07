"""Migrasi jadwal lama harus dapat diulang dan memakai tanggal WIB."""
from app import app
from database import get_db, upgrade_slot_dates


def test_migrasi_mempertahankan_id_dan_tanggal(tmp_path, monkeypatch):
    monkeypatch.setitem(app.config, "DATABASE", str(tmp_path / "lama.db"))
    with app.app_context():
        db = get_db()
        db.execute("CREATE TABLE open_jastips (id INTEGER PRIMARY KEY, created_at TEXT)")
        db.execute("INSERT INTO open_jastips VALUES (42, '2026-12-07 18:00:00')")
        db.commit()
        upgrade_slot_dates()
        assert tuple(db.execute("SELECT id, service_date FROM open_jastips").fetchone()) == (
            42, "2026-12-08",
        )
        db.execute("UPDATE open_jastips SET service_date='2026-12-10' WHERE id=42")
        db.commit()
        upgrade_slot_dates()
        assert db.execute("SELECT service_date FROM open_jastips").fetchone()[0] == "2026-12-10"
