"""Unit test untuk aturan batas belanja COD pada `services/cod_limit.py`."""

import os
import sqlite3
import tempfile
import pytest

from app import app
from seed import seed_all
from services.cod_limit import (
    COD_LIMIT_NEW,
    COD_LIMIT_TRUSTED,
    get_cod_limit,
    is_within_cod_limit,
    limit_from_stats,
)


def test_limit_akun_baru():
    assert limit_from_stats(0, 0.0) == COD_LIMIT_NEW
    assert limit_from_stats(2, 5.0) == COD_LIMIT_NEW


def test_limit_rating_di_bawah_batas():
    assert limit_from_stats(3, 3.9) == COD_LIMIT_NEW
    assert limit_from_stats(10, 3.99) == COD_LIMIT_NEW


def test_limit_naik_tepat_di_batas():
    assert limit_from_stats(3, 4.0) == COD_LIMIT_TRUSTED
    assert limit_from_stats(10, 5.0) == COD_LIMIT_TRUSTED


def test_cod_limit_dengan_database():
    fd, tmp_db = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    old_db = app.config["DATABASE"]
    try:
        app.config["DATABASE"] = tmp_db
        with app.app_context():
            seed_all()
            # Bunga (#2) di seed baru punya 2 selesai (rating 5.0) -> masih Rp50.000
            assert get_cod_limit(2) == COD_LIMIT_NEW
            assert is_within_cod_limit(2, 50_000)
            assert not is_within_cod_limit(2, 50_001)

        # Tambah 1 transaksi selesai untuk Bunga -> total 3 selesai, rating 5.0 -> Rp150.000
        conn = sqlite3.connect(tmp_db)
        conn.execute(
            "INSERT INTO orders (source_type, requester_id, runner_id, canteen_id, "
            "items_desc, estimated_price, pickup_location, pickup_time, status) "
            "VALUES ('broadcast', 2, 1, 1, 'Teh Tarik', 12000, 'FIB', '13:00', 'selesai')"
        )
        conn.commit()
        conn.close()

        with app.app_context():
            assert get_cod_limit(2) == COD_LIMIT_TRUSTED
            assert is_within_cod_limit(2, 100_000)
            assert is_within_cod_limit(2, 150_000)
            assert not is_within_cod_limit(2, 150_001)

            with pytest.raises(ValueError):
                is_within_cod_limit(2, -100)
    finally:
        app.config["DATABASE"] = old_db
        if os.path.exists(tmp_db):
            os.remove(tmp_db)
