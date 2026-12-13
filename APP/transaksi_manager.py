# timedelta: selisih waktu, dipakai menghitung batas kembali.
from datetime import date, timedelta
from . import database as db
from .entities import Transaksi, ItemPinjam, StatusTransaksi, KondisiAlat


class TransaksiManager:
    # Menerima pengelola mahasiswa dan alat agar bisa mengakses datanya.
    def __init__(self, mahasiswaMgr, alatMgr):
        self.data: dict[str, Transaksi] = {}
        self.mhsMgr = mahasiswaMgr
        self.alatMgr = alatMgr
        # counter: nomor untuk ID transaksi berikutnya.
        self.counter = 1
        self.muat_db()

    # Dipanggil setelah ada data dihapus, agar memori sama dengan database.
    def muat_ulang(self) -> None:
        self.data.clear()
        self.muat_db()

    def muat_db(self) -> None:
        """Membangun kembali objek transaksi dan relasinya dari MySQL."""
        # Muat data transaksi (urut TRX001, TRX002, ...).
        for row in db.ambil("SELECT * FROM transaksi "
                            "ORDER BY LENGTH(id_transaksi), id_transaksi"):
            # Buat objek Transaksi; daftar alatnya diisi di langkah berikutnya.
            self.data[row["id_transaksi"]] = Transaksi(
                idTransaksi=row["id_transaksi"],
                mahasiswa=self.mhsMgr.getByNim(row["nim"]),
                daftarItem=[],
                tanggalPinjam=row["tanggal_pinjam"],
                batasKembali=row["batas_kembali"],
                status=StatusTransaksi(row["status"]),
            )

        # Muat rincian alat dan masukkan ke transaksinya masing-masing.
        for row in db.ambil("SELECT * FROM detail_transaksi ORDER BY id_detail"):
            # Kondisi masih kosong (None) jika alat belum kembali.
            kondisi = row["kondisi_kembali"]
            self.data[row["id_transaksi"]].daftarItem.append(ItemPinjam(
                self.alatMgr.data.get(row["kode_alat"]),
                row["tanggal_kembali"],
                KondisiAlat(kondisi) if kondisi else None,
            ))

        # Status alat tidak dihitung ulang: tabel peralatan adalah acuannya.
        # Catat transaksi yang masih aktif pada mahasiswanya.
        for trx in self.data.values():
            if trx.isAktif():
                trx.mahasiswa.tambahTransaksiAktif(trx.idTransaksi)

        # Cari nomor terbesar. id_trx[3:] = teks setelah "TRX".
        nomor = [int(id_trx[3:]) for id_trx in self.data
                 if id_trx.startswith("TRX") and id_trx[3:].isdigit()]
        # Nomor berikutnya = terbesar + 1.
        self.counter = max(nomor, default=0) + 1

    # Membuat peminjaman. Hasil: (transaksi, pesan).
    def buatTransaksi(self, nim: str, listKodeAlat: list[str], lamaHari: int = 7):
        # --- Pemeriksaan aturan sebelum meminjam ---
        mahasiswa = self.mhsMgr.getByNim(nim)
        if mahasiswa is None:
            return None, "Mahasiswa tidak ditemukan."
        # Maksimal 2 transaksi aktif.
        if not mahasiswa.bisaMeminjam():
            return None, "Mahasiswa sudah memiliki maksimal 2 transaksi aktif."
        # Minimal satu alat.
        if not listKodeAlat:
            return None, "Pilih minimal satu alat."
        # set() membuang duplikat; jika jumlahnya beda, ada kode ganda.
        if len(set(listKodeAlat)) != len(listKodeAlat):
            return None, "Kode alat tidak boleh duplikat dalam satu transaksi."
        # Lama pinjam 1 sampai 7 hari.
        if not isinstance(lamaHari, int) or not 1 <= lamaHari <= 7:
            return None, "Lama peminjaman harus antara 1 sampai 7 hari."

        # Pastikan setiap alat ada dan tersedia.
        alat_dipilih = []
        for kode in listKodeAlat:
            alat = self.alatMgr.data.get(kode)
            if alat is None:
                return None, f"Alat {kode} tidak ditemukan."
            if not alat.isTersedia():
                return None, f"Alat {kode} tidak tersedia untuk dipinjam."
            alat_dipilih.append(alat)

        # --- Membuat objek transaksi ---
        hari_ini = date.today()
        # Format ID tiga digit, contoh TRX001.
        id_trx = f"TRX{self.counter:03d}"
        transaksi = Transaksi(
            idTransaksi=id_trx, mahasiswa=mahasiswa,
            daftarItem=[ItemPinjam(a) for a in alat_dipilih],
            tanggalPinjam=hari_ini, batasKembali=hari_ini + timedelta(days=lamaHari)
        )
        # Simpan ke database dulu: semua berhasil, atau semua dibatalkan.
        # Satu sesi: jika satu perintah gagal, semuanya dibatalkan.
        with db.sesi() as kursor:
            # 1) Simpan data transaksi.
            kursor.execute(
                "INSERT INTO transaksi VALUES (%s, %s, %s, %s, %s)",
                (id_trx, nim, transaksi.tanggalPinjam,
                 transaksi.batasKembali, transaksi.status.value))
            for kode in listKodeAlat:
                # 2) Simpan setiap alat yang dipinjam.
                kursor.execute(
                    "INSERT INTO detail_transaksi (id_transaksi, kode_alat) "
                    "VALUES (%s, %s)", (id_trx, kode))
                # 3) Tandai alat sedang dipinjam.
                kursor.execute(
                    "UPDATE peralatan SET dipinjam = TRUE, "
                    "total_dipinjam = total_dipinjam + 1 WHERE kode_alat = %s",
                    (kode,))

        # Setelah database berhasil, baru perbarui data di memori.
        self.data[id_trx] = transaksi
        self.counter += 1
        mahasiswa.tambahTransaksiAktif(id_trx)
        for alat in alat_dipilih:
            alat.tandaiDipinjam()

        # Kembalikan hasil beserta pesan.
        return transaksi, "Transaksi berhasil dibuat."

    # Mencatat pengembalian satu alat.
    def prosesPengembalian(self, idTrx: str, kodeAlat: str, kondisi: KondisiAlat):
        transaksi = self.data.get(idTrx)
        # Transaksi harus ada dan masih aktif.
        if transaksi is None or not transaksi.isAktif():
            return False, "Transaksi aktif tidak ditemukan."
        # isinstance: pastikan tipe datanya benar.
        if not isinstance(kondisi, KondisiAlat):
            return False, "Kondisi alat tidak valid."
        # Cari alat tersebut di dalam transaksi.
        for item in transaksi.daftarItem:
            if item.alat.kodeAlat == kodeAlat and not item.sudahKembali():
                hari_ini = date.today()
                # Apakah masih ada alat lain yang belum kembali?
                masih_ada = any(i is not item and not i.sudahKembali()
                                for i in transaksi.daftarItem)
                # Tentukan status baru transaksi.
                status = (StatusTransaksi.SEBAGIAN_DIKEMBALIKAN if masih_ada
                          else StatusTransaksi.SELESAI)
                # Ketiga perubahan disimpan sekaligus.
                with db.sesi() as kursor:
                    # 1) Catat tanggal dan kondisi kembali.
                    kursor.execute(
                        "UPDATE detail_transaksi SET tanggal_kembali = %s, "
                        "kondisi_kembali = %s "
                        "WHERE id_transaksi = %s AND kode_alat = %s",
                        (hari_ini, kondisi.value, idTrx, kodeAlat))
                    # 2) Perbarui status dan kondisi alat.
                    kursor.execute(
                        "UPDATE peralatan SET dipinjam = FALSE, kondisi = %s, "
                        "dalam_pemeliharaan = %s WHERE kode_alat = %s",
                        (kondisi.value, kondisi != KondisiAlat.BAIK, kodeAlat))
                    # 3) Perbarui status transaksi.
                    kursor.execute(
                        "UPDATE transaksi SET status = %s WHERE id_transaksi = %s",
                        (status.value, idTrx))
                # Perbarui objek di memori.
                item.kembalikan(kondisi, hari_ini)
                transaksi.perbaruiStatus()
                return True, "Pengembalian alat berhasil dicatat."
        # Sampai di sini berarti alatnya tidak ditemukan.
        return False, "Alat tidak ditemukan pada transaksi atau sudah dikembalikan."

    # Semua transaksi.
    def tampilSemua(self) -> list[Transaksi]:
        return list(self.data.values())

    # Transaksi milik satu mahasiswa.
    def cariByMahasiswa(self, nim: str) -> list[Transaksi]:
        return [t for t in self.data.values() if t.mahasiswa.nim == nim]

    # Riwayat memakai pencarian yang sama.
    def riwayatMahasiswa(self, nim: str) -> list[Transaksi]:
        return self.cariByMahasiswa(nim)

    # True jika alat tercatat pada transaksi yang masih aktif.
    def adaAlatDalamTransaksiAktif(self, kodeAlat: str) -> bool:
        return any(t.isAktif() and any(i.alat.kodeAlat == kodeAlat for i in t.daftarItem)
                   for t in self.data.values())

    # Menghitung ringkasan untuk menu statistik.
    def statistik(self) -> dict:
        # Dictionary untuk menghitung berapa kali muncul.
        hitung_alat, hitung_mhs = {}, {}
        for trx in self.data.values():
            nim = trx.mahasiswa.nim
            # get(nim, 0): mulai dari 0 jika belum ada.
            hitung_mhs[nim] = hitung_mhs.get(nim, 0) + 1
            for item in trx.daftarItem:
                kode = item.alat.kodeAlat
                hitung_alat[kode] = hitung_alat.get(kode, 0) + 1
        # Kembalikan semua hasil hitungan.
        return {
            "alat": hitung_alat,
            "mahasiswa": hitung_mhs,
            "selesai": sum(t.status == StatusTransaksi.SELESAI for t in self.data.values()),
            "aktif": sum(t.isAktif() for t in self.data.values()),
        }
