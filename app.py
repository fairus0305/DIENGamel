"""Website pemesanan Dieng Amel Cabin (Flask + SQLite)."""
import os
import sqlite3
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort

# File statis ada di public/static (syarat Vercel)
app = Flask(__name__, static_folder="public/static", static_url_path="/static")

# Di Vercel, nilai ini diisi lewat Environment Variables
# Terima DATABASE_URL, juga yang berawalan seperti DIENG_DB_DATABASE_URL
DATABASE_URL = os.environ.get("DATABASE_URL") or next(
    (nilai for nama, nilai in os.environ.items() if nama.endswith("_DATABASE_URL")), None)
ONLINE = bool(os.environ.get("VERCEL"))
if ONLINE and not (DATABASE_URL and os.environ.get("SECRET_KEY")
                   and os.environ.get("ADMIN_PASSWORD")):
    raise RuntimeError("Isi DATABASE_URL, SECRET_KEY, dan ADMIN_PASSWORD di Vercel")
app.secret_key = os.environ.get("SECRET_KEY", "kunci-untuk-laptop-saja")

# Lokasi database (satu folder dengan app.py)
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "amel_cabin.db")

# Akun admin (password "dieng123" hanya berlaku di laptop)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "dieng123")

STATUS_LIST = ["Menunggu", "Dikonfirmasi", "Selesai", "Dibatalkan"]

# ===== DATA CONTOH: ganti dengan informasi asli =====
INFO = {
    "nama": "Dieng Amel Cabin",
    "deskripsi": "Cabin kayu yang hangat di dataran tinggi Dieng, cocok untuk keluarga dan teman yang ingin menikmati udara sejuk dan kabut pagi.",
    "lokasi": "Dieng Kulon, Banjarnegara, Jawa Tengah (contoh)",
    "kapasitas": 6,
    "kamar": 2,
    "checkin": "14.00 WIB",
    "checkout": "12.00 WIB",
    "whatsapp": "0812-0000-0000",
}
KEUNGGULAN = [
    ("Udara pegunungan", "Sejuk sepanjang hari, berkabut di pagi hari."),
    ("Dekat wisata", "Mudah menuju kawah, telaga, dan candi."),
    ("Nyaman bersama", "Ruang yang pas untuk keluarga atau teman."),
]
TERMASUK = ["Penginapan sesuai kapasitas paket", "Tempat tidur, bantal, dan selimut",
            "Kamar mandi", "Air mineral", "Area parkir", "Wi-Fi (jika tersedia)",
            "Pemandangan alam"]
TAMBAHAN = [("Extra bed", 75000), ("Paket BBQ", 150000),
            ("Kayu bakar api unggun", 50000), ("Sarapan per orang", 25000)]
GALERI = [("cabin.jpg", "Tampilan luar cabin"), ("interior.jpg", "Interior kamar"),
          ("bathroom.jpg", "Kamar mandi"), ("around.jpg", "Area sekitar"),
          ("view.jpg", "Pemandangan alam Dieng")]
# Data AWAL saja; setelah itu ubah lewat halaman admin.
# id, nama, harga per malam, maksimal tamu
PAKET = [
    (1, "Paket Berdua", 350000, 2),
    (2, "Paket Keluarga", 550000, 4),
    (3, "Paket Rombongan", 750000, 6),
]


def buka_db():
    """Membuka koneksi: Postgres jika ada DATABASE_URL, selain itu SQLite."""
    if DATABASE_URL:
        import psycopg
        from psycopg.rows import dict_row
        return psycopg.connect(DATABASE_URL, row_factory=dict_row, prepare_threshold=None)
    koneksi = sqlite3.connect(DB_PATH)
    koneksi.row_factory = sqlite3.Row
    return koneksi


def sesuaikan(sql):
    """Menyesuaikan penulisan SQL untuk Postgres."""
    if DATABASE_URL:
        sql = sql.replace("?", "%s")
        sql = sql.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
    return sql


def jalankan(sql, data=()):
    """Menjalankan INSERT/UPDATE/DELETE. Dengan RETURNING id, mengembalikan id."""
    db = buka_db()
    hasil = db.execute(sesuaikan(sql), data)
    baris = hasil.fetchone() if "RETURNING" in sql else None
    db.commit()
    db.close()
    return baris["id"] if baris else None


