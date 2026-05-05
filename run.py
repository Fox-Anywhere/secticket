import sys
import os
import shutil
import threading
import time
import webbrowser

# ------------------------------------------------------------------
# Path resolution — frozen (PyInstaller) vs development
# ------------------------------------------------------------------
IS_FROZEN = getattr(sys, 'frozen', False)
BASE_DIR  = sys._MEIPASS if IS_FROZEN else os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------
# AppData paths — DB and uploads always outside the exe
# ------------------------------------------------------------------
APPDATA    = os.environ.get('APPDATA') or os.path.expanduser('~')
DATA_DIR   = os.path.join(APPDATA, 'SecTicket')
DB_PATH    = os.path.join(DATA_DIR, 'secticket.db')
UPLOAD_DIR = os.path.join(DATA_DIR, 'uploads')

os.makedirs(DATA_DIR,   exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ------------------------------------------------------------------
# First-run migration — copy DB (and uploads) from next to the exe
# ------------------------------------------------------------------
if IS_FROZEN and not os.path.exists(DB_PATH):
    exe_dir    = os.path.dirname(sys.executable)
    legacy_db  = os.path.join(exe_dir, 'secticket.db')
    legacy_upl = os.path.join(exe_dir, 'uploads')
    if os.path.exists(legacy_db):
        shutil.copy2(legacy_db, DB_PATH)
    if os.path.exists(legacy_upl):
        shutil.copytree(legacy_upl, UPLOAD_DIR, dirs_exist_ok=True)

# ------------------------------------------------------------------
# Flask app
# ------------------------------------------------------------------
from app import create_app

flask_app = create_app(
    db_path=DB_PATH,
    upload_folder=UPLOAD_DIR,
    base_dir=BASE_DIR,
)

PORT = 5000


def _run_flask():
    flask_app.run(
        host='127.0.0.1',
        port=PORT,
        debug=False,
        use_reloader=False,
    )


def _open_browser():
    time.sleep(1.2)
    webbrowser.open(f'http://127.0.0.1:{PORT}')


# ------------------------------------------------------------------
# Auto-update — runs in background, never blocks startup
# ------------------------------------------------------------------
def _update_thread():
    try:
        from updater import check_update, download_and_apply
        new_ver, url = check_update()
        if not new_ver or not url:
            return

        from version import __version__
        import ctypes
        MB_YESNO          = 0x00000004
        MB_ICONINFORMATION = 0x00000040
        IDYES             = 6

        msg = (
            f'SecTicket {new_ver} è disponibile.\n'
            f'Versione installata: {__version__}\n\n'
            'Vuoi scaricare e installare l\'aggiornamento ora?\n'
            'L\'app si riavvierà automaticamente.'
        )
        result = ctypes.windll.user32.MessageBoxW(
            0, msg, 'Aggiornamento disponibile',
            MB_YESNO | MB_ICONINFORMATION,
        )
        if result == IDYES:
            download_and_apply(url)
        # if no or download_and_apply fails, app continues normally
    except Exception:
        pass


# ------------------------------------------------------------------
# Entry point
# ------------------------------------------------------------------
if __name__ == '__main__':
    # Flask thread is non-daemon — keeps the process alive
    flask_thread = threading.Thread(target=_run_flask, daemon=False)
    flask_thread.start()

    # Open browser after Flask has had time to start
    threading.Thread(target=_open_browser, daemon=True).start()

    # Check for updates in background (only in frozen builds)
    if IS_FROZEN:
        threading.Thread(target=_update_thread, daemon=True).start()
