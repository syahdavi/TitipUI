"""Unit test untuk aturan Trust Score & Badge pada `services/trust.py`."""

from services.trust import (
    BADGE_ACTIVE,
    BADGE_NEW,
    BADGE_TRUSTED,
    BADGE_WARNING,
    determine_badge,
)


def test_badge_pengguna_baru():
    assert determine_badge(0.0, 0, 0) == BADGE_NEW
    assert determine_badge(0.0, 0, 2) == BADGE_NEW


def test_badge_aktif_dan_batas_bawah_terpercaya():
    assert determine_badge(0.0, 1, 0) == BADGE_ACTIVE
    assert determine_badge(5.0, 4, 0) == BADGE_ACTIVE     # kurang 1 transaksi dari 5
    assert determine_badge(4.4, 5, 0) == BADGE_ACTIVE     # rating di bawah 4.5
    assert determine_badge(4.49, 10, 0) == BADGE_ACTIVE


def test_badge_terpercaya_tepat_di_batas():
    assert determine_badge(4.5, 5, 0) == BADGE_TRUSTED
    assert determine_badge(4.9, 12, 2) == BADGE_TRUSTED   # cancel 2 belum kena penalti


def test_badge_perlu_hati_hati_memprioritaskan_cancel():
    # Meskipun rating 5.0 dan 20 transaksi selesai, cancel >= 3 tetap kena peringatan
    assert determine_badge(5.0, 20, 3) == BADGE_WARNING
    assert determine_badge(0.0, 0, 3) == BADGE_WARNING
    assert determine_badge(3.0, 2, 5) == BADGE_WARNING
