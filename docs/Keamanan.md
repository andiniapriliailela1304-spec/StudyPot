# Pemeriksaan Keamanan StudySpot

Dokumen ini mencatat kontrol yang sudah diterapkan dan risiko yang masih perlu ditangani. Status berikut bukan klaim bahwa aplikasi telah melalui penetration test.

## Kontrol yang sudah diterapkan

| Area | Implementasi / status |
|---|---|
| SQL Injection | Akses aplikasi menggunakan SQLAlchemy ORM dan parameter binding pada repository. |
| Password | Password di-hash menggunakan Argon2 melalui pwdlib; password tidak disimpan dalam bentuk teks biasa. |
| Autentikasi | JWT ditandatangani HS256, masa berlaku token 60 menit, dan secret wajib tersedia dengan panjang minimal 32 karakter. |
| Login | Maksimal 5 percobaan login per alamat IP dalam jendela 15 menit; respons pembatasan menggunakan HTTP 429 dan header Retry-After. Penyimpanan limiter masih per proses. |
| Otorisasi | Endpoint pengelolaan memeriksa peran admin di backend; tes memastikan mahasiswa ditolak pada endpoint admin yang diuji. |
| Validasi input | Request API menggunakan Pydantic, termasuk batas panjang dan validasi nilai tertentu. |
| Konfigurasi | Rahasia dibaca dari .env; .env masuk .gitignore; README menggunakan placeholder. |
| Error database | Respons kesalahan database tidak mengembalikan detail internal SQLAlchemy kepada klien. |
| CORS | Origin dibatasi oleh konfigurasi CORS_ORIGINS; daftar origin produksi harus ditentukan secara eksplisit. |

## Risiko yang masih perlu ditangani

| Risiko | Status | Tindakan yang disarankan |
|---|---|---|
| Brute-force login | Belum ada rate limiting login yang terverifikasi. | Terapkan pembatasan percobaan berdasarkan IP dan akun. |
| XSS dan pencurian token | Frontend menggunakan localStorage untuk token; keamanan seluruh sink HTML dinamis belum diaudit. | Audit semua penggunaan innerHTML, gunakan textContent untuk teks, sanitasi HTML bila diperlukan, dan pertimbangkan cookie HttpOnly + SameSite. |
| QR statis disalin/dibagikan | Token QR bersifat statis; lokasi fisik tidak diverifikasi. | Pertimbangkan token QR bertanda waktu/rotasi dan mekanisme pencegahan check-in jarak jauh. |
| WebSocket | Event join_place memvalidasi ID tempat, tetapi koneksi belum mewajibkan autentikasi pengguna. | Tentukan apakah data real-time memang publik; bila tidak, validasi token saat koneksi dan otorisasi room. |
| Logging alamat IP | Alamat IP disimpan dalam audit request. | Batasi akses, retensi, dan penggunaan data log sesuai kebutuhan. |

## Catatan pengujian

- Tes otorisasi yang tersedia mencakup beberapa endpoint admin penting; belum berarti semua endpoint admin sudah diuji satu per satu.
- Tes backend dan WebSocket dijalankan terpisah.
- Belum ada hasil penetration test atau audit keamanan independen.
- Untuk deployment, gunakan HTTPS, secret acak yang kuat, origin CORS yang spesifik, dan jangan aktifkan konfigurasi development.
