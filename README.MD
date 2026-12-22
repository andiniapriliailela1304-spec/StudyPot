# StudySpot
### Sistem Rekomendasi Tempat Belajar Mahasiswa dengan Monitoring Ketersediaan Kursi secara Real-Time

## 1. Deskripsi Proyek

**StudySpot** merupakan aplikasi berbasis web yang dirancang untuk membantu mahasiswa menemukan tempat belajar yang sesuai dengan kebutuhan mereka. Sistem ini menyediakan rekomendasi tempat belajar menggunakan metode **Simple Additive Weighting (SAW)** serta fitur pemantauan ketersediaan kursi berdasarkan aktivitas check-in mahasiswa.

Melalui StudySpot, mahasiswa dapat melihat informasi tempat belajar, membandingkan fasilitas, memperoleh rekomendasi berdasarkan kriteria tertentu, melakukan check-in menggunakan QR Code, memperpanjang waktu belajar, dan melakukan check-out.

Sistem ini dikembangkan dengan memanfaatkan teknologi **Python, FastAPI, PostgreSQL, JavaScript, dan Socket.IO**.

## 2. Tujuan Sistem

1. Memudahkan mahasiswa menemukan tempat belajar yang sesuai.
2. Memberikan rekomendasi tempat belajar menggunakan metode SAW.
3. Menampilkan informasi ketersediaan kursi berdasarkan data check-in aplikasi.
4. Mempermudah proses check-in dan check-out menggunakan QR Code.
5. Menyediakan pemantauan perubahan status kursi secara real-time.
6. Mencatat aktivitas pengguna melalui audit log.

## 3. Fitur Sistem

### A. Fitur Mahasiswa

| Fitur | Keterangan |
|---|---|
| Registrasi | Membuat akun mahasiswa. |
| Login | Masuk menggunakan email dan password. |
| Dashboard | Menampilkan ringkasan informasi StudySpot. |
| Daftar Tempat | Melihat tempat belajar yang tersedia. |
| Detail Tempat | Melihat informasi, fasilitas, dan peta kursi. |
| Rekomendasi SAW | Menampilkan peringkat tempat belajar berdasarkan perhitungan SAW. |
| QR Check-in | Melakukan check-in dengan memindai atau mengunggah gambar QR Code. |
| Durasi Belajar | Sesi belajar berlangsung selama 3 jam. |
| Perpanjangan | Memperpanjang sesi selama 3 jam, maksimal 2 kali. |
| Check-out | Mengakhiri sesi belajar. |
| Riwayat | Melihat riwayat aktivitas check-in. |
| Audit Log | Melihat catatan aktivitas pengguna. |

### B. Fitur Pengelolaan Sistem

Sistem dirancang untuk mendukung pengelolaan data oleh administrator, meliputi:

- Pengelolaan data tempat belajar.
- Pengelolaan kursi dan QR Code.
- Pengelolaan kriteria dan bobot rekomendasi.
- Pengelolaan nilai alternatif.
- Pemantauan aktivitas mahasiswa.
- Pengelolaan audit log dan laporan.

Dashboard administrator menyediakan pengelolaan tempat belajar, kursi dan QR
Code, kriteria serta bobot SAW, nilai alternatif, dan audit log. Aksesnya
dibatasi untuk akun administrator.

## 4. Metode Rekomendasi SAW

StudySpot menggunakan metode **Simple Additive Weighting (SAW)** untuk menentukan peringkat tempat belajar berdasarkan beberapa kriteria.

### Kriteria Penilaian

| Kode | Kriteria | Bobot | Jenis |
|---|---|---:|---|
| C1 | Kenyamanan | 0,25 | Benefit |
| C2 | Tingkat Kebisingan | 0,20 | Benefit |
| C3 | Kualitas Wi-Fi | 0,20 | Benefit |
| C4 | Harga | 0,20 | Cost |
| C5 | Fasilitas | 0,15 | Benefit |
| | **Total** | **1,00** | |

Keterangan:
- **Benefit:** Semakin tinggi nilai, semakin baik.
- **Cost:** Semakin rendah nilai, semakin baik.

### Rumus SAW

Normalisasi kriteria benefit:

`Rij = Xij / Max(Xij)`

Normalisasi kriteria cost:

`Rij = Min(Xij) / Xij`

Menghitung nilai preferensi:

`Vi = Σ (Wj × Rij)`

Keterangan:
- Vi = Nilai akhir alternatif.
- Wj = Bobot kriteria.
- Rij = Nilai hasil normalisasi.
- Xij = Nilai alternatif pada setiap kriteria.

Alternatif dengan nilai preferensi tertinggi menjadi rekomendasi utama.

