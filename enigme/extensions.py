import socket
from pathlib import Path

import qrcode


def get_local_ip() -> str:
    """Récupère l'adresse IP locale de la machine sur le réseau Wi-Fi."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def generate_qr(url: str, qr_path: Path | str) -> None:
    """Génère le QR Code pointant vers l'URL locale de la partie."""
    target = Path(qr_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    img = qrcode.make(url)
    img.save(target)
