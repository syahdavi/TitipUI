"""Pengisi data awal (seed data) untuk pengembangan & demo lokal TitipUI.

Jalankan dengan:
    python seed.py

Perhatian: script ini memanggil `init_db()` sehingga mereset seluruh tabel
ke kondisi awal yang bersih dan siap diuji.
"""

from werkzeug.security import generate_password_hash

from app import app
from constants import (
    OFFER_PENDING,
    SLOT_OPEN,
    SOURCE_BROADCAST,
    SOURCE_OPEN_JASTIP,
    STATUS_DIBATALKAN,
    STATUS_DISETUJUI,
    STATUS_NEGOSIASI,
    STATUS_SEDANG_DIBELI,
    STATUS_SELESAI,
    STATUS_TERBUKA,
)
from database import get_db, init_db
from services.order_service import generate_pin

JAM_KANTIN = "07:00 - 19:00"

# Nama sebelumnya, nama tampilan, fakultas, lokasi. Urutan menjaga ID data demo.
CANTEENS_DATA = [
    ("Kantin Fasilkom (Kantin Pacil)", "Kantin Fasilkom (KANCIL)", "Fasilkom", "Samping Gedung A/B Fasilkom"),
    ("Kantin FIB (Kansas)", "Kantin FIB (KANSAS)", "FIB", "Tengah area Fakultas Ilmu Pengetahuan Budaya"),
    ("Kantin FISIP (Takor)", "Kantin FISIP (TAKOR/BALSEM)", "FISIP", "Dekat taman FISIP"),
    ("Kantin FT (Dallas)", "Kantin FT (KANTEK)", "FT", "Area Fakultas Teknik"),
    ("Kantin FEB (Balsem)", "Kantin FEB (KAFE)", "FEB", "Dekat Gedung Dekanat FEB"),
    ("Kantin FMIPA", "Kantin FMIPA (DALLAS)", "FMIPA", "Belakang Gedung Departemen FMIPA"),
    ("Kantin FH", "Kantin FH (KANMER)", "FH", "Samping Gedung Fakultas Hukum"),
    ("Kantin Vokasi", "Kantin Vokasi (KANVOK)", "Vokasi", "Lantai dasar area Program Pendidikan Vokasi"),
    ("Area Perpustakaan Pusat (Perpusat)", "Area Perpusat", "Perpusat", "Lantai 1 & area danau Perpusat UI"),
    (None, "Kantin RIK (KANRIK)", "RIK", None),
    (None, "Kantin FPsi (KANJIW)", "FPsi", None),
    (None, "Kantin FIA (BAMEN)", "FIA", None),
    (None, "Kantin Fasilkom Lama (BALGEBUN)", "Fasilkom", None),
    (None, "Kantin FKM (KANKES)", "FKM", None),
]

DEMO_PASSWORD = "demo1234"

USERS_DATA = [
    ("Andi Pratama", "2406123451", "andi.pratama@ui.ac.id", "Fasilkom", "081234567801", 0),
    ("Bunga Lestari", "2406123452", "bunga.lestari@ui.ac.id", "FIB", "081234567802", 0),
    ("Citra Dewi", "2406123453", "citra.dewi@ui.ac.id", "FT", "081234567803", 1),
]


def sync_canteens(db):
    """Perbarui daftar kantin tanpa mengubah ID yang dirujuk pesanan."""
    with db:
        for old_name, name, faculty, location in CANTEENS_DATA:
            updated = db.execute(
                "UPDATE canteens SET nama_kantin = ?, jam_buka = ? "
                "WHERE nama_kantin IN (?, ?)",
                (name, JAM_KANTIN, old_name, name),
            )
            if not updated.rowcount:
                db.execute(
                    "INSERT INTO canteens (nama_kantin, fakultas, jam_buka, lokasi_singkat) "
                    "VALUES (?, ?, ?, ?)", (name, faculty, JAM_KANTIN, location),
                )


