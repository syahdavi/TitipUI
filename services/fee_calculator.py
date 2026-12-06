"""Kalkulator rekomendasi fee wajar antar-fakultas kampus UI Depok.

Modul ini dipindahkan dan disesuaikan dari `fee_calculator.py` agar mengikuti
kontrak tim pada dokumen *00 — Workflow Umum* dan *02 — Workflow Anggota 2*.
"""

import math

BASE_FEE = 3000
FEE_PER_ZONE = 2000
PRICE_PERCENT = 0.05
ROUNDING_STEP = 500
DEFAULT_ZONE = 2

# Pengelompokan perkiraan zona geografis fakultas di kampus UI Depok
CAMPUS_ZONES = {
    "Fasilkom": 1,
    "FT": 1,
    "Vokasi": 1,
    "FMIPA": 2,
    "Perpusat": 2,
    "FKM": 2,
    "FIK": 2,
    "FF": 2,
    "FK": 2,
    "FKG": 2,
    "FEB": 3,
    "FH": 3,
    "FIA": 3,
    "FIB": 4,
    "FISIP": 4,
    "FPsi": 4,
}


def get_zone(fakultas):
    """Mengembalikan nomor zona kampus UI untuk `fakultas` (default zona 2)."""
    if not isinstance(fakultas, str):
        return DEFAULT_ZONE
    return CAMPUS_ZONES.get(fakultas.strip(), DEFAULT_ZONE)


def recommend_fee(canteen_fakultas, pickup_fakultas, estimated_price):
    """Menghitung rekomendasi fee wajar (int, dibulatkan ke atas kelipatan 500).

    Rumus:
        raw = BASE_FEE + FEE_PER_ZONE * |zona_kantin - zona_pickup| + 5% * harga
        hasil = ceil(raw / 500) * 500
    """
    if estimated_price < 0:
        raise ValueError("Harga tidak boleh negatif.")

    zone_distance = abs(get_zone(canteen_fakultas) - get_zone(pickup_fakultas))
    raw_fee = BASE_FEE + (FEE_PER_ZONE * zone_distance) + (estimated_price * PRICE_PERCENT)
    # round(..., 6) mencegah galat presisi floating-point seperti 4000.0000000001
    return int(math.ceil(round(raw_fee, 6) / ROUNDING_STEP) * ROUNDING_STEP)
