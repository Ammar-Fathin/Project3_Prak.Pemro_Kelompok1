from contextlib import contextmanager
from pathlib import Path

import mysql.connector

DatabaseError = mysql.connector.Error
FILE_ENV = Path(__file__).resolve().parent.parent / ".env"
FILE_SKEMA = FILE_ENV.parent / "database" / "schema.sql"


def baca_konfigurasi() -> dict:
    env = {}
    if FILE_ENV.exists():
        for baris in FILE_ENV.read_text(encoding="utf-8-sig").splitlines():
            baris = baris.strip()
            if baris and not baris.startswith("#") and "=" in baris:
                kunci, nilai = baris.split("=", 1)
                env[kunci.strip()] = nilai.strip()
    return {
        "host": env.get("DB_HOST", "localhost"),
        "port": int(env.get("DB_PORT", "3306")),
        "user": env.get("DB_USER", "root"),
        "password": env.get("DB_PASSWORD", ""),
        "database": env.get("DB_NAME", "peminjaman_lab"),
    }


def siapkan_database() -> None:
    konfigurasi = baca_konfigurasi()
    nama = konfigurasi.pop("database")
    sql = FILE_SKEMA.read_text(encoding="utf-8").replace("peminjaman_lab", nama)
    sql = "\n".join(baris.split("--")[0] for baris in sql.splitlines())

    koneksi = mysql.connector.connect(**konfigurasi)
    try:
        kursor = koneksi.cursor()
        for perintah in sql.split(";"):
            if perintah.strip():
                kursor.execute(perintah)
        kursor.close()
    finally:
        koneksi.close()


@contextmanager
def sesi():
    koneksi = mysql.connector.connect(**baca_konfigurasi())
    try:
        kursor = koneksi.cursor(dictionary=True)
        yield kursor
        kursor.close()
        koneksi.commit()
    except Exception:
        koneksi.rollback()
        raise
    finally:
        koneksi.close()


def ambil(sql: str, data: tuple = ()) -> list[dict]:
    with sesi() as kursor:
        kursor.execute(sql, data)
        return kursor.fetchall()


def jalankan(sql: str, data: tuple = ()) -> None:
    with sesi() as kursor:
        kursor.execute(sql, data)
