"""Kontrak PIN, privasi kontak dan mesin status untuk kedua mode."""
import pytest
from services.order_service import (
    can_change_status, can_see_contact, generate_pin, should_penalize_cancel, verify_pin,
)


def test_pin_empat_digit(monkeypatch):
    monkeypatch.setattr("services.order_service.secrets.randbelow", lambda limit: 27)
    assert generate_pin() == "0027"


@pytest.mark.parametrize("old,new,allowed", [
    ("terbuka", "negosiasi", True), ("negosiasi", "terbuka", True),
    ("terbuka", "disetujui", True), ("negosiasi", "disetujui", True),
    ("disetujui", "sedang_dibeli", True), ("sedang_dibeli", "siap_diantar", True),
    ("siap_diantar", "selesai", True), ("negosiasi", "dibatalkan", True),
    ("disetujui", "selesai", False), ("selesai", "dibatalkan", False),
    ("dibatalkan", "disetujui", False), ("asing", "selesai", False),
])
def test_transisi(old, new, allowed):
    assert can_change_status(old, new) is allowed


@pytest.mark.parametrize("status,contact,penalty", [
    ("terbuka", False, False), ("negosiasi", False, False), ("disetujui", True, True),
    ("sedang_dibeli", True, True), ("siap_diantar", True, True),
    ("selesai", True, False), ("dibatalkan", False, False),
])
def test_peraturan(status, contact, penalty):
    assert can_see_contact({"status": status}) is contact
    assert should_penalize_cancel(status) is penalty


def test_verifikasi():
    assert verify_pin("0427", " 0427 ")
    assert not verify_pin("0427", "427")
    assert not verify_pin("0427", "１２３４")
    assert not verify_pin(None, "")
