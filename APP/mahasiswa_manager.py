from . import database as db
from .entities import Mahasiswa


class MahasiswaManager:
    def __init__(self):
        self.data: dict[str, Mahasiswa] = {}
        self.muat_db()

    def muat_db(self) -> None:
        """Memuat data mahasiswa dari MySQL ke Dictionary."""
        for row in db.ambil("SELECT * FROM mahasiswa ORDER BY nim"):
            self.data[row["nim"]] = Mahasiswa(row["nim"], row["nama"], row["no_hp"])

    def tambah(self, nim: str, nama: str, noHp: str) -> bool:
        nim, nama, noHp = nim.strip(), nama.strip(), noHp.strip()
        if not nim or not nama or not noHp or nim in self.data:
            return False
        db.jalankan(
            "INSERT INTO mahasiswa (nim, nama, no_hp) VALUES (%s, %s, %s)",
            (nim, nama, noHp))
        self.data[nim] = Mahasiswa(nim, nama, noHp)
        return True

    def edit(self, nim: str, nama: str, noHp: str) -> bool:
        mhs = self.getByNim(nim)
        if not mhs or not nama.strip() or not noHp.strip():
            return False
        db.jalankan("UPDATE mahasiswa SET nama = %s, no_hp = %s WHERE nim = %s",
                    (nama.strip(), noHp.strip(), nim))
        mhs.ubahData(nama.strip(), noHp.strip())
        return True

    def hapus(self, nim: str) -> bool:
        mhs = self.getByNim(nim)
        if not mhs or mhs.statusAktifPeminjaman():
            return False
        with db.sesi() as kursor:
            kursor.execute("DELETE FROM transaksi WHERE nim = %s", (nim,))
            kursor.execute("DELETE FROM mahasiswa WHERE nim = %s", (nim,))
        del self.data[nim]
        return True

    def cari(self, kataKunci: str) -> list[Mahasiswa]:
        kunci = kataKunci.strip().casefold()
        return [m for m in self.data.values()
                if kunci in m.nim.casefold() or kunci in m.nama.casefold()]

    def getByNim(self, nim: str) -> Mahasiswa | None:
        return self.data.get(nim)

    def tampilkanSemua(self) -> list[Mahasiswa]:
        return list(self.data.values())
