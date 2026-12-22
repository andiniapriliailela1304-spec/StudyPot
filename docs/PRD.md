# PRD - StudySpot

**Nama aplikasi:** StudySpot, rekomendasi tempat belajar dengan monitoring kursi real-time.

## Latar belakang dan masalah
Mahasiswa sering tidak tahu tempat belajar mana yang sesuai kebutuhan dan apakah masih ada kursi kosong saat tiba di sana.

## Tujuan
Memberi rekomendasi tempat (metode SAW), menampilkan ketersediaan kursi, dan mencatat sesi belajar lewat QR.

## Target pengguna
Mahasiswa (mencari tempat, check-in) dan admin (mengelola tempat, kursi, kriteria, skor).

## Functional Requirements
| ID | Kebutuhan |
|---|---|
| FR-01 | Registrasi dan login dengan peran student/admin |
| FR-02 | Admin melakukan CRUD tempat, kursi, kriteria, dan skor |
| FR-03 | Pengguna melihat daftar, detail, dan rekomendasi SAW |
| FR-04 | Check-in lewat QR, check-out, dan perpanjangan sesi |
| FR-05 | Sesi berlangsung 3 jam, perpanjangan maksimal 2 kali, lalu kedaluwarsa otomatis |
| FR-06 | Satu pengguna dan satu kursi hanya punya satu sesi aktif |
| FR-07 | Evaluasi tempat oleh AI simulasi dengan layanan cadangan |
| FR-08 | Monitoring real-time, audit log, dan laporan aktivitas |

## Non-Functional Requirements
- Password di-hash (Argon2), token JWT berlaku 60 menit.
- Validasi input dengan Pydantic; error sistem tidak membocorkan detail.
- Data kursi didorong tiap 5 detik.
- Berjalan di browser modern; konfigurasi rahasia lewat `.env`.

## Ruang lingkup
Web mahasiswa dan admin, REST API FastAPI, server Socket.IO, database PostgreSQL.

## Batasan
- Ketersediaan kursi hanya berdasarkan check-in di aplikasi, bukan sensor fisik.
- AI Evaluator masih simulasi (mock).
- Tidak ada pembayaran atau reservasi di muka.

## Alasan memilih PostgreSQL
Data saling berelasi, butuh foreign key, check constraint, transaksi saat check-in, dan partial unique index untuk mencegah dua sesi aktif.
