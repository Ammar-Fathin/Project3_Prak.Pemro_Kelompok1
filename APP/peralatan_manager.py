from . import database as db
from .entities import Peralatan, Kategori, KondisiAlat


class PeralatanManager:
    def __init__(self):
        self.data: dict[str, Peralatan] = {}
        self.kategori: dict[str, Kategori] = {}
        self.adaDalamTransaksiAktif = lambda kode: False
        self.muat_db()

    def muat_db(self) -> None:
        """Memuat kategori terlebih dahulu, kemudian peralatan."""
        for row in db.ambil("SELECT * FROM kategori ORDER BY id_kategori"):
            self.kategori[row["id_kategori"]] = Kategori(
                row["id_kategori"], row["nama_kategori"])

        for row in db.ambil("SELECT * FROM peralatan ORDER BY kode_alat"):
            self.data[row["kode_alat"]] = Peralatan(
                kodeAlat=row["kode_alat"],
                namaAlat=row["nama_alat"],
                kategori=self.kategori[row["id_kategori"]],
                kondisi=KondisiAlat(row["kondisi"]),
                dipinjam=bool(row["dipinjam"]),
                totalDipinjam=row["total_dipinjam"],
                dalamPemeliharaan=bool(row["dalam_pemeliharaan"]),
            )

    def tambahKategori(self, idKategori: str, namaKategori: str) -> bool:
        idKategori, namaKategori = idKategori.strip(), namaKategori.strip()
        if not idKategori or not namaKategori or idKategori in self.kategori:
            return False
        db.jalankan(
            "INSERT INTO kategori (id_kategori, nama_kategori) VALUES (%s, %s)",
            (idKategori, namaKategori))
        self.kategori[idKategori] = Kategori(idKategori, namaKategori)
        return True

    def getKategori(self, idKategori: str) -> Kategori | None:
        return self.kategori.get(idKategori)

    def tambahAlat(self, kode: str, nama: str, idKategori: str) -> bool:
        kode, nama = kode.strip(), nama.strip()
        kategori = self.getKategori(idKategori)
        if not kode or not nama or kode in self.data or not kategori:
            return False
        db.jalankan(
            "INSERT INTO peralatan (kode_alat, nama_alat, id_kategori) "
            "VALUES (%s, %s, %s)", (kode, nama, idKategori))
        self.data[kode] = Peralatan(kode, nama, kategori)
        return True

    def editAlat(self, kode: str, nama: str, idKategori: str) -> bool:
        alat, kategori = self.data.get(kode), self.getKategori(idKategori)
        if not alat or not kategori or not nama.strip() or alat.dipinjam:
            return False
        db.jalankan(
            "UPDATE peralatan SET nama_alat = %s, id_kategori = %s "
            "WHERE kode_alat = %s", (nama.strip(), idKategori, kode))
        alat.ubahData(nama.strip(), kategori)
        return True

    def hapusAlat(self, kode: str) -> bool:
        alat = self.data.get(kode)
        if not alat or alat.dipinjam or self.adaDalamTransaksiAktif(kode):
            return False
        with db.sesi() as kursor:
            kursor.execute("DELETE FROM detail_transaksi WHERE kode_alat = %s",
                           (kode,))
            kursor.execute(
                "DELETE FROM transaksi WHERE id_transaksi NOT IN "
                "(SELECT id_transaksi FROM detail_transaksi)")
            kursor.execute("DELETE FROM peralatan WHERE kode_alat = %s", (kode,))
        del self.data[kode]
        return True

    def cariAlat(self, kataKunci: str) -> list[Peralatan]:
        kunci = kataKunci.strip().casefold()
        return [a for a in self.data.values()
                if kunci in a.kodeAlat.casefold()
                or kunci in a.namaAlat.casefold()
                or kunci in a.kategori.namaKategori.casefold()]

    def daftarTersedia(self) -> list[Peralatan]:
        return [a for a in self.data.values() if a.isTersedia()]

    def daftarDipinjam(self) -> list[Peralatan]:
        return [a for a in self.data.values() if a.dipinjam]

    def daftarRusak(self) -> list[Peralatan]:
        return [a for a in self.data.values()
                if a.kondisi != KondisiAlat.BAIK or a.dalamPemeliharaan]

    def daftarSemua(self) -> list[Peralatan]:
        return list(self.data.values())

    def selesaikanPemeliharaan(self, kode: str) -> bool:
        alat = self.data.get(kode)
        if not alat or not alat.dalamPemeliharaan or alat.dipinjam:
            return False
        db.jalankan(
            "UPDATE peralatan SET kondisi = 'BAIK', dalam_pemeliharaan = FALSE "
            "WHERE kode_alat = %s", (kode,))
        alat.kondisi = KondisiAlat.BAIK
        alat.dalamPemeliharaan = False
        return True
