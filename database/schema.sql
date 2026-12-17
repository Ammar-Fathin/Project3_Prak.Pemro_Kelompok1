CREATE DATABASE IF NOT EXISTS peminjaman_lab
    CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
USE peminjaman_lab;

CREATE TABLE IF NOT EXISTS kategori (
    id_kategori   VARCHAR(20)  PRIMARY KEY,
    nama_kategori VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS mahasiswa (
    nim   VARCHAR(20)  PRIMARY KEY,
    nama  VARCHAR(100) NOT NULL,
    no_hp VARCHAR(20)  NOT NULL
);


CREATE TABLE IF NOT EXISTS peralatan (
    kode_alat          VARCHAR(20)  PRIMARY KEY,
    nama_alat          VARCHAR(100) NOT NULL,
    id_kategori        VARCHAR(20)  NOT NULL,
    kondisi            ENUM('BAIK','RUSAK_RINGAN','RUSAK_BERAT') NOT NULL DEFAULT 'BAIK',
    dipinjam           BOOLEAN      NOT NULL DEFAULT FALSE,
    total_dipinjam     INT UNSIGNED NOT NULL DEFAULT 0,
    dalam_pemeliharaan BOOLEAN      NOT NULL DEFAULT FALSE,
    FOREIGN KEY (id_kategori) REFERENCES kategori (id_kategori)
);

CREATE TABLE IF NOT EXISTS transaksi (
    id_transaksi   VARCHAR(20) PRIMARY KEY,
    nim            VARCHAR(20) NOT NULL,
    tanggal_pinjam DATE        NOT NULL,
    batas_kembali  DATE        NOT NULL,
    status         ENUM('DIPINJAM','SEBAGIAN_DIKEMBALIKAN','SELESAI') NOT NULL,
    FOREIGN KEY (nim) REFERENCES mahasiswa (nim)
);

CREATE TABLE IF NOT EXISTS detail_transaksi (
    id_detail       INT AUTO_INCREMENT PRIMARY KEY,
    id_transaksi    VARCHAR(20) NOT NULL,
    kode_alat       VARCHAR(20) NOT NULL,
    tanggal_kembali DATE NULL,
    kondisi_kembali ENUM('BAIK','RUSAK_RINGAN','RUSAK_BERAT') NULL,
    UNIQUE (id_transaksi, kode_alat),
    FOREIGN KEY (id_transaksi) REFERENCES transaksi (id_transaksi) ON DELETE CASCADE,
    FOREIGN KEY (kode_alat) REFERENCES peralatan (kode_alat)
);
