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
