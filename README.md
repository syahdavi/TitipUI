# Project Akhir Kelompok DDP1

Project Dasar-Dasar Pemrograman 1, Semester Gasal 2026/2027.

## Anggota
- Rifky Syahdavi Juaksha (@syahdavi)
- Calvin Lionel (@calvinlionel066)
- Naufal Faiz Raditya (@naufalfaiz66)

## Status
Nyari topik.

## Deadline
10 Desember 2026, 23.59 WIB.

## Open Jastip dan pelacakan pesanan (Anggota 3)

Agen membuka jadwal dengan memilih kantin, rentang jam, area antar, tarif dan kuota. Penitip bisa menyaring jadwal dan mengajukan titipan. Agen menyetujui atau menolak dari **Pesanan Saya → Sebagai Agen**. Kuota terpakai saat permintaan disetujui. Jadwal yang penuh tetap terlihat dengan label **Penuh**.

Setelah disetujui, peserta dapat menghubungi lawan transaksi melalui WhatsApp. Agen menekan **Mulai beli**, mengunggah foto struk dan memasukkan harga asli. Halaman detail menampilkan total COD dari harga struk ditambah fee yang disepakati. Penitip menyebutkan PIN setelah menerima makanan dan membayar. Agen memasukkan PIN untuk menyelesaikan pesanan, lalu kedua pihak dapat mengisi ulasan. Pelacakan ini juga berlaku untuk pesanan Menu Siaran.

Jika transaksi yang sudah disetujui dibatalkan, penghitung pembatalan pihak yang membatalkan bertambah sekali dan kuota Open Jastip kembali. Jadwal yang sudah ditutup pemilik tetap tertutup.

### Menjalankan demo lokal

Dari folder repo pada Mac atau Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
```

Untuk percobaan pertama, buat database contoh dengan perintah berikut. Pemeriksaan ini menjaga data pada percobaan berikutnya karena `seed.py` membuat ulang tabel jika dijalankan langsung.

```bash
test -f titipui.db || python seed.py
python -m flask --app app run --port 5050
```

Buka http://127.0.0.1:5050. Pakai dua sesi browser terpisah, misalnya jendela biasa dan privat. Akun demo penitip adalah `andi.pratama@ui.ac.id`, dan akun demo agen adalah `bunga.lestari@ui.ac.id`. Keduanya memakai kata sandi contoh `demo1234`.

| Tampilan | Periksa saat demo |
|---|---|
| [Jadwal agen](docs/anggota-3/open-jastip.jpg) | Saring kantin dan jam. Bandingkan kuota terbatas dengan jadwal tanpa batas. |
| [Pesanan Saya](docs/anggota-3/pesanan-saya.jpg) | Buka tab sesuai peran. Angka di tab menunjukkan jumlah pesanan aktif. |
| [PIN pada akun demo penitip](docs/anggota-3/pin-penitip.jpg) | Bandingkan detail pesanan yang sama di kedua sesi. Hanya penitip melihat PIN. |
| [Struk dan total COD](docs/anggota-3/struk-cod.jpg) | Estimasi Rp22.000, harga asli Rp24.000 dan fee Rp6.000 menghasilkan pembayaran Rp30.000. |

### Bagian kode untuk dijelaskan

- `routes/jastip.py` memeriksa jam, kuota, fee dan batas COD. Saat agen menyetujui, SQLite mengunci transaksi sebelum kuota dan status diperiksa. Dua persetujuan bersamaan tidak bisa memakai satu kuota terakhir.
- `services/order_service.py` menyimpan transisi yang sah dalam dictionary berisi set. `generate_pin()` memakai `secrets` dan format empat digit, sehingga angka seperti 27 menjadi teks `0027`.
- `routes/orders.py` memastikan pengguna adalah peserta pesanan dan memeriksa perannya pada setiap tindakan. Route menyiapkan PIN untuk template penitip. Saat membatalkan, perubahan kuota, penghitung pembatalan dan status disimpan bersama.
- `services/upload.py` memeriksa ekstensi, penanda awal file dan batas foto 2 MiB. Posisi baca dikembalikan ke awal sebelum foto disimpan dengan nama UUID agar nama dari dua ponsel tidak bentrok.
