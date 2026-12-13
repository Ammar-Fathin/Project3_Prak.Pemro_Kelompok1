from . import database as db
from .entities import Mahasiswa


class MahasiswaManager:
    def __init__(self):
        # data: semua mahasiswa, dengan NIM sebagai kunci.
        self.data: dict[str, Mahasiswa] = {}
        # Langsung ambil data dari database saat objek dibuat.
        self.muat_db()

    def muat_db(self) -> None:
        """Memuat data mahasiswa dari MySQL ke Dictionary."""
        # Setiap "row" adalah satu baris tabel mahasiswa.
        for row in db.ambil("SELECT * FROM mahasiswa ORDER BY nim"):
            # Ubah baris database menjadi objek Mahasiswa.
            self.data[row["nim"]] = Mahasiswa(row["nim"], row["nama"], row["no_hp"])

    # Menambah mahasiswa. Hasil True = berhasil, False = gagal.
    def tambah(self, nim: str, nama: str, noHp: str) -> bool:
        # Buang spasi berlebih pada input.
        nim, nama, noHp = nim.strip(), nama.strip(), noHp.strip()
        # Tolak jika ada yang kosong atau NIM sudah dipakai.
        if not nim or not nama or not noHp or nim in self.data:
            return False
        # INSERT menambah baris baru di tabel mahasiswa.
        db.jalankan(
            "INSERT INTO mahasiswa (nim, nama, no_hp) VALUES (%s, %s, %s)",
            (nim, nama, noHp))
        # Simpan juga ke dictionary.
        self.data[nim] = Mahasiswa(nim, nama, noHp)
        return True

    # Mengubah nama dan nomor HP.
    def edit(self, nim: str, nama: str, noHp: str) -> bool:
        mhs = self.getByNim(nim)
        # Gagal jika mahasiswa tidak ada atau input kosong.
        if not mhs or not nama.strip() or not noHp.strip():
            return False
        # UPDATE: ubah baris yang NIM-nya cocok.
        db.jalankan("UPDATE mahasiswa SET nama = %s, no_hp = %s WHERE nim = %s",
                    (nama.strip(), noHp.strip(), nim))
        # Samakan objek di memori dengan database.
        mhs.ubahData(nama.strip(), noHp.strip())
        return True

    # Menghapus mahasiswa.
    def hapus(self, nim: str) -> bool:
        mhs = self.getByNim(nim)
        # Tidak boleh dihapus jika masih meminjam.
        if not mhs or mhs.statusAktifPeminjaman():
            return False
        # Satu sesi: riwayat dan mahasiswa terhapus bersama, atau batal semua.
        with db.sesi() as kursor:
            # Riwayat dihapus dulu (rinciannya ikut terhapus oleh CASCADE).
            kursor.execute("DELETE FROM transaksi WHERE nim = %s", (nim,))
            kursor.execute("DELETE FROM mahasiswa WHERE nim = %s", (nim,))
        # Hapus juga dari dictionary.
        del self.data[nim]
        return True

    # Mencari berdasarkan sebagian NIM atau nama.
    def cari(self, kataKunci: str) -> list[Mahasiswa]:
        # casefold: abaikan perbedaan huruf besar/kecil.
        kunci = kataKunci.strip().casefold()
        return [m for m in self.data.values()
                if kunci in m.nim.casefold() or kunci in m.nama.casefold()]

    # Ambil satu mahasiswa; None jika tidak ada.
    def getByNim(self, nim: str) -> Mahasiswa | None:
        return self.data.get(nim)

    # Ambil semua mahasiswa sebagai list.
    def tampilkanSemua(self) -> list[Mahasiswa]:
        return list(self.data.values())
