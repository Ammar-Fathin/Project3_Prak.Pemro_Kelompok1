# File ini mengelola data peralatan dan kategori.
from . import database as db
from .entities import Peralatan, Kategori, KondisiAlat


# Class pengelola peralatan.
class PeralatanManager:
    def __init__(self):
        # data: semua alat; kategori: daftar kategori.
        self.data: dict[str, Peralatan] = {}
        self.kategori: dict[str, Kategori] = {}
        # Fungsi sementara; diganti oleh MenuApp dengan pengecekan asli.
        self.adaDalamTransaksiAktif = lambda kode: False
        # Ambil data dari database.
        self.muat_db()

    def muat_db(self) -> None:
        """Memuat kategori terlebih dahulu, kemudian peralatan."""
        # Kategori dimuat dulu karena setiap alat membutuhkannya.
        for row in db.ambil("SELECT * FROM kategori ORDER BY id_kategori"):
            self.kategori[row["id_kategori"]] = Kategori(
                row["id_kategori"], row["nama_kategori"])

        # Ambil semua alat dari tabel peralatan.
        for row in db.ambil("SELECT * FROM peralatan ORDER BY kode_alat"):
            # Ubah baris database menjadi objek Peralatan.
            self.data[row["kode_alat"]] = Peralatan(
                kodeAlat=row["kode_alat"],
                namaAlat=row["nama_alat"],
                kategori=self.kategori[row["id_kategori"]],
                # Teks dari database diubah menjadi Enum.
                kondisi=KondisiAlat(row["kondisi"]),
                # MySQL menyimpan boolean sebagai 0/1, jadi diubah ke True/False.
                dipinjam=bool(row["dipinjam"]),
                totalDipinjam=row["total_dipinjam"],
                dalamPemeliharaan=bool(row["dalam_pemeliharaan"]),
            )

    # Menambah kategori baru.
    def tambahKategori(self, idKategori: str, namaKategori: str) -> bool:
        idKategori, namaKategori = idKategori.strip(), namaKategori.strip()
        # Tolak jika kosong atau ID sudah ada.
        if not idKategori or not namaKategori or idKategori in self.kategori:
            return False
        # Simpan ke database, lalu ke dictionary.
        db.jalankan(
            "INSERT INTO kategori (id_kategori, nama_kategori) VALUES (%s, %s)",
            (idKategori, namaKategori))
        self.kategori[idKategori] = Kategori(idKategori, namaKategori)
        return True

    # Mengambil kategori berdasarkan ID.
    def getKategori(self, idKategori: str) -> Kategori | None:
        return self.kategori.get(idKategori)

    # Menambah alat baru.
    def tambahAlat(self, kode: str, nama: str, idKategori: str) -> bool:
        kode, nama = kode.strip(), nama.strip()
        kategori = self.getKategori(idKategori)
        # Tolak jika kosong, kode sudah ada, atau kategori tidak ditemukan.
        if not kode or not nama or kode in self.data or not kategori:
            return False
        # Tambah baris baru di tabel peralatan.
        db.jalankan(
            "INSERT INTO peralatan (kode_alat, nama_alat, id_kategori) "
            "VALUES (%s, %s, %s)", (kode, nama, idKategori))
        # Simpan juga ke dictionary.
        self.data[kode] = Peralatan(kode, nama, kategori)
        return True

    # Mengubah nama dan kategori alat.
    def editAlat(self, kode: str, nama: str, idKategori: str) -> bool:
        alat, kategori = self.data.get(kode), self.getKategori(idKategori)
        # Alat yang sedang dipinjam tidak boleh diubah.
        if not alat or not kategori or not nama.strip() or alat.dipinjam:
            return False
        # Simpan perubahan ke database.
        db.jalankan(
            "UPDATE peralatan SET nama_alat = %s, id_kategori = %s "
            "WHERE kode_alat = %s", (nama.strip(), idKategori, kode))
        alat.ubahData(nama.strip(), kategori)
        return True

    # Menghapus alat.
    def hapusAlat(self, kode: str) -> bool:
        alat = self.data.get(kode)
        # Tolak jika alat sedang dipinjam.
        if not alat or alat.dipinjam or self.adaDalamTransaksiAktif(kode):
            return False
        # Satu sesi: semua perintah berhasil, atau batal semua.
        with db.sesi() as kursor:
            # Hapus riwayat alat ini terlebih dahulu (syarat foreign key).
            kursor.execute("DELETE FROM detail_transaksi WHERE kode_alat = %s",
                           (kode,))
            # Hapus transaksi yang sudah tidak punya alat sama sekali.
            kursor.execute(
                "DELETE FROM transaksi WHERE id_transaksi NOT IN "
                "(SELECT id_transaksi FROM detail_transaksi)")
            # Terakhir, hapus alatnya.
            kursor.execute("DELETE FROM peralatan WHERE kode_alat = %s", (kode,))
        del self.data[kode]
        return True

    # Mencari alat lewat kode, nama, atau kategori.
    def cariAlat(self, kataKunci: str) -> list[Peralatan]:
        kunci = kataKunci.strip().casefold()
        return [a for a in self.data.values()
                if kunci in a.kodeAlat.casefold()
                or kunci in a.namaAlat.casefold()
                or kunci in a.kategori.namaKategori.casefold()]

    # List comprehension: saring alat yang memenuhi syarat.
    def daftarTersedia(self) -> list[Peralatan]:
        return [a for a in self.data.values() if a.isTersedia()]

    # Daftar alat yang sedang dipinjam.
    def daftarDipinjam(self) -> list[Peralatan]:
        return [a for a in self.data.values() if a.dipinjam]

    # Daftar alat rusak atau dalam pemeliharaan.
    def daftarRusak(self) -> list[Peralatan]:
        return [a for a in self.data.values()
                if a.kondisi != KondisiAlat.BAIK or a.dalamPemeliharaan]

    # Semua alat.
    def daftarSemua(self) -> list[Peralatan]:
        return list(self.data.values())

    # Menandai perbaikan alat sudah selesai.
    def selesaikanPemeliharaan(self, kode: str) -> bool:
        alat = self.data.get(kode)
        # Hanya untuk alat yang memang sedang dalam pemeliharaan.
        if not alat or not alat.dalamPemeliharaan or alat.dipinjam:
            return False
        # Ubah kondisi menjadi BAIK di database, lalu di memori.
        db.jalankan(
            "UPDATE peralatan SET kondisi = 'BAIK', dalam_pemeliharaan = FALSE "
            "WHERE kode_alat = %s", (kode,))
        alat.kondisi = KondisiAlat.BAIK
        alat.dalamPemeliharaan = False
        return True