Bobot dan nilai penilaian yang digunakan merupakan konfigurasi awal sistem dan dapat disesuaikan berdasarkan kebutuhan penelitian atau pengembangan.

## 5. Teknologi yang Digunakan

| Teknologi | Fungsi |
|---|---|
| Python | Bahasa pemrograman backend. |
| FastAPI | Membangun REST API. |
| PostgreSQL | Menyimpan data sistem. |
| SQLAlchemy | ORM untuk interaksi database. |
| Pydantic | Validasi data API. |
| JWT | Autentikasi pengguna. |
| Argon2 | Hashing password. |
| HTML | Struktur halaman web. |
| CSS | Tampilan antarmuka. |
| JavaScript | Interaksi frontend. |
| Socket.IO | Komunikasi real-time. |
| Node.js | Menjalankan server WebSocket. |
| SAW | Metode sistem rekomendasi. |
| QR Code | Identifikasi kursi untuk check-in. |

## 6. Struktur Folder

```text
StudySpot/
│
├── backend/
│   ├── business_logic/
│   ├── core/
│   ├── data_access/
│   ├── migrations/
│   ├── models/
│   ├── presentation/
│   ├── schemas/
│   ├── ai_evaluator/
│   ├── retry_fallback/
│   ├── static/
│   │   └── qrcodes/
│   ├── main.py
│   └── requirements.txt
│
├── database/
│
├── docs/
│
├── frontend/
│   ├── css/
│   ├── js/
│   ├── admin-dashboard.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── detail-place.html
│   ├── checkin.html
│   └── history.html
│
├── websocket-server/
│   ├── server.js
│   └── package.json
│
├── .env
├── .env.example
├── .gitignore
└── README.md
```

## 7. Persyaratan Sistem

Sebelum menjalankan aplikasi, pastikan perangkat sudah memiliki:

- Python 3.13 atau versi kompatibel dengan dependensi proyek.
- PostgreSQL.
- Node.js dan npm.
- Visual Studio Code.
- Browser modern.
- Git (opsional untuk pengelolaan versi).

## 8. Konfigurasi Environment

Buat file `.env` pada folder utama proyek.

Contoh konfigurasi:

```env
DATABASE_URL=postgresql://USERNAME:YOUR_PASSWORD@localhost:5432/StudySpot_db
SECRET_TOKEN=ISI_DENGAN_SECRET_RANDOM_MINIMAL_32_KARAKTER
```

Ganti `USERNAME`, `YOUR_PASSWORD`, dan nilai `SECRET_TOKEN` dengan kredensial milik sendiri. Jangan menyalin contoh ini sebagai kredensial aktif.

Untuk keamanan:
- Jangan mengunggah `.env` ke GitHub.
- Jangan membagikan SECRET_TOKEN.
- Gunakan `.env.example` sebagai contoh konfigurasi tanpa password atau secret asli.

## 9. Cara Menjalankan Aplikasi

Jalankan setiap komponen menggunakan terminal terpisah.

### A. Menjalankan Database

1. Pastikan layanan PostgreSQL sudah berjalan.
2. Buat database dengan nama:

```sql
CREATE DATABASE "StudySpot_db";
```

3. Pastikan konfigurasi `DATABASE_URL` sesuai dengan database tersebut.

Jika tabel dan data awal sudah tersedia, tidak perlu membuat ulang database atau menjalankan proses seed berulang kali.

### B. Menjalankan Backend FastAPI

Buka terminal VS Code:

```powershell
cd D:\StudySpot-perbaikan\StudySpot\backend
```

Aktifkan virtual environment:

```powershell
.\venv\Scripts\Activate.ps1
```

Jika belum membuat virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Install dependensi apabila belum tersedia:

```powershell
pip install -r requirements.txt
```

Jalankan backend:

```powershell
python -m uvicorn main:app --reload
```

Backend berjalan pada:

`http://127.0.0.1:8000`

Dokumentasi API Swagger:

`http://127.0.0.1:8000/docs`

### C. Menjalankan WebSocket Server

Buka terminal baru:

```powershell
cd D:\StudySpot-perbaikan\StudySpot\websocket-server
```

Install dependensi Node.js jika belum dilakukan:

```powershell
npm install
```

Jalankan server:

```powershell
node server.js
```

Server Socket.IO menggunakan port `3001` secara default.

Server yang sama juga menyediakan halaman Materi 10:

- CSR: `http://127.0.0.1:3001/csr`
- SSR: `http://127.0.0.1:3001/ssr`

Pastikan backend FastAPI dan PostgreSQL aktif sebelum membuka kedua halaman.
CSR memuat daftar tempat melalui JavaScript; SSR mengirim daftar tersebut
langsung dalam HTML awal. Keduanya menggunakan data publik dari API
`GET /places`.

### D. Menjalankan Frontend

