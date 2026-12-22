# Risiko Keamanan dan Mitigasi

| Risiko | Kondisi sekarang | Mitigasi |
|---|---|---|
| SQL Injection | Ditangani: akses data lewat ORM SQLAlchemy | Jangan menyusun SQL dari string input |
| Akses fitur admin oleh mahasiswa | Ditangani: peran dicek di backend, password di-hash | Tambahkan tes 403 untuk tiap endpoint admin |
| Tebak password (brute force) | **Belum ditangani** | Batasi percobaan login per IP dan akun |
| Pencurian token lewat XSS | Token disimpan di `localStorage`; sebagian output sudah di-escape | Escape semua `innerHTML`, atau pakai cookie HttpOnly |
| Check-in dari jauh memakai foto QR | **Belum ditangani**: token QR statis | Rotasi token berkala atau verifikasi lokasi |
