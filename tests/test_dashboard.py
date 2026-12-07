"""Unit test untuk endpoint & agregasi data `routes/dashboard.py`."""

import os
import tempfile

from app import app
from routes.dashboard import build_hourly_series
from seed import seed_all


def test_build_hourly_series_default_dan_puncak():
    result = build_hourly_series({"12": 3, "10": 1, "19": 2})
    assert "08:00" in result["labels"]
    assert "17:00" in result["labels"]
    assert "19:00" in result["labels"]  # jam di luar 08–17 tetap disertakan
    assert result["peak_hours"] == ["12:00"]
    assert result["peak_count"] == 3


def test_build_hourly_series_kosong():
    result = build_hourly_series({})
    assert len(result["labels"]) == 10  # 08:00 s.d. 17:00
    assert sum(result["values"]) == 0
    assert result["peak_hours"] == []
    assert result["peak_count"] == 0


def test_dashboard_butuh_login_dan_kembalikan_json():
    fd, tmp_db = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    old_db = app.config["DATABASE"]
    try:
        app.config["DATABASE"] = tmp_db
        app.config["TESTING"] = True
        with app.app_context():
            seed_all()

        client = app.test_client()

        # Belum login -> redirect ke /login
        assert client.get("/dashboard/").status_code == 302
        assert client.get("/dashboard/data").status_code == 302

        # Login sebagai Bunga (user #2): 1 selesai penitip (#7), 1 selesai agen (#6, fee 5000)
        client.post(
            "/login",
            data={"email_ui": "bunga.lestari@ui.ac.id", "password": "demo1234"},
        )

        page = client.get("/dashboard/")
        assert page.status_code == 200
        html = page.get_data(as_text=True)
        assert "chart-kantin" in html
        assert "chart-status" in html
        assert "chart-jam" in html
        assert "Rp5.000" in html

        api = client.get("/dashboard/data")
        assert api.status_code == 200
        payload = api.get_json()

        assert len(payload["per_kantin"]["labels"]) == 14
        assert sum(payload["per_kantin"]["values"]) == 8
        assert payload["per_status"]["total"] == 8
        assert sum(payload["per_status"]["values"]) == 8
        assert payload["per_jam"]["peak_hours"] == ["12:00"]
        assert payload["per_jam"]["peak_count"] == 3
        assert payload["ringkasan"] == {
            "selesai_penitip": 1,
            "selesai_agen": 1,
            "total_fee": 5000,
        }
    finally:
        app.config["DATABASE"] = old_db
        if os.path.exists(tmp_db):
            os.remove(tmp_db)