1. Buka folder `D:\StudySpot-perbaikan\StudySpot\frontend` di Visual Studio Code.
2. Buka file `index.html`.
3. Klik kanan dan pilih **Open with Live Server**.
4. Browser akan membuka halaman utama StudySpot.

Pastikan alamat backend pada `frontend/js/config.js` sesuai:

```javascript
const API_BASE_URL = "http://127.0.0.1:8000";
```

Pastikan alamat server Socket.IO yang digunakan frontend sesuai dengan port server WebSocket.

## 10. Alur Penggunaan Sistem

1. Mahasiswa membuka halaman StudySpot.
2. Mahasiswa melakukan registrasi atau login.
3. Sistem menampilkan dashboard.
4. Mahasiswa melihat daftar dan detail tempat belajar.
5. Sistem menampilkan rekomendasi tempat belajar menggunakan metode SAW.
6. Mahasiswa memilih tempat dan melihat ketersediaan kursi.
7. Mahasiswa melakukan check-in dengan QR Code kursi.
8. Sistem menyimpan aktivitas check-in dan mengubah status kursi menjadi terisi.
9. Perubahan status kursi dikirim melalui mekanisme monitoring real-time.
10. Mahasiswa dapat memperpanjang sesi atau melakukan check-out.
11. Setelah check-out, status kursi kembali tersedia.
12. Riwayat aktivitas tersimpan di dalam database.

## 11. Sistem Monitoring Real-Time

StudySpot menggunakan Node.js dan Socket.IO untuk mengirimkan pembaruan status kursi ke halaman frontend.

Mekanisme monitoring yang digunakan:

1. Server mengambil data tempat belajar dan kursi dari backend.
2. Pemeriksaan dilakukan secara berkala dengan interval 5 detik.
3. Server membandingkan status kursi sebelumnya dengan data terbaru.
4. Perubahan status dikirim kepada klien yang bergabung pada room tempat belajar terkait.
5. Frontend memperbarui tampilan kursi tanpa perlu memuat ulang halaman.

**Catatan:** Status kursi menunjukkan aktivitas check-in yang tercatat dalam aplikasi, bukan keseluruhan kondisi fisik kursi di lokasi.

## 12. Database

StudySpot menggunakan PostgreSQL sebagai basis data relasional.

Tabel utama yang digunakan:

| Tabel | Fungsi |
|---|---|
| users | Menyimpan akun pengguna. |
| study_places | Menyimpan informasi tempat belajar. |
| seats | Menyimpan informasi kursi dan QR Token. |
| study_checkins | Menyimpan aktivitas check-in. |
| checkin_extensions | Menyimpan riwayat perpanjangan sesi. |
| criteria | Menyimpan kriteria dan bobot SAW. |
| place_scores | Menyimpan nilai alternatif untuk SAW. |
| audit_logs | Menyimpan catatan aktivitas sistem. |

Relasi antartabel digunakan untuk menghubungkan pengguna, tempat belajar, kursi, aktivitas check-in, dan data rekomendasi.

## 13. Keamanan Sistem

Beberapa mekanisme keamanan yang diterapkan:

- Password disimpan dalam bentuk hash menggunakan Argon2.
- Autentikasi menggunakan JSON Web Token (JWT).
- Validasi input menggunakan Pydantic.
- Penggunaan SQLAlchemy ORM untuk interaksi database.
- Pembatasan akses berdasarkan peran pengguna.
- Penyimpanan konfigurasi rahasia menggunakan environment variable.
- QR Token dibuat secara unik untuk setiap kursi.
- Validasi sesi check-in dilakukan pada backend.

## 14. Pengujian Sistem

Pengujian dilakukan untuk memastikan fungsi utama berjalan sesuai kebutuhan.

Aspek pengujian meliputi:

- Registrasi dan login pengguna.
- Validasi autentikasi JWT.
- Pengambilan data tempat belajar.
- Perhitungan rekomendasi SAW.
- Pembuatan dan pembacaan QR Code.
- Check-in, perpanjangan, dan check-out.
- Penyimpanan riwayat aktivitas.
- Pembaruan status kursi.
- Komunikasi WebSocket.
- Validasi data dan penanganan kesalahan.

Hasil pengujian aktual perlu dicatat berdasarkan pelaksanaan pengujian pada lingkungan aplikasi.

## 15. Pengembang

**StudySpot** dikembangkan sebagai proyek Final Project mata kuliah Pemrograman Lanjut.

Fokus pengembangan adalah penerapan integrasi backend, frontend, database, sistem rekomendasi, autentikasi, QR Code, dan komunikasi real-time dalam satu aplikasi berbasis web.

---

**StudySpot – Temukan Tempat Belajar yang Tepat, Belajar Lebih Nyaman.**