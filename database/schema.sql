-- Skema database Proyek 3 (MySQL 8.4). Aman dijalankan berulang kali.
-- Buat database jika belum ada. utf8mb4_0900_bin membedakan huruf besar/kecil.
CREATE DATABASE IF NOT EXISTS peminjaman_lab
    CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
-- Pilih database yang akan dipakai.
USE peminjaman_lab;

-- Tabel kategori alat.
CREATE TABLE IF NOT EXISTS kategori (
    -- PRIMARY KEY: penanda unik tiap baris.
    id_kategori   VARCHAR(20)  PRIMARY KEY,
    -- VARCHAR(100): teks maksimal 100 karakter. NOT NULL: wajib diisi.
    nama_kategori VARCHAR(100) NOT NULL
);

-- Tabel mahasiswa.
CREATE TABLE IF NOT EXISTS mahasiswa (
    nim   VARCHAR(20)  PRIMARY KEY,
    nama  VARCHAR(100) NOT NULL,
    no_hp VARCHAR(20)  NOT NULL
);

-- Tabel peralatan.
CREATE TABLE IF NOT EXISTS peralatan (
    kode_alat          VARCHAR(20)  PRIMARY KEY,
    nama_alat          VARCHAR(100) NOT NULL,
    id_kategori        VARCHAR(20)  NOT NULL,
    -- ENUM: hanya boleh salah satu dari nilai yang tertulis.
    kondisi            ENUM('BAIK','RUSAK_RINGAN','RUSAK_BERAT') NOT NULL DEFAULT 'BAIK',
    -- DEFAULT: nilai otomatis jika tidak diisi.
    dipinjam           BOOLEAN      NOT NULL DEFAULT FALSE,
    -- INT UNSIGNED: bilangan bulat tidak negatif.
    total_dipinjam     INT UNSIGNED NOT NULL DEFAULT 0,
    dalam_pemeliharaan BOOLEAN      NOT NULL DEFAULT FALSE,
    -- FOREIGN KEY: id_kategori harus ada di tabel kategori.
    FOREIGN KEY (id_kategori) REFERENCES kategori (id_kategori)
);

-- Tabel transaksi (data umum peminjaman).
CREATE TABLE IF NOT EXISTS transaksi (
    id_transaksi   VARCHAR(20) PRIMARY KEY,
    nim            VARCHAR(20) NOT NULL,
    tanggal_pinjam DATE        NOT NULL,
    batas_kembali  DATE        NOT NULL,
    status         ENUM('DIPINJAM','SEBAGIAN_DIKEMBALIKAN','SELESAI') NOT NULL,
    -- Peminjam harus terdaftar di tabel mahasiswa.
    FOREIGN KEY (nim) REFERENCES mahasiswa (nim)
);

-- Tabel rincian: satu baris untuk tiap alat yang dipinjam.
CREATE TABLE IF NOT EXISTS detail_transaksi (
    -- AUTO_INCREMENT: nomor bertambah otomatis.
    id_detail       INT AUTO_INCREMENT PRIMARY KEY,
    id_transaksi    VARCHAR(20) NOT NULL,
    kode_alat       VARCHAR(20) NOT NULL,
    -- NULL: boleh kosong (alat belum kembali).
    tanggal_kembali DATE NULL,
    kondisi_kembali ENUM('BAIK','RUSAK_RINGAN','RUSAK_BERAT') NULL,
    -- UNIQUE: alat yang sama tidak boleh dua kali dalam satu transaksi.
    UNIQUE (id_transaksi, kode_alat),
    -- ON DELETE CASCADE: rincian ikut terhapus jika transaksinya dihapus.
    FOREIGN KEY (id_transaksi) REFERENCES transaksi (id_transaksi) ON DELETE CASCADE,
    FOREIGN KEY (kode_alat) REFERENCES peralatan (kode_alat)
);
