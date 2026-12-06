"""Konstanta bersama aplikasi TitipUI.

Selalu impor konstanta dari file ini daripada menulis string langsung
agar tidak terjadi salah ketik antar-modul.
"""

# Status pesanan (tabel orders, kolom status)
STATUS_TERBUKA = "terbuka"
STATUS_NEGOSIASI = "negosiasi"
STATUS_DISETUJUI = "disetujui"
STATUS_SEDANG_DIBELI = "sedang_dibeli"
STATUS_SIAP_DIANTAR = "siap_diantar"
STATUS_SELESAI = "selesai"
STATUS_DIBATALKAN = "dibatalkan"

# Sumber pesanan (tabel orders, kolom source_type)
SOURCE_BROADCAST = "broadcast"
SOURCE_OPEN_JASTIP = "open_jastip"

# Status tawaran fee (tabel fee_offers, kolom offer_status)
OFFER_PENDING = "pending"
OFFER_ACCEPTED = "accepted"
OFFER_REJECTED = "rejected"

# Status jadwal agen (tabel open_jastips, kolom status)
SLOT_OPEN = "open"
SLOT_FULL = "full"
SLOT_CLOSED = "closed"

# Daftar fakultas/area UI (dipakai untuk registrasi & lokasi serah-terima)
FAKULTAS_LIST = [
    "Fasilkom",
    "FIB",
    "FISIP",
    "FT",
    "FEB",
    "FMIPA",
    "FH",
    "Vokasi",
    "FK",
    "FKG",
    "FKM",
    "FIK",
    "FF",
    "FPsi",
    "FIA",
    "Perpusat",
]
