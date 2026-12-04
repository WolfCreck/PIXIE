"""Run the PIXIE server: python run.py

Opens the UI in your browser and clears port blockers automatically.
"""
import os
import socket
import sys
import threading
import time
import webbrowser

import uvicorn

from pixie import config

PORT = int(os.getenv("PIXIE_PORT", "8000"))
URL = f"http://127.0.0.1:{PORT}"


def _port_in_use() -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def _clear_port() -> None:
    """Terminate whatever process is squatting on our port."""
    if not _port_in_use():
        return
    try:
        import psutil
    except ImportError:
        print(f"⚠️ Port {PORT} is busy. Install psutil (pip install psutil) "
              f"for auto-clearing, or kill the blocker manually.")
        return
    victims = set()
    for conn in psutil.net_connections(kind="tcp"):
        if conn.laddr and conn.laddr.port == PORT and conn.status == psutil.CONN_LISTEN:
            victims.add(conn.pid)
    for pid in victims:
        if pid <= 0 or pid == os.getpid():
            continue
        try:
            proc = psutil.Process(pid)
            print(f"🧹 Port {PORT} was held by {proc.name()} (pid {pid}) — shutting it down…")
            proc.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied) as exc:
            print(f"⚠️ Could not stop pid {pid}: {exc}")
    deadline = time.time() + 5
    while _port_in_use() and time.time() < deadline:
        time.sleep(0.2)
    if _port_in_use():
        for pid in victims:
            try:
                psutil.Process(pid).kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        time.sleep(0.5)
    if _port_in_use():
        print(f"❌ Port {PORT} is still busy and I could not clear it. "
              f"Set PIXIE_PORT in .env or a different value and retry.")
        sys.exit(1)
    print(f"✅ Port {PORT} is free.")


def _open_browser() -> None:
    time.sleep(1.0)
    webbrowser.open(URL)


if __name__ == "__main__":
    _clear_port()
    threading.Thread(target=_open_browser, daemon=True).start()
    print(f"🧚 PIXIE waking up at {URL}")
    uvicorn.run("pixie.main:app", host="127.0.0.1", port=PORT)
