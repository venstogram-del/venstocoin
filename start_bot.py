from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import uvicorn
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent


def _drain_stream(stream) -> None:
    try:
        for _ in stream:
            pass
    except Exception:
        pass


def start_ngrok_if_configured(port: int = 8000) -> tuple[subprocess.Popen | None, str | None]:
    ngrok_bin = shutil.which("ngrok")
    if not ngrok_bin:
        return None, None

    proc = subprocess.Popen(
        [ngrok_bin, "http", str(port)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.time() + 4.5
    while time.time() < deadline:
        if proc.poll() is not None:
            return None, None
        try:
            with urllib.request.urlopen("http://127.0.0.1:4040/api/tunnels", timeout=1.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                for tunnel in data.get("tunnels", []):
                    pub = tunnel.get("public_url", "")
                    if pub.startswith("https://"):
                        return proc, pub
        except Exception:
            time.sleep(0.35)
    proc.terminate()
    return None, None


def start_localhost_run_tunnel(port: int = 8000) -> tuple[subprocess.Popen | None, str | None]:
    ssh_bin = shutil.which("ssh")
    if not ssh_bin:
        return None, None

    proc = subprocess.Popen(
        [
            ssh_bin,
            "-T",
            "-o",
            "StrictHostKeyChecking=accept-new",
            "-o",
            "ServerAliveInterval=30",
            "-R",
            f"80:127.0.0.1:{port}",
            "nokey@localhost.run",
            "--",
            "--output",
            "json",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    deadline = time.time() + 15.0
    public_url: str | None = None
    while time.time() < deadline and proc.stdout is not None:
        if proc.poll() is not None:
            break
        line = proc.stdout.readline()
        if not line:
            continue
        line = line.strip()
        if line.startswith("{"):
            try:
                event = json.loads(line)
                if event.get("type") == "run.localhost.tunnel.registered":
                    address = (event.get("data") or {}).get("address")
                    if address:
                        public_url = f"https://{address}"
                        break
            except json.JSONDecodeError:
                pass

    if public_url and proc.stdout is not None:
        threading.Thread(target=_drain_stream, args=(proc.stdout,), daemon=True).start()
        return proc, public_url

    proc.terminate()
    return None, None


def start_serveo_tunnel(port: int = 8000) -> tuple[subprocess.Popen | None, str | None]:
    ssh_bin = shutil.which("ssh")
    if not ssh_bin:
        return None, None

    proc = subprocess.Popen(
        [
            ssh_bin,
            "-T",
            "-o",
            "StrictHostKeyChecking=accept-new",
            "-o",
            "ServerAliveInterval=30",
            "-o",
            "ServerAliveCountMax=3",
            "-R",
            f"80:127.0.0.1:{port}",
            "serveo.net",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    deadline = time.time() + 12.0
    public_url: str | None = None
    while time.time() < deadline and proc.stdout is not None:
        if proc.poll() is not None:
            break
        line = proc.stdout.readline()
        if not line:
            continue
        m = re.search(r"https://[a-zA-Z0-9.-]+", line)
        if m:
            public_url = m.group(0).rstrip("/")
            break

    if public_url and proc.stdout is not None:
        threading.Thread(target=_drain_stream, args=(proc.stdout,), daemon=True).start()
        return proc, public_url

    proc.terminate()
    return None, None


def resolve_public_tunnel(port: int = 8000) -> tuple[subprocess.Popen | None, str | None]:
    current_url = os.environ.get("WEBAPP_URL", "").strip()
    if current_url and "your-app.onrender.com" not in current_url and current_url.startswith("https://"):
        return None, current_url

    print("[Venstocoin] Поднимаю HTTPS-туннель для Telegram Mini App...", flush=True)
    proc, url = start_ngrok_if_configured(port)
    if url:
        return proc, url

    proc, url = start_serveo_tunnel(port)
    if url:
        return proc, url

    proc, url = start_localhost_run_tunnel(port)
    if url:
        return proc, url

    return None, None


def _is_url_alive(url: str) -> bool:
    try:
        req = urllib.request.Request(
            f"{url.rstrip('/')}/health",
            headers={"User-Agent": "VenstocoinWatchdog/1.0"},
        )
        with urllib.request.urlopen(req, timeout=6.0) as resp:
            return resp.status == 200
    except Exception:
        return False


def _tunnel_watchdog(
    port: int,
    state: dict,
    stop_event: threading.Event,
) -> None:
    from app.config import get_settings

    # Give uvicorn a moment to bind port 8000 first
    if stop_event.wait(5.0):
        return

    while not stop_event.is_set():
        proc = state.get("proc")
        url = state.get("url")
        need_restart = False
        if not url or (proc is not None and proc.poll() is not None):
            need_restart = True
        elif not _is_url_alive(url):
            need_restart = True

        if need_restart:
            if proc is not None and proc.poll() is None:
                try:
                    proc.terminate()
                except Exception:
                    pass
            os.environ["WEBAPP_URL"] = "https://your-app.onrender.com"
            new_proc, new_url = resolve_public_tunnel(port)
            if new_url:
                state["proc"] = new_proc
                state["url"] = new_url
                os.environ["WEBAPP_URL"] = new_url
                get_settings.cache_clear()
                print(f"[Venstocoin] Туннель переподключён: {new_url}", flush=True)
        stop_event.wait(30.0)


def main() -> int:
    os.chdir(BASE_DIR)
    load_dotenv(BASE_DIR / ".env")

    if not os.environ.get("BOT_TOKEN"):
        print("[ОШИБКА] Не найден BOT_TOKEN в файле .env", flush=True)
        return 1

    os.environ["BOT_MODE"] = "polling"
    tunnel_proc, public_url = resolve_public_tunnel(8000)

    if public_url:
        os.environ["WEBAPP_URL"] = public_url
        print(f"[Venstocoin] HTTPS Web App URL: {public_url}", flush=True)
        print(f"[Venstocoin] Админ-панель (APP): {public_url}/?tab=admin", flush=True)
    else:
        print("[Venstocoin] Не удалось поднять HTTPS-туннель; бот отвечает на /start локально.", flush=True)

    print("[Venstocoin] Бот активирован! Нажмите /start в Telegram.", flush=True)
    print("[Venstocoin] Для остановки закройте это окно или нажмите Ctrl+C.\n", flush=True)

    tunnel_state = {"proc": tunnel_proc, "url": public_url}
    stop_event = threading.Event()
    watchdog = threading.Thread(
        target=_tunnel_watchdog,
        args=(8000, tunnel_state, stop_event),
        daemon=True,
    )
    if tunnel_proc is not None or not public_url:
        watchdog.start()

    try:
        uvicorn.run("app.main:app", host="0.0.0.0", port=8000, log_level="info")
        return 0
    except KeyboardInterrupt:
        return 0
    finally:
        stop_event.set()
        proc = tunnel_state.get("proc")
        if proc is not None and proc.poll() is None:
            proc.terminate()


if __name__ == "__main__":
    raise SystemExit(main())