def ambil(sql, data=()):
    """Menjalankan SELECT, mengembalikan daftar baris."""
    db = buka_db()
    baris = db.execute(sesuaikan(sql), data).fetchall()
    db.close()
    return baris


def siapkan_database():
    """Membuat tabel. Data awal hanya diisi saat tabel pertama kali dibuat."""
    if DATABASE_URL:
        daftar = "SELECT tablename AS name FROM pg_tables WHERE schemaname='public'"
    else:
        daftar = "SELECT name FROM sqlite_master"
    tabel = [baris["name"] for baris in ambil(daftar)]
    jalankan("""CREATE TABLE IF NOT EXISTS packages (
        id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT, harga INTEGER, maks_tamu INTEGER)""")
    jalankan("""CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT, whatsapp TEXT, email TEXT,
        checkin TEXT, checkout TEXT, tamu INTEGER, paket TEXT, total INTEGER,
        catatan TEXT, status TEXT DEFAULT 'Menunggu')""")
    jalankan("""CREATE TABLE IF NOT EXISTS extras (
        id INTEGER PRIMARY KEY AUTOINCREMENT, nama TEXT, harga INTEGER)""")
    if "packages" not in tabel:
        for data in PAKET:
            jalankan("INSERT INTO packages (nama, harga, maks_tamu) VALUES (?,?,?)", data[1:])
    if "extras" not in tabel:
        for data in TAMBAHAN:
            jalankan("INSERT INTO extras (nama, harga) VALUES (?,?)", data)


@app.template_filter("rupiah")
def rupiah(angka):
    """350000 menjadi Rp350.000."""
    return "Rp" + f"{angka:,}".replace(",", ".")


@app.context_processor
def data_umum():
    """Data yang bisa dipakai di semua template."""
    return {"info": INFO}


# ===== HALAMAN PENGUNJUNG =====
@app.route("/")
def index():
    paket = ambil("SELECT * FROM packages ORDER BY harga")
    return render_template("index.html", keunggulan=KEUNGGULAN, paket=paket)


@app.route("/tentang")
def about():
    paket = ambil("SELECT * FROM packages ORDER BY harga")
    return render_template("about.html", paket=paket)


@app.route("/include")
def include():
    return render_template("include.html", termasuk=TERMASUK, tambahan=ambil("SELECT * FROM extras"))


@app.route("/galeri")
def gallery():
    return render_template("gallery.html", galeri=GALERI)


def periksa_form(form):
    """Validasi form. Mengembalikan (pesan_error, paket, jumlah_malam)."""
    wajib = ["nama", "whatsapp", "email", "checkin", "checkout", "tamu", "paket"]
    for kolom in wajib:
        if not form.get(kolom, "").strip():
            return "Semua kolom wajib diisi (kecuali catatan).", None, 0
    try:
        masuk = date.fromisoformat(form["checkin"])
        keluar = date.fromisoformat(form["checkout"])
        tamu = int(form["tamu"])
        int(form["paket"])
    except ValueError:
        return "Format tanggal atau jumlah tamu salah.", None, 0
    hasil = ambil("SELECT * FROM packages WHERE id=?", (form["paket"],))
    if not hasil:
        return "Paket tidak ditemukan.", None, 0
    paket = hasil[0]
    if masuk < date.today():
        return "Tanggal check-in sudah lewat.", None, 0
    if keluar <= masuk:
        return "Tanggal check-out harus setelah tanggal check-in.", None, 0
    if tamu < 1 or tamu > paket["maks_tamu"]:
        return f"{paket['nama']} untuk 1 sampai {paket['maks_tamu']} tamu.", None, 0
    return None, paket, (keluar - masuk).days


