# TitipUI

TitipUI menghubungkan mahasiswa UI yang ingin memesan makanan dari kantin lain dengan teman yang sedang berada di sana. Penitip dan agen menyepakati fee, melihat biaya makan dari struk, lalu mengonfirmasi serah-terima dengan PIN.

## Pratinjau aplikasi

| Beranda di HP | Beranda di laptop |
| --- | --- |
| <img src="docs/pratinjau/beranda-hp.jpg" width="240" alt="Beranda HP dengan empat pintasan layanan dan peta kampus di bawahnya"> | <img src="docs/pratinjau/beranda-laptop.jpg" width="600" alt="Beranda laptop dengan pintasan layanan dan peta 14 lokasi kampus berdampingan"> |

## Dua cara menitip

- **Menu Siaran** memungkinkan penitip menyiarkan pesanan. Agen dapat langsung mengambil pesanan atau menawarkan fee.
- **Open Jastip** memungkinkan agen memilih kantin, tanggal, jam, area antar dan kuota. Daftar agen menampilkan hari ini menurut WIB. Pilih tanggal lain untuk mencari jadwal berikutnya. Setiap jadwal harus berada dalam jam operasional kantin.

| Siaran · penawaran ongkos titip | Open Jastip · pencarian jadwal |
| --- | --- |
| <img src="docs/pratinjau/siaran-penawaran.jpg" width="420" alt="Pesanan Soto Betawi dari FEB ke Fasilkom dengan peta rute, usulan fee, dan formulir penawaran"> | <img src="docs/pratinjau/open-jastip.jpg" width="420" alt="Filter tanggal WIB dan kantin KANTEK dengan peta dan hasil pencarian jadwal agen"> |

## Menjalankan di Mac atau Linux

Gunakan Python 3.12 atau lebih baru. Jalankan perintah berikut dari folder repo.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Untuk database baru, jalankan `python seed.py` sekali agar tersedia kantin dan akun demo. Perintah itu membuat ulang seluruh tabel. **Jika sudah mempunyai database dari versi sebelumnya**, gunakan `python -m flask --app app upgrade-jadwal` untuk memigrasikan jadwal. Jadwal lama memakai tanggal pembuatannya dalam WIB dan pesanan tetap terhubung melalui ID semula. Untuk memperbarui daftar kantin lama, jalankan `python seed.py --kantin`.

```bash
python -m pytest -q
python -m flask --app app run --port 5050
```

Buka http://127.0.0.1:5050 dari browser pada komputer yang menjalankan aplikasi.

## Mencoba satu transaksi

1. Masuk sebagai agen dengan `bunga.lestari@ui.ac.id`. Buka **Open Jastip → Buka jadwal**. Pilih besok, jam 11.00–13.00 WIB, kuota satu.
2. Di jendela privat, masuk sebagai penitip dengan `andi.pratama@ui.ac.id`. Kedua akun demo memakai kata sandi `demo1234`. Pilih tanggal besok dan titip satu pesanan.
3. Agen menyetujui dari **Pesanan Saya → Sebagai Agen**. Cek bahwa jadwal menjadi penuh, lalu tekan **Mulai beli**.
4. Unggah foto struk dan masukkan harga sebenarnya. Penitip mengecek jumlah pembayaran COD dan memberikan PIN setelah menerima makanan dan membayar.
5. Agen memasukkan PIN dari layar penitip. Setelah selesai, kedua pihak dapat memberi rating.

[Tampilan jadwal](docs/anggota-3/open-jastip.jpg) · [Pesanan Saya](docs/anggota-3/pesanan-saya.jpg) · [Contoh rincian COD](docs/anggota-3/struk-cod.jpg). Gambar berasal dari versi awal sebelum penambahan tanggal.

## Kode dan pembagian workflow

| Workflow | Anggota | Bagian | Lokasi kode |
|---|---|---|---|
| 1 | Naufal Faiz Raditya | Akun, profil, rating dan dashboard | `routes/auth.py`, `routes/profile.py`, `routes/dashboard.py` |
| 2 | Calvin Lionel | Menu Siaran, rekomendasi fee dan batas COD | `routes/broadcast.py`, `services/fee_calculator.py`, `services/cod_limit.py` |
| 3 | Rifky Syahdavi Juaksha (Davi) | Open Jastip, kuota, pelacakan pesanan, PIN, struk dan peta rute kampus | `routes/jastip.py`, `routes/orders.py`, `services/order_service.py`, `services/upload.py`, `services/rute_motor.py` |

Flask menangani permintaan web, SQLite menyimpan transaksi, dan Jinja mengisi halaman HTML. Struktur tabel ada di `schema.sql`, data contoh di `seed.py`, dan pengujian di `tests/`.

## Tim D10 · DDP1 Gasal 2026/2027

- Rifky Syahdavi Juaksha (@syahdavi)
- Calvin Lionel (@calvinlionel066)
- Naufal Faiz Raditya (@naufalfaiz66)

Tenggat pengumpulan 10 Desember 2026 pukul 23.59 WIB.
