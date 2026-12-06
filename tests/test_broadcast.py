"""Unit & integration test untuk Mode 1 Menu Siaran (`routes/broadcast.py`)."""

import os
import sqlite3
import tempfile
import pytest

from app import app
from seed import seed_all


@pytest.fixture()
def client_and_db():
    """Buat database SQLite sementara yang sudah di-seed untuk setiap test."""
    fd, tmp_db = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    old_db = app.config["DATABASE"]
    app.config["DATABASE"] = tmp_db
    app.config["TESTING"] = True
    with app.app_context():
        seed_all()
    try:
        yield app.test_client(), tmp_db
    finally:
        app.config["DATABASE"] = old_db
        if os.path.exists(tmp_db):
            os.remove(tmp_db)


def _login(client, email):
    client.get("/logout")
    resp = client.post("/login", data={"email_ui": email, "password": "demo1234"})
    assert resp.status_code == 302


def test_api_recommend_fee(client_and_db):
    client, _ = client_and_db
    # Canteen #1 = Fasilkom (zona 1) -> FIB (zona 4), harga 30000 -> 10500
    resp = client.get("/broadcast/api/recommend-fee?canteen_id=1&pickup=FIB&price=30000")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["fee"] == 10500
    assert data["zone_distance"] == 3
    assert data["formatted"] == "Rp10.500"

    assert client.get("/broadcast/api/recommend-fee?canteen_id=1").status_code == 400
    assert client.get("/broadcast/api/recommend-fee?canteen_id=999&pickup=FIB&price=10000").status_code == 404


def test_buat_pesanan_dan_batas_cod(client_and_db):
    client, tmp_db = client_and_db
    # Belum login -> redirect login
    assert client.get("/broadcast/new").status_code == 302

    _login(client, "andi.pratama@ui.ac.id")

    # Estimasi 75.000 melebihi batas COD akun baru (50.000)
    r_over = client.post(
        "/broadcast/new",
        data={
            "canteen_id": "4",
            "items_desc": "Steak Wagyu Kantin",
            "estimated_price": "75000",
            "pickup_location": "Fasilkom",
            "pickup_time": "12:15",
            "proposed_fee": "6000",
        },
    )
    assert r_over.status_code == 200
    html_over = r_over.get_data(as_text=True)
    assert "melebihi batas COD" in html_over
    assert "Steak Wagyu Kantin" in html_over  # isian dipertahankan

    # Harga huruf -> ditolak
    r_alpha = client.post(
        "/broadcast/new",
        data={
            "canteen_id": "4",
            "items_desc": "Mie Goreng",
            "estimated_price": "abc",
            "pickup_location": "Fasilkom",
            "pickup_time": "12:15",
            "proposed_fee": "4000",
        },
    )
    assert r_alpha.status_code == 200
    assert "angka bulat positif" in r_alpha.get_data(as_text=True)

    # Valid -> tersimpan dengan status terbuka
    r_ok = client.post(
        "/broadcast/new",
        data={
            "canteen_id": "4",
            "items_desc": "Nasi Uduk Komplit",
            "notes": "Tanpa bawang goreng",
            "estimated_price": "24000",
            "pickup_location": "Fasilkom",
            "pickup_detail": "Gedung A Lantai 2",
            "pickup_time": "11:30",
            "proposed_fee": "5000",
        },
    )
    assert r_ok.status_code == 302 and "/broadcast/" in r_ok.headers["Location"]

    conn = sqlite3.connect(tmp_db)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM orders WHERE items_desc = 'Nasi Uduk Komplit'").fetchone()
    conn.close()
    assert row is not None
    assert row["status"] == "terbuka"
    assert row["source_type"] == "broadcast"
    assert row["runner_id"] is None
    assert row["proposed_fee"] == 5000


def test_feed_filter_dan_aman_sql_injection(client_and_db):
    client, _ = client_and_db
    # Default: menampilkan 3 pesanan broadcast terbuka/negosiasi dari seed (#1, #2, #3)
    html_all = client.get("/broadcast/").get_data(as_text=True)
    assert "Ayam Geprek + Es Teh Manis" in html_all
    assert "Mie Ayam Bakso + Air Mineral" in html_all
    assert "Nasi Soto Betawi + Kerupuk" in html_all
    assert "Batagor Kuah" not in html_all  # dibatalkan tidak tampil

    # Filter kantin FT (#4)
    html_ft = client.get("/broadcast/?canteen_id=4").get_data(as_text=True)
    assert "Ayam Geprek" in html_ft
    assert "Mie Ayam Bakso" not in html_ft

    # Filter kata kunci + fee minimal
    html_q = client.get("/broadcast/?q=soto&fee_min=7000").get_data(as_text=True)
    assert "Nasi Soto Betawi" in html_q
    assert "Ayam Geprek" not in html_q

    # Percobaan SQL injection tidak error & tidak membocorkan semua baris
    r_sqli = client.get("/broadcast/?q=' OR 1=1 --")
    assert r_sqli.status_code == 200
    assert "Belum ada pesanan yang cocok" in r_sqli.get_data(as_text=True)