@app.route("/booking", methods=["GET", "POST"])
def booking():
    if request.method == "POST":
        f = request.form
        error, paket, malam = periksa_form(f)
        if error:
            flash(error, "error")
        else:
            id_baru = jalankan(
                """INSERT INTO bookings (nama, whatsapp, email, checkin, checkout,
                   tamu, paket, total, catatan) VALUES (?,?,?,?,?,?,?,?,?) RETURNING id""",
                (f["nama"].strip(), f["whatsapp"].strip(), f["email"].strip(),
                 f["checkin"], f["checkout"], int(f["tamu"]), paket["nama"],
                 paket["harga"] * malam, f.get("catatan", "").strip()))
            session["booking_id"] = id_baru  # hanya pemesan yang bisa melihat
            flash("Pemesanan berhasil disimpan!", "sukses")
            return redirect(url_for("confirmation"))
    paket = ambil("SELECT * FROM packages ORDER BY harga")
    return render_template("booking.html", paket=paket, f=request.form,
                           hari_ini=date.today().isoformat())


@app.route("/konfirmasi")
def confirmation():
    hasil = ambil("SELECT * FROM bookings WHERE id=?", (session.get("booking_id"),))
    if not hasil:
        return redirect(url_for("booking"))
    return render_template("confirmation.html", b=hasil[0])


# ===== HALAMAN ADMIN =====
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if (request.form.get("username") == ADMIN_USERNAME
                and request.form.get("password") == ADMIN_PASSWORD):
            session["admin"] = True
            return redirect(url_for("admin_dashboard"))
        flash("Username atau password salah.", "error")
    return render_template("admin_login.html")


@app.route("/admin")
def admin_dashboard():
    if not session.get("admin"):
        return redirect(url_for("admin_login"))
    detail = None
    id_detail = request.args.get("detail", type=int)
    if id_detail:
        hasil = ambil("SELECT * FROM bookings WHERE id=?", (id_detail,))
        detail = hasil[0] if hasil else None
    return render_template("admin_dashboard.html", detail=detail, status_list=STATUS_LIST,
                           bookings=ambil("SELECT * FROM bookings ORDER BY id DESC"),
                           paket=ambil("SELECT * FROM packages"),
                           tambahan=ambil("SELECT * FROM extras"))


@app.route("/admin/status/<int:id_booking>", methods=["POST"])
def ubah_status(id_booking):
    if not session.get("admin"):
        abort(403)
    status = request.form.get("status")
    if status in STATUS_LIST:
        jalankan("UPDATE bookings SET status=? WHERE id=?", (status, id_booking))
        flash("Status diperbarui.", "sukses")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/hapus/<int:id_booking>", methods=["POST"])
def hapus_booking(id_booking):
    if not session.get("admin"):
        abort(403)
    jalankan("DELETE FROM bookings WHERE id=?", (id_booking,))
    flash("Pemesanan dihapus.", "sukses")
    return redirect(url_for("admin_dashboard"))


# Tambah, ubah, dan hapus paket atau opsi tambahan
@app.route("/admin/<jenis>/simpan", methods=["POST"])
def simpan_opsi(jenis):
    if not session.get("admin"):
        abort(403)
    if jenis not in ("packages", "extras"):
        abort(404)
    f = request.form
    id_opsi = f.get("id")  # kosong berarti data baru
    if f.get("aksi") == "hapus":
        jalankan(f"DELETE FROM {jenis} WHERE id=?", (id_opsi,))
        flash("Data dihapus.", "sukses")
        return redirect(url_for("admin_dashboard"))
    nama = f.get("nama", "").strip()
    try:
        harga = int(f.get("harga", ""))
        maks = int(f.get("maks_tamu", "1"))
    except ValueError:
        harga = maks = 0
    if not nama or harga < 1 or maks < 1:
        flash("Nama wajib diisi; harga dan tamu harus angka lebih dari 0.", "error")
        return redirect(url_for("admin_dashboard"))
    if jenis == "packages":
        if id_opsi:
            jalankan("UPDATE packages SET nama=?, harga=?, maks_tamu=? WHERE id=?",
                     (nama, harga, maks, id_opsi))
        else:
            jalankan("INSERT INTO packages (nama, harga, maks_tamu) VALUES (?,?,?)",
                     (nama, harga, maks))
    else:
        if id_opsi:
            jalankan("UPDATE extras SET nama=?, harga=? WHERE id=?", (nama, harga, id_opsi))
        else:
            jalankan("INSERT INTO extras (nama, harga) VALUES (?,?)", (nama, harga))
    flash("Data disimpan.", "sukses")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("index"))


siapkan_database()

if __name__ == "__main__":
    app.run(debug=True)  # matikan debug jika dipakai online
