-- Skema database SQLite untuk TitipUI (6 tabel saling terhubung).
-- Jalankan lewat `python database.py` (kosong) atau `python seed.py` (dengan data contoh).

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS fee_offers;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS open_jastips;
DROP TABLE IF EXISTS canteens;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama TEXT NOT NULL,
    npm TEXT NOT NULL UNIQUE,
    email_ui TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    fakultas TEXT NOT NULL,
    no_wa TEXT NOT NULL,
    cancel_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE canteens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama_kantin TEXT NOT NULL,
    fakultas TEXT NOT NULL,
    jam_buka TEXT,
    lokasi_singkat TEXT
);

CREATE TABLE open_jastips (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    runner_id INTEGER NOT NULL REFERENCES users(id),
    canteen_id INTEGER NOT NULL REFERENCES canteens(id),
    service_date TEXT NOT NULL DEFAULT (date('now', '+7 hours')),
    available_start TEXT NOT NULL,           -- Format "HH:MM", misal "11:30"
    available_end TEXT NOT NULL,             -- Format "HH:MM", misal "13:00"
    delivery_area TEXT NOT NULL,
    max_quota INTEGER,                       -- NULL berarti tanpa batas
    used_quota INTEGER NOT NULL DEFAULT 0,
    default_fee INTEGER NOT NULL,            -- Rupiah (bilangan bulat)
    is_negotiable INTEGER NOT NULL DEFAULT 0, -- 0 = tetap, 1 = bisa nego
    status TEXT NOT NULL DEFAULT 'open',     -- 'open' / 'full' / 'closed'
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_type TEXT NOT NULL,               -- 'broadcast' / 'open_jastip'
    jastip_slot_id INTEGER REFERENCES open_jastips(id),
    requester_id INTEGER NOT NULL REFERENCES users(id),
    runner_id INTEGER REFERENCES users(id),  -- NULL saat belum ada agen (Mode 1)
    canteen_id INTEGER NOT NULL REFERENCES canteens(id),
    items_desc TEXT NOT NULL,
    notes TEXT,
    estimated_price INTEGER NOT NULL,        -- Rupiah (bilangan bulat)
    actual_price INTEGER,                    -- Harga asli sesuai foto struk
    proposed_fee INTEGER,                    -- Usulan fee awal dari penitip
    agreed_fee INTEGER,                      -- Fee akhir setelah disetujui
    pickup_location TEXT NOT NULL,           -- Nama fakultas (dari FAKULTAS_LIST)
    pickup_detail TEXT,                      -- Detail titik, misal "Lobi Gedung A"
    pickup_time TEXT NOT NULL,               -- Format "HH:MM"
    status TEXT NOT NULL DEFAULT 'terbuka',
    receipt_image TEXT,                      -- Nama file foto di static/uploads/
    handshake_pin TEXT,                      -- PIN 4 digit string, misal "0427"
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE fee_offers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    runner_id INTEGER NOT NULL REFERENCES users(id),
    offered_fee INTEGER NOT NULL,
    message TEXT,
    offer_status TEXT NOT NULL DEFAULT 'pending', -- 'pending' / 'accepted' / 'rejected'
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    reviewer_id INTEGER NOT NULL REFERENCES users(id),
    reviewee_id INTEGER NOT NULL REFERENCES users(id),
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (order_id, reviewer_id)
);
