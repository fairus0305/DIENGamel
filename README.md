


# Dieng Amel Cabin

## Struktur
    app.py            rute, data contoh, validasi, database
    amel_cabin.db     database SQLite (tabel packages, bookings)
    templates/        base.html (navbar dan footer bersama) + 1 file per halaman
    static/css/       style.css (tampilan)
    static/js/        script.js (menu HP, tanggal, konfirmasi hapus)
    static/images/    foto placeholder

Fungsi template: index (beranda), about (detail penginapan), include, gallery,
booking (form), confirmation (rincian pesanan), admin_login, admin_dashboard.

## Instal dan jalankan (terminal VS Code)
1. Ekstrak ZIP, buka folder `dieng_amel_cabin` di VS Code, lalu Terminal > New Terminal.
2. Windows:

        python -m venv venv
        venv\Scripts\python -m pip install flask
        venv\Scripts\python app.py

   Mac/Linux:

        python3 -m venv venv
        venv/bin/python -m pip install flask
        venv/bin/python app.py

3. Buka http://127.0.0.1:5000. Berhenti dengan Ctrl+C.

## Admin (untuk pengujian)
http://127.0.0.1:5000/admin, username `admin`, password `dieng123`.

## Database
Dibuat otomatis oleh `siapkan_database()` saat app.py dijalankan.
Untuk mengulang dari kosong, hapus amel_cabin.db lalu jalankan lagi.

## Yang perlu diganti
- Bagian DATA CONTOH di app.py (alamat, harga, WhatsApp, fasilitas).
- Foto di static/images (pakai nama file yang sama).
- Akun admin dan secret_key.

## Catatan
Ini versi belajar. Sebelum dipakai online: matikan debug, tambahkan proteksi CSRF,
dan simpan password dalam bentuk hash. Belum ada cek tanggal bentrok antarpemesan.
