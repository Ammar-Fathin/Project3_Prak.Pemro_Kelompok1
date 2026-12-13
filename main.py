# sys dipakai untuk mengatur tampilan teks di terminal.
import sys

from APP import menu_app
from APP import tampilan
from APP.database import DatabaseError, siapkan_database


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # try: coba jalankan; jika ada error, ditangani di bagian except.
    try:
        # 1) Buat database dan tabel jika belum ada.
        siapkan_database()
        # 2) Buat objek aplikasi, lalu tampilkan menu.
        menu_app.MenuApp().jalankan()
    # Jika user menekan Ctrl+C / Ctrl+Z, program berhenti dengan rapi.
    except (KeyboardInterrupt, EOFError):
        print()
        tampilan.info("Program dihentikan.")
    # Jika MySQL bermasalah, tampilkan pesan.
    except DatabaseError as e:
        tampilan.gagal(f"Tidak bisa terhubung ke MySQL: {e}")
        tampilan.info("Periksa layanan MySQL dan file .env.")


if __name__ == "__main__":
    main()