def seed_all():
    """Menginisialisasi ulang database dan mengisi data contoh."""
    init_db()
    db = get_db()

    sync_canteens(db)

    # 2. Akun demo (3 mahasiswa UI, password ter-hash: demo1234)
    password_hash = generate_password_hash(DEMO_PASSWORD)
    db.executemany(
        """
        INSERT INTO users (nama, npm, email_ui, password_hash, fakultas, no_wa, cancel_count)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (nama, npm, email, password_hash, fakultas, no_wa, cancel_count)
            for nama, npm, email, fakultas, no_wa, cancel_count in USERS_DATA
        ],
    )

    # 3. Jadwal Open Jastip (2 slot aktif: 1 terbatas, 1 tanpa batas)
    db.executemany(
        """
        INSERT INTO open_jastips (
            runner_id, canteen_id, available_start, available_end,
            delivery_area, max_quota, used_quota, default_fee,
            is_negotiable, status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (2, 2, "11:30", "13:00", "Fasilkom, Perpusat, Halte Bikun", 3, 1, 6000, 1, SLOT_OPEN),
            (3, 4, "12:00", "14:00", "FT, FMIPA, Vokasi", None, 0, 5000, 0, SLOT_OPEN),
        ],
    )

    # 4. Pesanan contoh (8 baris dengan status beragam)
    # Catatan: user 1=Andi, 2=Bunga, 3=Citra; canteen 1=Fasilkom..9=Perpusat
    orders_data = [
        # (source_type, jastip_slot_id, requester_id, runner_id, canteen_id,
        #  items_desc, notes, estimated_price, actual_price, proposed_fee,
        #  agreed_fee, pickup_location, pickup_detail, pickup_time, status,
        #  receipt_image, handshake_pin)
        (
            SOURCE_BROADCAST, None, 1, None, 4,
            "Ayam Geprek + Es Teh Manis", "Sambal sedang, es dipisah",
            25000, None, 5000, None,
            "Fasilkom", "Lobi Gedung A Fasilkom", "12:00", STATUS_TERBUKA,
            None, None,
        ),
        (
            SOURCE_BROADCAST, None, 2, None, 1,
            "Mie Ayam Bakso + Air Mineral", "Jangan pakai sawi",
            30000, None, 9000, None,
            "FIB", "Selasar Gedung IV FIB", "12:30", STATUS_TERBUKA,
            None, None,
        ),
        (
            SOURCE_BROADCAST, None, 1, None, 5,
            "Nasi Soto Betawi + Kerupuk", "Kuah dipisah ya",
            28000, None, 7000, None,
            "Fasilkom", "Halte Bikun Fasilkom", "13:00", STATUS_NEGOSIASI,
            None, None,
        ),
        (
            SOURCE_OPEN_JASTIP, 1, 1, 2, 2,
            "Nasi Goreng Kansas + Es Jeruk", "Tidak pedas",
            22000, None, 6000, 6000,
            "Perpusat", "Pintu utama Perpusat UI", "12:15", STATUS_DISETUJUI,
            None, generate_pin(),
        ),
        (
            SOURCE_BROADCAST, None, 3, 1, 3,
            "Siomay Takor + Thai Tea", "Bumbu kacang banyak",
            35000, None, 10000, 10000,
            "FT", "Rotunda / Gedung EC FT", "11:45", STATUS_SEDANG_DIBELI,
            None, generate_pin(),
        ),
        (
            SOURCE_BROADCAST, None, 1, 2, 6,
            "Nasi Rames Telur Balado", "Sedikit nasi",
            20000, 19000, 5000, 5000,
            "Fasilkom", "Ruang Bersama Gedung B", "10:30", STATUS_SELESAI,
            None, "5201",
        ),
        (
            SOURCE_BROADCAST, None, 2, 3, 9,
            "Kopi Susu Arena + Roti Cokelat", "Less sugar",
            32000, 32000, 7000, 7000,
            "FIB", "Taman Teksas FIB", "15:00", STATUS_SELESAI,
            None, "3740",
        ),
        (
            SOURCE_BROADCAST, None, 3, None, 7,
            "Batagor Kuah", "Batal karena kelas selesai lebih cepat",
            18000, None, 7000, None,
            "FT", "Kantin kecil Sipil FT", "16:00", STATUS_DIBATALKAN,
            None, None,
        ),
    ]
    db.executemany(
        """
        INSERT INTO orders (
            source_type, jastip_slot_id, requester_id, runner_id, canteen_id,
            items_desc, notes, estimated_price, actual_price, proposed_fee,
            agreed_fee, pickup_location, pickup_detail, pickup_time, status,
            receipt_image, handshake_pin
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        orders_data,
    )

    # 5. Tawaran fee contoh untuk pesanan #3 (status negosiasi)
    db.execute(
        """
        INSERT INTO fee_offers (order_id, runner_id, offered_fee, message, offer_status)
        VALUES (?, ?, ?, ?, ?)
        """,
        (3, 3, 8500, "Lagi antre di Balsem nih, boleh Rp8.500 karena gerimis?", OFFER_PENDING),
    )

    # 6. Ulasan contoh (2 review untuk pesanan #6; pesanan #7 sengaja belum
    #    diulas agar langsung bisa dipakai mengetes form rating di CP4)
    db.executemany(
        """
        INSERT INTO reviews (order_id, reviewer_id, reviewee_id, rating, comment)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (6, 1, 2, 5, "Cepat banget sampainya dan pesanan sesuai catatan!"),
            (6, 2, 1, 5, "Penitip ramah, pembayaran COD pas, PIN langsung dikasih."),
        ],
    )

    db.commit()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--kantin", action="store_true", help="Perbarui kantin pada database yang sudah ada")
    args = parser.parse_args()
    with app.app_context():
        if args.kantin:
            sync_canteens(get_db())
            print("Daftar kantin diperbarui.")
            raise SystemExit(0)
        seed_all()
    print("Seed data TitipUI berhasil diisi!")
    print("Akun demo (password: demo1234):")
    for nama, npm, email, fakultas, _, _ in USERS_DATA:
        print(f"  - {nama} ({fakultas}) | {email} | NPM {npm}")
