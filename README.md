# Project3_Prak.Pemro_Kelompok1# Sistem Peminjaman Alat LAB

Aplikasi terminal (CLI) untuk mengelola peminjaman alat laboratorium. Dibuat dengan Python memakai konsep OOP, `dict`, `list`, dan `mysql-connector-python`.

| Tahap | Penyimpanan data | Keterangan |
|-------|------------------|------------|
| **Proyek 1** | Sementara (memori) | Data hilang saat program ditutup |
| **Proyek 2** | Permanen (file CSV) | Data tetap ada saat program dibuka lagi |
| **Proyek 3** | RDBMS MySQL 8.4 | Data disimpan dalam tabel yang saling berelasi |

---

## 1. Anggota Kelompok

| No | Nama                    | NIM      |
|----|-------------------------|----------|
| 1  | Fathma Daniswara T.P    | K3525060 |
| 2  | Muhammad Ammar Fathin   | K3525065 |
| 3  | Sheva Jalu Atmaja       | K3525073 |

---

## 2. Deskripsi Sistem

Sistem ini membantu pengelola lab mencatat mahasiswa, alat, serta peminjaman dan pengembalian alat lewat menu bernomor di terminal.

**Fitur utama**
- **Mahasiswa:** tambah, ubah, hapus, cari, dan tampilkan. NIM harus unik. Mahasiswa yang masih punya transaksi aktif tidak bisa dihapus.
- **Alat dan kategori:** tambah, ubah, hapus, cari, dan tampilkan. Kategori bawaan: `K01` Alat Komputasi, `K02` Alat Jaringan, `K03` Alat Multimedia.
- **Peminjaman:** satu transaksi bisa memuat banyak alat. Lama pinjam 1–7 hari, maksimal 2 transaksi aktif per mahasiswa, dan ID dibuat otomatis (`TRX001`, `TRX002`, ...).
- **Pengembalian:** alat dikembalikan satu per satu dengan kondisi `BAIK`, `RUSAK_RINGAN`, atau `RUSAK_BERAT`. Status transaksi berubah otomatis: `DIPINJAM` → `SEBAGIAN_DIKEMBALIKAN` → `SELESAI`. Transaksi yang lewat batas ditandai `TERLAMBAT`.
- **Pemeliharaan:** alat yang dikembalikan dalam keadaan rusak tidak bisa dipinjam sampai diselesaikan lewat menu pemeliharaan.
- **Laporan:** daftar alat tersedia/dipinjam/rusak, riwayat per mahasiswa, dan statistik (5 alat dan 5 mahasiswa paling sering meminjam).

---

## 3. Struktur Program

```text
Project3_Prak.Pemro_Kelompok1/
├── main.py                  # titik masuk aplikasi
├── cek_koneksi.py           # uji koneksi ke MySQL
├── requirements.txt
├── .env.example             # contoh pengaturan koneksi
├── database/
│   └── schema.sql           # pembuatan database dan tabel
└── APP/
    ├── database.py          # koneksi MySQL
    ├── entities.py          # model data dan enum
    ├── mahasiswa_manager.py
    ├── peralatan_manager.py
    ├── transaksi_manager.py
    ├── tampilan.py
    └── menu_app.py
```

Hubungan antar class:

```text
MenuApp
 ├── MahasiswaManager ──► Mahasiswa
 ├── PeralatanManager ──► Peralatan ──► Kategori
 └── TransaksiManager ──► Transaksi ──► ItemPinjam ──► Peralatan
                              └──────► Mahasiswa
```

Menu utama: **1** Kelola mahasiswa, **2** Kelola peralatan, **3** Buat transaksi, **4** Tampilkan transaksi, **5** Pengembalian alat, **6** Cari transaksi per mahasiswa, **7** Alat tersedia, **8** Alat dipinjam, **9** Alat rusak/pemeliharaan, **10** Riwayat mahasiswa, **11** Statistik, **12** Selesaikan pemeliharaan, **0** Keluar.

---

## 4. Cara Menjalankan

**Syarat:** Python 3.10 atau lebih baru dan server MySQL 8.4. Jalankan dari folder yang berisi `main.py` (Windows).

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env      # lalu isi DB_PASSWORD dengan password root
.\.venv\Scripts\python main.py
```

---

## 5. Penyimpanan Database (Proyek 3)

| Tabel | Isi |
|-------|-----|
| `kategori` | ID dan nama kategori |
| `mahasiswa` | NIM, nama, no. HP |
| `peralatan` | Data dan status alat (relasi ke `kategori`) |
| `transaksi` | Peminjam, tanggal, status (relasi ke `mahasiswa`) |
| `detail_transaksi` | Satu baris per alat dalam transaksi (relasi ke `transaksi` dan `peralatan`) |

- Database dan tabel dibuat otomatis saat `main.py` dijalankan.
- Data dimuat ke `dict` saat program dibuka; setiap perubahan langsung ditulis ke MySQL.
- Peminjaman dan pengembalian memakai satu transaksi database (commit/rollback).
- Hapus mahasiswa/alat menghapus barisnya di MySQL beserta riwayat terkait (seperti Proyek 2).
- Perubahan langsung di MySQL baru terlihat setelah aplikasi dibuka ulang.

---

## 6. Pembagian Kontribusi Anggota

| Nama | NIM | Kontribusi |
|------|-----|------------|
| Fathma Daniswara T.P | K3525060 | `peralatan_manager.py & sqema.sql` |
| Muhammad Ammar Fathin | K3525065 | `mahasiswa_manager.py & sqema.sql` |
| Sheva Jalu Atmaja | K3525073 | `transaksi_manager.py & database.py` |
