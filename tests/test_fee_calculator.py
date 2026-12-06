"""Unit test untuk `services/fee_calculator.py`."""

import pytest

from services.fee_calculator import DEFAULT_ZONE, get_zone, recommend_fee


def test_fakultas_sama():
    # 3000 + 0 + 5% x 20000 (1000) = 4000
    assert recommend_fee("Fasilkom", "Fasilkom", 20000) == 4000


def test_beda_zona():
    # Fasilkom (1) ke FIB (4): 3000 + 2000x3 + 1500 = 10500
    assert recommend_fee("Fasilkom", "FIB", 30000) == 10500


def test_simetris_antar_zona():
    assert recommend_fee("FIB", "Fasilkom", 30000) == recommend_fee("Fasilkom", "FIB", 30000)


def test_dibulatkan_ke_atas_kelipatan_500():
    # 3000 + 0 + 5% x 12345 (617.25) = 3617.25 -> 4000
    assert recommend_fee("FT", "FT", 12345) == 4000


def test_harga_nol():
    assert recommend_fee("FEB", "FEB", 0) == 3000


def test_fakultas_tidak_dikenal_pakai_zona_default():
    assert get_zone("Kantin Misterius") == DEFAULT_ZONE
    assert get_zone(None) == DEFAULT_ZONE
    # Zona 2 ke Zona 2 (FMIPA): 3000 + 0 + 500 = 3500
    assert recommend_fee("Kantin Misterius", "FMIPA", 10000) == 3500


def test_harga_negatif_ditolak():
    with pytest.raises(ValueError):
        recommend_fee("FT", "FT", -1)
