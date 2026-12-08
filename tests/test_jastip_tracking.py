"""Uji alur pengguna pada database sementara dengan akun demo terpisah."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from threading import Barrier

import pytest

from app import app
from database import get_db
from seed import seed_all


@pytest.fixture
def users(tmp_path, monkeypatch):
    monkeypatch.setitem(app.config, "DATABASE", str(tmp_path / "test.db"))
    monkeypatch.setitem(app.config, "UPLOAD_FOLDER", str(tmp_path / "uploads"))
    monkeypatch.setitem(app.config, "TESTING", True)
    with app.app_context():
        seed_all()
    clients = []
    for uid in (1, 2, 3):
        client = app.test_client()
        with client.session_transaction() as sess:
            sess["user_id"] = uid
        clients.append(client)
    return clients


def row(sql, *params):
    with app.app_context():
        return get_db().execute(sql, params).fetchone()


def slot(runner, **kwargs):
    data = dict(canteen_id=1, available_start="11:00", available_end="13:00",
                delivery_area="Perpusat", max_quota=1, default_fee=5000)
    return runner.post("/jastip/new", data={**data, **kwargs})


def order(client, slot_id, **kwargs):
    data = dict(items_desc="Nasi pecel", pickup_location="FIB", pickup_detail="Lobi",
                pickup_time="12:00", estimated_price=20000, proposed_fee=7000)
    return client.post(f"/jastip/{slot_id}/order", data={**data, **kwargs})


def test_jadwal_dan_persetujuan(users):
    buyer, runner, other = users
    assert slot(runner, available_end="09:00").status_code == 200
    assert slot(runner, max_quota=0).status_code == 200
    assert slot(runner).status_code == 302
    sid = row("SELECT MAX(id) FROM open_jastips")[0]
    assert "Nasi pecel" not in buyer.get("/jastip/").text
    assert f"/jastip/{sid}/order" in buyer.get("/jastip/?jam=11:00&canteen_id=1").text
    assert f"/jastip/{sid}/order" not in buyer.get("/jastip/?jam=15:00").text
    assert runner.post(f"/jastip/{sid}/order").status_code == 302
    assert "Rp50.000" in order(buyer, sid, estimated_price=75000).text
    assert order(buyer, sid).status_code == 302
    oid = row("SELECT MAX(id) FROM orders")[0]
    assert row("SELECT proposed_fee FROM orders WHERE id=?", oid)[0] == 5000
    assert "Menunggu persetujuanmu" in runner.get("/orders/?tab=agen").text
    assert not 'wa.me/' in buyer.get(f"/orders/{oid}").text
    assert other.get(f"/orders/{oid}").status_code == 302
    assert other.post(f"/jastip/orders/{oid}/approve").status_code == 403
    assert buyer.post(f"/jastip/{sid}/close").status_code == 404
    runner.post(f"/jastip/orders/{oid}/approve")
    assert tuple(row("SELECT status, used_quota FROM open_jastips WHERE id=?", sid)) == ("full", 1)
    assert f"/jastip/{sid}/order" not in buyer.get("/jastip/?hanya_tersedia=on").text
    assert order(other, sid).status_code == 302
    buyer.post(f"/orders/{oid}/cancel")
    buyer.post(f"/orders/{oid}/cancel")
    assert row("SELECT cancel_count FROM users WHERE id=1")[0] == 1
    assert tuple(row("SELECT status, used_quota FROM open_jastips WHERE id=?", sid)) == ("open", 0)
    assert "wa.me/" not in buyer.get(f"/orders/{oid}").text


def test_titipan_pribadi_tidak_menambah_jumlah_siaran_di_beranda(users):
    buyer, _, _ = users
    # Data demo berisi dua siaran terbuka dan satu siaran dengan tawaran fee.
    label = "<strong>3</strong> siaran aktif"
    assert label in buyer.get("/").text
    assert order(buyer, 1).status_code == 302
    assert label in buyer.get("/").text


def test_titip_sampai_rating(users):
    buyer, runner, stranger = users
    slot(runner, unlimited="on", is_negotiable="on")
    sid = row("SELECT MAX(id) FROM open_jastips")[0]
    assert row("SELECT max_quota FROM open_jastips WHERE id=?", sid)[0] is None
    oid = int(order(buyer, sid).location.rsplit("/", 1)[1])
    runner.post(f"/jastip/orders/{oid}/approve")
    assert tuple(row("SELECT status, used_quota FROM open_jastips WHERE id=?", sid)) == ("open", 1)
    path = f"/orders/{oid}"
    assert "PIN serah-terima" in buyer.get(path).text
    assert "PIN serah-terima" not in runner.get(path).text
    assert "wa.me/6281234567802" in buyer.get(path).text
    assert buyer.post(path + "/start-buying").status_code == 403
    runner.post(path + "/start-buying")
    runner.post(path + "/ready", data={"actual_price": "24000", "receipt": (BytesIO(b"txt"), "a.jpg")})
    assert row("SELECT status FROM orders WHERE id=?", oid)[0] == "sedang_dibeli"
    runner.post(path + "/ready", data={"actual_price": "24000", "receipt": (BytesIO(b"\xff\xd8\xff"), "foto.JPG")})
    assert "Total bayar: Rp31.000" in buyer.get(path).text
    pin = row("SELECT handshake_pin FROM orders WHERE id=?", oid)[0]
    assert f">{pin}</p>" in buyer.get(path).text
    assert f">{pin}</p>" not in runner.get(path).text
    assert stranger.post(path + "/complete", data={"pin": pin}).status_code == 403
    runner.post(path + "/complete", data={"pin": "xxxx"})
    assert row("SELECT status FROM orders WHERE id=?", oid)[0] == "siap_diantar"
    runner.post(path + "/complete", data={"pin": pin})
    assert row("SELECT status FROM orders WHERE id=?", oid)[0] == "selesai"
    assert f"/review/{oid}" in buyer.get(path).text
    assert "PIN serah-terima" not in buyer.get(path).text
    assert runner.get(f"/review/{oid}").status_code == 200


def test_tolak_dan_tutup(users):
    buyer, runner, other = users
    oid = int(order(buyer, 1).location.rsplit("/", 1)[1])
    runner.post(f"/jastip/orders/{oid}/reject")
    assert row("SELECT status FROM orders WHERE id=?", oid)[0] == "dibatalkan"
    assert row("SELECT cancel_count FROM users WHERE id=2")[0] == 0
    assert row("SELECT used_quota FROM open_jastips WHERE id=1")[0] == 1
    pending = int(order(other, 1).location.rsplit("/", 1)[1])
    runner.post("/jastip/1/close")
    runner.post(f"/jastip/orders/{pending}/approve")
    assert row("SELECT status FROM orders WHERE id=?", pending)[0] == "negosiasi"
    buyer.post("/orders/4/cancel")
    assert tuple(row("SELECT status,used_quota FROM open_jastips WHERE id=1")) == ("closed", 0)


def test_dua_persetujuan_satu_kuota(users):
    buyer, runner, other = users
    slot(runner)
    sid = row("SELECT MAX(id) FROM open_jastips")[0]
    ids = [int(order(client, sid).location.rsplit("/", 1)[1]) for client in (buyer, other)]
    barrier = Barrier(2)

    def approve(oid):
        client = app.test_client()
        with client.session_transaction() as sess:
            sess["user_id"] = 2
        barrier.wait(timeout=5)
        return client.post(f"/jastip/orders/{oid}/approve").status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        assert list(executor.map(approve, ids)) == [302, 302]
    assert row("SELECT COUNT(*) FROM orders WHERE jastip_slot_id=? AND status='disetujui'", sid)[0] == 1
    assert tuple(row("SELECT used_quota, status FROM open_jastips WHERE id=?", sid)) == (1, "full")


def test_foto_tepat_dua_mib(users):
    from services.upload import MAX_FILE_BYTES

    runner, _, _ = users  # Andi adalah agen pada pesanan demo 5.
    photo = b"\xff\xd8\xff" + bytes(MAX_FILE_BYTES - 3)
    runner.post("/orders/5/ready", data={"actual_price": 24000, "receipt": (BytesIO(photo), "a.jpg")})
    assert row("SELECT status FROM orders WHERE id=5")[0] == "siap_diantar"


@pytest.mark.parametrize("start,end,valid", [
    ("06:59", "08:00", False),
    ("07:00", "19:00", True),
    ("18:00", "19:01", False),
])
def test_jam_buka_kantin(users, start, end, valid):
    _, runner, _ = users
    before = row("SELECT COUNT(*) FROM open_jastips")[0]
    response = slot(runner, available_start=start, available_end=end)
    assert response.status_code == (302 if valid else 200)
    assert row("SELECT COUNT(*) FROM open_jastips")[0] == before + int(valid)


def test_jadwal_besok_tidak_muncul_hari_ini(users, monkeypatch):
    buyer, runner, _ = users
    monkeypatch.setattr("routes.jastip.today_wib", lambda: "2026-12-07")
    response = slot(runner, service_date="2026-12-08")
    assert response.location.endswith("service_date=2026-12-08")
    sid = row("SELECT MAX(id) FROM open_jastips")[0]
    link = f"/jastip/{sid}/order"
    assert link not in buyer.get("/jastip/").text
    assert link in buyer.get(response.location).text
    oid = int(order(buyer, sid).location.rsplit("/", 1)[1])
    assert "2026-12-08" in buyer.get(f"/orders/{oid}").text
    monkeypatch.setattr("routes.jastip.today_wib", lambda: "2026-12-09")
    assert link not in buyer.get("/jastip/").text
    before = row("SELECT COUNT(*) FROM orders")[0]
    order(buyer, sid)
    runner.post(f"/jastip/orders/{oid}/approve")
    assert row("SELECT COUNT(*) FROM orders")[0] == before
    assert row("SELECT used_quota FROM open_jastips WHERE id=?", sid)[0] == 0
    assert row("SELECT status FROM orders WHERE id=?", oid)[0] == "negosiasi"


@pytest.mark.parametrize("value", ["2026-12-06", "2026-02-30", "", "20261208"])
def test_tanggal_tidak_valid(users, monkeypatch, value):
    _, runner, _ = users
    monkeypatch.setattr("routes.jastip.today_wib", lambda: "2026-12-07")
    before = row("SELECT COUNT(*) FROM open_jastips")[0]
    assert slot(runner, service_date=value).status_code == 200
    assert row("SELECT COUNT(*) FROM open_jastips")[0] == before
