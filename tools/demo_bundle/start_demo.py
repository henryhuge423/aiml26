"""Set up and start the standalone Eye Sentinel demo on loopback."""
import argparse
import hashlib
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import urllib.error
import urllib.request
import venv
import webbrowser

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"


def prepare_python():
    environment = ROOT / ".venv"
    python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    requirements = ROOT / "requirements.txt"
    fingerprint = hashlib.sha256(requirements.read_bytes()).hexdigest()
    ready = environment / "eye-sentinel-dependencies.txt"
    if python.is_file() and ready.is_file() and ready.read_text(encoding="ascii").strip() == fingerprint:
        return python
    if not python.is_file():
        venv.EnvBuilder(with_pip=True).create(environment)
    command = [str(python), "-m", "pip", "install"]
    subprocess.run([*command, "pip>=24.2"], cwd=ROOT, check=True)
    subprocess.run([*command, "-r", str(requirements)], cwd=ROOT, check=True)
    ready.write_text(fingerprint + "\n", encoding="ascii")
    return python


def open_when_ready(server, address):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    while server.poll() is None:
        try:
            with opener.open(address + "api/health", timeout=0.5):
                webbrowser.open(address + "capture")
                return
        except (urllib.error.URLError, TimeoutError):
            try:
                server.wait(timeout=0.3)
            except subprocess.TimeoutExpired:
                continue


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="Only start the server.")
    parser.add_argument("--use-current-env", action="store_true",
                        help="Use the current Python environment if all dependencies are already installed.")
    args = parser.parse_args()
    if sys.version_info[:2] not in ((3, 11), (3, 12)):
        parser.exit(1, "Eye Sentinel requires Python 3.11 or 3.12.\n")
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    try:
        with socket.socket() as listener:
            listener.bind((HOST, args.port))
    except OSError:
        parser.exit(1, f"Cannot bind {HOST}:{args.port}. Try another --port.\n")
    environment = os.environ.copy()
    vendor = ROOT / "vendor"
    if vendor.is_dir():
        environment["PYTHONPATH"] = str(vendor)
        environment["PYTHONNOUSERSITE"] = "1"
        environment.pop("PYTHONHOME", None)
    try:
        python = Path(sys.executable) if vendor.is_dir() or args.use_current_env else prepare_python()
    except (subprocess.CalledProcessError, OSError) as error:
        parser.exit(1, f"Dependency setup failed: {error}\nCheck your connection and run the launcher again.\n")
    address = f"http://{HOST}:{args.port}/"
    print(f"Eye Sentinel demo: {address}", flush=True)
    command = [str(python), "-m", "uvicorn", "app.server:app", "--host", HOST, "--port", str(args.port)]
    with subprocess.Popen(command, cwd=ROOT, env=environment) as server:
        if not args.no_browser:
            threading.Thread(target=open_when_ready, args=(server, address), daemon=True).start()
        try:
            return server.wait()
        except KeyboardInterrupt:
            try:
                return server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.terminate()
                return server.wait()


if __name__ == "__main__":
    sys.exit(main())
