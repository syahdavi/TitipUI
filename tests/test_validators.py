"""Unit test untuk modul `services/validators.py`."""

from services.validators import (
    is_strong_password,
    is_valid_npm,
    is_valid_ui_email,
    is_valid_wa,
    normalize_wa,
)


def test_email_ui_valid():
    assert is_valid_ui_email("andi.pratama@ui.ac.id")
    assert is_valid_ui_email("  Bunga_Lestari+1@UI.AC.ID  ")


def test_email_bukan_ui_ditolak():
    assert not is_valid_ui_email("andi@gmail.com")
    assert not is_valid_ui_email("andi@cs.ui.ac.id")
    assert not is_valid_ui_email("")


def test_email_domain_palsu_ditolak():
    assert not is_valid_ui_email("andi@ui.ac.id.com")
    assert not is_valid_ui_email("andi@notui.ac.id")
    assert not is_valid_ui_email("andi ui@ui.ac.id")
    assert not is_valid_ui_email("@ui.ac.id")


def test_npm_harus_10_digit():
    assert is_valid_npm("2406123451")
    assert is_valid_npm(" 2406123451 ")
    assert not is_valid_npm("240612345")    # 9 digit
    assert not is_valid_npm("24061234512")  # 11 digit
    assert not is_valid_npm("24061234ab")   # mengandung huruf
    assert not is_valid_npm("")


def test_wa_valid_08_dan_628():
    assert is_valid_wa("0812345678")        # 10 digit
    assert is_valid_wa("08123456789012")    # 14 digit
    assert is_valid_wa("6281234567")        # 10 digit
    assert is_valid_wa("62812345678901")    # 14 digit
    assert is_valid_wa("+62 812-3456-7890")
    assert normalize_wa("+62 812-3456-7890") == "6281234567890"


def test_wa_tidak_valid_ditolak():
    assert not is_valid_wa("081234567")         # 9 digit (terlalu pendek)
    assert not is_valid_wa("081234567890123")   # 15 digit (terlalu panjang)
    assert not is_valid_wa("628123456")         # 9 digit
    assert not is_valid_wa("628123456789012")   # 15 digit
    assert not is_valid_wa("0217890123")        # bukan 08 / 628
    assert not is_valid_wa("0812abcd5678")


def test_password_kuat():
    assert is_strong_password("demo1234")
    assert is_strong_password("Rahasia99!")
    assert not is_strong_password("abc1234")    # 7 karakter
    assert not is_strong_password("abcdefgh")   # tanpa angka
    assert not is_strong_password("12345678")   # tanpa huruf
    assert not is_strong_password("")


def test_input_non_string_aman():
    assert not is_valid_ui_email(None)
    assert not is_valid_npm(None)
    assert not is_valid_wa(None)
    assert not is_strong_password(None)
