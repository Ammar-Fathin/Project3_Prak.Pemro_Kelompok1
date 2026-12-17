import sys

from APP import menu_app
from APP import tampilan
from APP.database import DatabaseError, siapkan_database


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        siapkan_database()
        menu_app.MenuApp().jalankan()
    except (KeyboardInterrupt, EOFError):
        print()
        tampilan.info("Program dihentikan.")
    except DatabaseError as e:
        tampilan.gagal(f"Tidak bisa terhubung ke MySQL: {e}")
        tampilan.info("Periksa layanan MySQL dan file .env.")


if __name__ == "__main__":
    main()
