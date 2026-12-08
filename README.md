# TitipUI

TitipUI menghubungkan mahasiswa UI yang ingin memesan makanan dari kantin lain dengan mahasiswa lain yang sedang berada di sana. Penitip dan agen menyepakati fee, melihat biaya makan dari struk, dan mengonfirmasi serah-terima dengan PIN.

## Beranda TitipUI

| Beranda di HP | Beranda di laptop |
| --- | --- |
| <img src="docs/pratinjau/beranda-hp.jpg" width="210" alt="Beranda HP dengan empat pintasan layanan dan peta kampus di bawahnya"> | <img src="docs/pratinjau/beranda-laptop.jpg" width="600" alt="Beranda laptop dengan pintasan layanan dan peta 14 lokasi kampus berdampingan"> |

## Mengapa titip makanan lintas fakultas?

Di kampus UI Depok, pilihan makan tersebar di sekitar 360 gerai, termasuk kantin fakultas, perpustakaan, dan asrama. Banyak menu yang terkenal dan viral di sosmed dan bahkan di radio kampus. RTC UI, misalnya, merekomendasikan ayam lodho di Takor FISIP dan ayam geprek di Kansas FIB. [Rekomendasi kuliner RTC UI](https://rtc.ui.ac.id/2023/03/04/bingung-mau-makan-apa-ini-dia-rekomendasi-makanan-yang-wajib-kalian-coba-di-kantin-universitas-indonesia-versi-kolega-rtc/)

**Ilustrasi penggunaan.** Andi baru melihat unggahan tentang ayam lodho Takor. Ia ingin mencobanya, tetapi harus kembali ke kelas di Fasilkom dalam setengah jam. Bunga sedang makan di Takor dan akan melewati Fasilkom. Ia mau membelikan satu porsi untuk mendapat tambahan uang saku. Kendalanya, Andi perlu tahu siapa yang bisa dititipi, sedangkan Bunga perlu tahu jam dan titik temu sebelum menyanggupi.

Di TitipUI, Andi bisa menyiarkan titipan atau memilih jadwal yang dibuka Bunga. Bunga menentukan kuota dan tawaran ongkos awal sesuai kemampuannya membawa makanan. Keduanya menyepakati ongkos titip akhir dan melihat jumlah yang harus dibayar saat bertemu. 
Besar permintaan mahasiswa untuk jasa titip makanan ini sangatlah besar di kalangan teman-teman kami, dan kalangan mahasiswa yang ingin penghasilan tambahan juga banyak.
Jadi TitipUI ditujukan kepada mahasiswa yang ingin membeli makanan dari kantin fakultas lain dan diantarkan langsung ke mereka, baik itu makanan yang viral, ataupun makanan yang sudah ia suka. Serta mahasiswa yang ingin mendapat uang tambahan dengan menerima titipan di perjalanan yang sudah mereka rencanakan.

**Inspirasi.** Kami mendapatkan ide awal dan pencerahan dari salah satu proyek yang sudah ada di sekitar UI, yaitu UIsuruh. Yang berupa layanan jasa bantuan untuk urusan harian anak kos di sekitaran Universitas Indonesia. [Website UIsuruh/Disuruh](https://disuruh.com)

## Dua cara menitip

- **Menu Siaran** memungkinkan penitip menyiarkan pesanan. Agen dapat langsung mengambil pesanan atau menawarkan fee.
- **Open Jastip** memungkinkan agen memilih kantin, tanggal, jam, area antar dan kuota. Daftar agen menampilkan hari ini menurut WIB. Pilih tanggal lain untuk mencari jadwal berikutnya. Setiap jadwal harus berada dalam jam operasional kantin.

| Siaran · penawaran ongkos titip | Open Jastip · pencarian jadwal |
| --- | --- |
| <img src="docs/pratinjau/siaran-penawaran.jpg" width="420" alt="Pesanan Soto Betawi dari FEB ke Fasilkom dengan peta rute, usulan fee, dan formulir penawaran"> | <img src="docs/pratinjau/open-jastip.jpg" width="420" alt="Filter tanggal WIB dan kantin KANTEK dengan peta dan hasil pencarian jadwal agen"> |

## Buka TitipUI di HP

Laptop menjalankan aplikasi Python. Di HP, cukup buka Safari atau Chrome.

1. Sambungkan laptop dan HP ke Wi-Fi yang sama, atau aktifkan hotspot HP lalu sambungkan laptop ke hotspot itu.
2. Kalau ini pertama kali menjalankan proyek, ikuti [instalasi dan penyiapan database](#menjalankan-di-laptop) di laptop. Jika server sudah berjalan, tekan **Ctrl+C** di terminal server.
3. Dari folder repo, dengan lingkungan Python aktif, jalankan perintah berikut. Biarkan terminal ini terbuka selama demo.

   ```bash
   python -m flask --app app run --host 0.0.0.0 --port 5050
   ```

4. Di terminal, cari baris **Running on** yang berisi alamat IP jaringan laptop. Misalnya, jika tertulis `http://192.168.1.23:5050`, ketik alamat lengkap itu di browser HP. Salin angka dari terminalmu karena IP bisa berganti saat pindah jaringan.
5. Setelah beranda muncul, buka **Open Jastip** untuk melihat jadwal. Untuk mencoba sebagai penitip, masuk dengan `andi.pratama@ui.ac.id` dan kata sandi demo `demo1234`.

**Kalau halaman tidak terbuka:** coba alamat jaringan yang sama di browser laptop. Jika berhasil di laptop saja, cek kembali koneksi Wi-Fi atau hotspot dan izinkan koneksi masuk untuk Python jika firewall meminta. Alamat `127.0.0.1` pada HP mengarah ke HP itu sendiri.

## Menjalankan di laptop dan PC

Contoh ini menggunakan Python 3.12. Kalau belum punya salinan proyek, jalankan:

```bash
git clone https://github.com/syahdavi/TitipUI.git
cd TitipUI
```

### Windows

Buka **Command Prompt (cmd)** di folder repo. Dengan Python 3.12 terpasang, jalankan:

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

Lanjutkan ke [penyiapan database dan server](#siapkan-database-dan-jalankan-server).

### Mac atau Linux

Dari folder repo, jalankan:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Siapkan database dan jalankan server

Untuk database baru, jalankan `python seed.py` sekali agar tersedia kantin dan akun demo. Perintah itu membuat ulang seluruh tabel. **Jika sudah mempunyai database dari versi sebelumnya**, gunakan `python -m flask --app app upgrade-jadwal` untuk memigrasikan jadwal. Jadwal lama memakai tanggal pembuatannya dalam WIB dan pesanan tetap terhubung melalui ID semula. Untuk memperbarui daftar kantin lama, jalankan `python seed.py --kantin`.

```bash
python -m pytest -q
python -m flask --app app run --port 5050
```

Buka http://127.0.0.1:5050 dari browser pada komputer yang menjalankan aplikasi.

Flask menangani permintaan web, sedangkan SQLite tersedia bersama Python. pytest digunakan untuk menjalankan pengujian. Browser menggunakan internet untuk memuat Tailwind, font, dan grafik Chart.js. Gambar rute kampus dibuat oleh aplikasi dari data jalan yang tersimpan di repo.

### Pengujian otomatis

Jalankan `python -m pytest -q` dari folder repo. Tes transaksi menggunakan database sementara. Untuk memeriksa alur yang paling sensitif secara khusus, jalankan:

```bash
python -m pytest -q tests/test_jastip_tracking.py tests/test_upgrade_jadwal.py tests/test_peta.py
```

Tes tersebut mencakup dua persetujuan yang memperebutkan satu kuota, pengembalian kuota saat pembatalan, PIN saat serah-terima, migrasi tanggal jadwal lama, dan penanda 14 kantin. GitHub Actions menjalankan seluruh tes pada pull request ke `main` serta setiap push ke `main`. Hasilnya dapat dilihat di tab **Actions**. [Konfigurasi pengujian](.github/workflows/tests.yml)

## Mencoba satu transaksi

Gunakan dua sesi browser agar agen dan penitip bisa melihat transaksi yang sama. Contoh berikut menggunakan data demo dari `python seed.py`.

1. Masuk sebagai Bunga (`bunga.lestari@ui.ac.id`) di jendela biasa dan Andi (`andi.pratama@ui.ac.id`) di jendela privat. Kata sandi kedua akun adalah `demo1234`. Catat total fee Bunga pada **Dashboard** sebelum memulai.
2. Sebagai Bunga, pilih **Open Jastip → Buka jadwal**. Pilih kantin FISIP untuk besok, pukul 11.00–13.00 WIB, area antar Fasilkom, kuota 1, dan tarif tetap Rp5.000.
3. Sebagai Andi, cari jadwal besok di FISIP. Pilih jadwal Bunga dan titip satu ayam lodho dengan estimasi Rp20.000. Pilih Fasilkom, isi lokasi “Lobi Gedung A”, dan tentukan jam 12.00.
4. Sebagai Bunga, buka **Pesanan Saya → Sebagai Agen → Lihat detail → Setujui**. Jadwal itu kini penuh. Pada detail pesanan, pilih **Mulai beli**, unggah foto struk percobaan (JPG, PNG, atau WebP hingga 2 MB), lalu masukkan harga aktual Rp22.000.
5. Di layar Andi, muat ulang detail dan cek total COD **Rp27.000** (Rp22.000 makanan + Rp5.000 ongkos titip). Setelah simulasi pembayaran dan serah-terima, baca PIN dari layar Andi dan masukkan di layar Bunga.
6. Pesanan kini berstatus **Selesai**. Kedua akun bisa saling memberi rating. Buka kembali dashboard Bunga dan cek bahwa total fee bertambah **Rp5.000**.

[Tampilan jadwal](docs/anggota-3/open-jastip.jpg) · [Pesanan Saya](docs/anggota-3/pesanan-saya.jpg) · [Contoh rincian COD](docs/anggota-3/struk-cod.jpg). Gambar berasal dari versi awal sebelum penambahan tanggal.

## Kode dan pembagian workflow

### 1. Rifky Syahdavi Juaksha (Davi) · Open Jastip dan perjalanan pesanan

| Bagian | Yang bisa dicoba | Kode dan pengujian |
| --- | --- | --- |
| Jadwal agen | Pilih kantin, tanggal WIB, jam layanan, area antar, dan kuota. Cari jadwal dengan filter kantin dan tanggal. | [Jadwal dan filter](routes/jastip.py) · [Migrasi jadwal lama](tests/test_upgrade_jadwal.py) |
| Persetujuan dan kuota | Setujui permintaan terakhir, lihat jadwal menjadi penuh, lalu batalkan sebelum belanja untuk mengembalikan kuota. | [Persetujuan](routes/jastip.py) · [Tes kuota dan pelacakan](tests/test_jastip_tracking.py) |
| Pelacakan dan PIN | Ikuti status belanja dari kedua akun. Saat serah-terima, agen memasukkan PIN dari layar penitip. | [Detail pesanan](routes/orders.py) · [Aturan perubahan status](services/order_service.py) |
| Struk dan total COD | Unggah bukti belanja, masukkan harga aktual, lalu cek total harga dan fee pada detail pesanan. | [Validasi unggahan](services/upload.py) · [Tes berkas struk](tests/test_upload.py) |
| Peta dan rute kampus | Lihat 14 lokasi di beranda, sorot kantin lewat filter, lalu pilih tujuan untuk melihat rute antararea. | [Perhitungan rute](services/rute_motor.py) · [Tes peta](tests/test_peta.py) |
| Beranda HP dan laptop | Buka empat layanan dari beranda dan bandingkan tata letak peta di kedua ukuran layar. | [Beranda](templates/index.html) · [Navigasi bersama](templates/base.html) |

### 2. Calvin Lionel · Menu Siaran dan biaya titip

Penitip menyiarkan pesanan, lalu agen dapat mengambil langsung atau menawarkan fee. Rekomendasi fee memperhitungkan selisih zona dan estimasi belanja. Batas COD membantu membatasi nilai belanja sesuai riwayat akun. [Menu Siaran](routes/broadcast.py) · [Rekomendasi fee](services/fee_calculator.py) · [Batas COD](services/cod_limit.py) · [Tes penawaran](tests/test_broadcast.py)

### 3. Naufal Faiz Raditya · Akun, reputasi dan dashboard

Mahasiswa mendaftar dan masuk, melihat profil, lalu saling memberi rating setelah pesanan selesai. Dashboard merangkum aktivitas pesanan dan fee agen. [Akun](routes/auth.py) · [Profil dan rating](routes/profile.py) · [Dashboard](routes/dashboard.py) · [Tes dashboard](tests/test_dashboard.py)

### Contoh perubahan yang dapat ditelusuri

- **Davi** — [Menguji dua persetujuan serentak untuk satu kuota terakhir](https://github.com/syahdavi/TitipUI/commit/824befc8a61b9a825e5295db2d9008f28f7da308).
- **Calvin** — [Menambahkan kalkulator rekomendasi fee dan pengujiannya](https://github.com/syahdavi/TitipUI/commit/ea60c72275ba86660e47a02ff403df0e44fc3a1e).
- **Naufal** — [Menambahkan endpoint JSON untuk dashboard](https://github.com/syahdavi/TitipUI/commit/438a6eb6fad34a48d98475e2bc92022d2c2173f9).

## Bagaimana pesanan diproses

Ketika Bunga menyetujui titipan, formulir mengirim permintaan ke blueprint Flask untuk Open Jastip. Pemisahan blueprint memudahkan penelusuran dari tombol ke rute yang menangani tindakan. Setelah perubahan tersimpan di SQLite, kedua akun membaca status dari basis data yang sama. Jinja menampilkan halaman detail, sedangkan dashboard mengambil JSON melalui `fetch` agar grafik bisa diperbarui tanpa memuat ulang halaman. [Rute jadwal](routes/jastip.py) · [Dashboard](routes/dashboard.py)

**Mengapa transaksi SQLite?** Aplikasi demo bisa menyimpan pesanan di satu berkas tanpa server basis data terpisah. Saat hanya ada satu tempat, dua persetujuan bisa datang hampir bersamaan. `BEGIN IMMEDIATE` memulai transaksi tulis sebelum pemeriksaan kuota. Pembaruan bersyarat hanya berhasil selama jadwal terbuka dan masih tersedia. Kuota, PIN, dan perubahan status disimpan dalam satu transaksi. [Logika persetujuan](routes/jastip.py) · [Tes kuota](tests/test_jastip_tracking.py)

**Mengapa Dijkstra?** Untuk menampilkan rute, aplikasi perlu memilih rangkaian ruas jalan yang saling terhubung. Graf kampus memuat arah dan panjang ruas sebagai bobot nonnegatif. Dijkstra mengambil simpul berbiaya terkecil dari antrean prioritas, lalu menelusuri kembali simpul pendahulu untuk menggambar rute. Rekomendasi fee dihitung terpisah berdasarkan zona dan estimasi belanja. [Rute kampus](services/rute_motor.py) · [Rekomendasi fee](services/fee_calculator.py)

## Tim D10 · DDP1 Gasal 2026/2027

- Rifky Syahdavi Juaksha (@syahdavi)
- Calvin Lionel (@calvinlionel066)
- Naufal Faiz Raditya (@naufalfaiz66)