def test_ambil_langsung_dan_satu_agen_banyak_pesanan(client_and_db):
    client, tmp_db = client_and_db
    # Andi (#1) tidak boleh ambil pesanannya sendiri (#1)
    _login(client, "andi.pratama@ui.ac.id")
    r_self = client.post("/broadcast/1/take", follow_redirects=True)
    assert "tidak bisa mengambil pesananmu sendiri" in r_self.get_data(as_text=True).lower()

    # Bunga (#2) mengambil pesanan #1 DAN #3 sekaligus (1 agen boleh banyak pesanan!)
    _login(client, "bunga.lestari@ui.ac.id")
    assert client.post("/broadcast/1/take").status_code == 302
    assert client.post("/broadcast/3/take").status_code == 302

    conn = sqlite3.connect(tmp_db)
    conn.row_factory = sqlite3.Row
    o1 = conn.execute("SELECT * FROM orders WHERE id = 1").fetchone()
    o3 = conn.execute("SELECT * FROM orders WHERE id = 3").fetchone()
    old_offer = conn.execute("SELECT offer_status FROM fee_offers WHERE order_id = 3").fetchone()
    conn.close()

    assert o1["status"] == "disetujui" and o1["runner_id"] == 2
    assert o1["handshake_pin"] and len(o1["handshake_pin"]) == 4 and o1["handshake_pin"].isdigit()
    assert o3["status"] == "disetujui" and o3["runner_id"] == 2
    assert old_offer["offer_status"] == "rejected"  # tawaran lama di #3 otomatis ditolak

    # Pastikan PIN dan nomor WA tidak bocor di halaman broadcast/detail
    detail_html = client.get("/broadcast/1").get_data(as_text=True)
    assert "081234567801" not in detail_html
    assert o1["handshake_pin"] not in detail_html


def test_negosiasi_terima_otomatis_tolak_dan_kembali_terbuka(client_and_db):
    client, tmp_db = client_and_db

    # Bunga (#2) dan Citra (#3) sama-sama menawar pesanan #1 milik Andi (#1)
    _login(client, "bunga.lestari@ui.ac.id")
    client.post("/broadcast/1/offer", data={"offered_fee": "6500", "message": "Bisa jam 12.05"})
    # Tawaran kedua dari Bunga di pesanan yang sama -> ditolak
    r_dup = client.post(
        "/broadcast/1/offer",
        data={"offered_fee": "7000"},
        follow_redirects=True,
    )
    assert "sudah memiliki tawaran" in r_dup.get_data(as_text=True).lower()

    _login(client, "citra.dewi@ui.ac.id")
    client.post("/broadcast/1/offer", data={"offered_fee": "7500", "message": "Sekalian jalan"})

    conn = sqlite3.connect(tmp_db)
    conn.row_factory = sqlite3.Row
    offers = conn.execute(
        "SELECT id, runner_id FROM fee_offers WHERE order_id = 1 ORDER BY id ASC"
    ).fetchall()
    o1_status = conn.execute("SELECT status FROM orders WHERE id = 1").fetchone()["status"]
    conn.close()
    assert o1_status == "negosiasi"
    bunga_offer_id, citra_offer_id = offers[0]["id"], offers[1]["id"]

    # Citra (bukan penitip!) mencoba terima tawarannya sendiri -> ditolak!
    r_hack = client.post(f"/broadcast/offers/{citra_offer_id}/accept", follow_redirects=True)
    assert "hanya penitip" in r_hack.get_data(as_text=True).lower()

    # Andi (penitip #1) menerima tawaran Bunga -> tawaran Citra otomatis rejected!
    _login(client, "andi.pratama@ui.ac.id")
    assert client.post(f"/broadcast/offers/{bunga_offer_id}/accept").status_code == 302

    conn = sqlite3.connect(tmp_db)
    conn.row_factory = sqlite3.Row
    o1 = conn.execute("SELECT * FROM orders WHERE id = 1").fetchone()
    st_bunga = conn.execute("SELECT offer_status FROM fee_offers WHERE id = ?", (bunga_offer_id,)).fetchone()[0]
    st_citra = conn.execute("SELECT offer_status FROM fee_offers WHERE id = ?", (citra_offer_id,)).fetchone()[0]
    conn.close()

    assert o1["status"] == "disetujui"
    assert o1["runner_id"] == 2
    assert o1["agreed_fee"] == 6500
    assert len(o1["handshake_pin"]) == 4
    assert st_bunga == "accepted"
    assert st_citra == "rejected"

    # Pesanan #3 milik Andi punya 1 tawaran pending (id=1 dari seed). Jika ditolak -> kembali terbuka!
    assert client.post("/broadcast/offers/1/reject").status_code == 302
    conn = sqlite3.connect(tmp_db)
    o3_st = conn.execute("SELECT status FROM orders WHERE id = 3").fetchone()[0]
    conn.close()
    assert o3_st == "terbuka"
