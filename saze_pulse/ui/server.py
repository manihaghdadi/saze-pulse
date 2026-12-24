# Copyright (c) 2026 Mani Haghdadi
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: Saze Pulse (نبض سازه) — https://github.com/manihaghdadi/saze-pulse

"""Local HTTPS server for direct phone recording.

The phone browser only exposes the motion sensor on a secure page (HTTPS).
Phones refuse to use an untrusted certificate unless it has a matching
Subject Alternative Name for the address in the URL, so the certificate is
generated on the fly for the LAN address of this PC.  The page served here
posts the finished recording back to ``/upload``; there is no file dialog.
"""

from __future__ import annotations

import datetime as _dt
import ipaddress
import secrets
import os
import shutil
import socket
import ssl
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PySide6.QtCore import QObject, Signal

WEB_DIR = Path(__file__).resolve().parents[1] / "web"
MAX_UPLOAD_BYTES = 60_000_000
DEFAULT_PORT = 8443


def data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    folder = Path(base) / "SazePulse"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def lan_ip() -> str:
    """Best guess of this PC's address on the local network."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("10.255.255.255", 1))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def _make_cert_with_cryptography(cert: Path, key: Path, ip_text: str) -> None:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "saze-pulse")])
    now = _dt.datetime.now(_dt.timezone.utc)
    san = [
        x509.DNSName("localhost"),
        x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
    ]
    try:
        san.append(x509.IPAddress(ipaddress.ip_address(ip_text)))
    except ValueError:
        pass
    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - _dt.timedelta(days=1))
        .not_valid_after(now + _dt.timedelta(days=365))
        .add_extension(x509.SubjectAlternativeName(san), critical=False)
        .sign(private_key, hashes.SHA256())
    )
    cert.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    key.write_bytes(
        private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )


def _make_cert_with_openssl(cert: Path, key: Path, ip_text: str) -> None:
    exe = shutil.which("openssl")
    if not exe:
        raise RuntimeError(
            "ساخت گواهی امن انجام نشد. بستهٔ cryptography را نصب کن "
            "(pip install cryptography) یا openssl را در PATH بگذار."
        )
    san = f"subjectAltName=DNS:localhost,IP:127.0.0.1,IP:{ip_text}"
    subprocess.run(
        [
            exe,
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-keyout",
            str(key),
            "-out",
            str(cert),
            "-days",
            "365",
            "-subj",
            "/CN=saze-pulse",
            "-addext",
            san,
        ],
        check=True,
        capture_output=True,
    )


def ensure_certificate(ip_text: str) -> tuple[Path, Path]:
    """Create (or reuse) a self-signed certificate for ``ip_text``."""
    folder = data_dir()
    cert = folder / "cert.pem"
    key = folder / "key.pem"
    marker = folder / "cert-ip.txt"
    if cert.is_file() and key.is_file() and marker.is_file():
        if marker.read_text(encoding="utf-8").strip() == ip_text:
            return cert, key
    try:
        _make_cert_with_cryptography(cert, key, ip_text)
    except ImportError:
        _make_cert_with_openssl(cert, key, ip_text)
    marker.write_text(ip_text, encoding="utf-8")
    try:
        os.chmod(cert, 0o600)
        os.chmod(key, 0o600)
    except OSError:
        pass
    return cert, key


class _Handler(BaseHTTPRequestHandler):
    server_version = "SazePulse/1.0"

    def log_message(self, *_args) -> None:  # noqa: D401 - keep the console quiet
        return

    def _send(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(body)
        except OSError:
            pass

    def _token_ok(self, owner: "RecordingServer") -> bool:
        from urllib.parse import parse_qs, urlparse

        query = parse_qs(urlparse(self.path).query)
        supplied = (query.get("token") or [""])[0]
        return bool(owner.token) and secrets.compare_digest(supplied, owner.token)

    def do_GET(self) -> None:  # noqa: N802 - http.server API
        owner: RecordingServer = self.server.owner  # type: ignore[attr-defined]
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            if not self._token_ok(owner):
                self._send(403, b"forbidden", "text/plain; charset=utf-8")
                return
            page = WEB_DIR / "index.html"
            if not page.is_file():
                self._send(404, b"page not found", "text/plain; charset=utf-8")
                return
            self._send(200, page.read_bytes(), "text/html; charset=utf-8")
            return
        self._send(404, b"not found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:  # noqa: N802 - http.server API
        owner: RecordingServer = self.server.owner  # type: ignore[attr-defined]
        if self.path.split("?", 1)[0] != "/upload":
            self._send(404, b"not found", "text/plain; charset=utf-8")
            return
        # A token must authorize exactly one upload, including when two clients
        # race to use it. Hold the lock until the upload is stored or rejected.
        if not owner._upload_lock.acquire(blocking=False):
            self._send(409, b"upload already in progress", "text/plain; charset=utf-8")
            return
        try:
            self._do_upload(owner)
        finally:
            owner._upload_lock.release()

    def _do_upload(self, owner: "RecordingServer") -> None:
        if not self._token_ok(owner):
            self._send(403, b"forbidden", "text/plain; charset=utf-8")
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0:
            self._send(400, b"empty upload", "text/plain; charset=utf-8")
            return
        if length > MAX_UPLOAD_BYTES:
            self._send(413, b"recording too large", "text/plain; charset=utf-8")
            return
        # Read in chunks to avoid loading the whole body at once.
        body = bytearray()
        remaining = length
        chunk = 8192
        while remaining > 0:
            to_read = min(chunk, remaining)
            data = self.rfile.read(to_read)
            if not data:
                break
            body.extend(data)
            remaining -= len(data)
            if len(body) > MAX_UPLOAD_BYTES:
                self._send(413, b"recording too large", "text/plain; charset=utf-8")
                return
        if len(body) != length:
            self._send(400, b"incomplete upload", "text/plain; charset=utf-8")
            return
        try:
            target = data_dir() / "pulse-phone.csv"
            target.write_bytes(body)
        except OSError as exc:
            owner.failed.emit(f"ذخیرهٔ ضبط گوشی ممکن نشد: {exc}")
            self._send(500, b"cannot store", "text/plain; charset=utf-8")
            return
        # Invalidate the token after the first successful upload.
        owner.token = ""
        owner.uploaded.emit(str(target))
        self._send(
            200,
            '{"ok":true}'.encode("ascii"),
            "application/json; charset=utf-8",
        )


class RecordingServer(QObject):
    """Serves the recording page over HTTPS and receives the phone upload."""

    uploaded = Signal(str)
    failed = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.host = ""
        self.port = 0
        self.token = ""
        self._upload_lock = threading.Lock()

    @property
    def url(self) -> str:
        if not self._httpd:
            return ""
        if self.token:
            return f"https://{self.host}:{self.port}/?token={self.token}"
        return f"https://{self.host}:{self.port}/"

    def start(self) -> str:
        if self._httpd is not None:
            return self.url
        self.token = secrets.token_urlsafe(24)
        if not (WEB_DIR / "index.html").is_file():
            raise RuntimeError("فایل صفحهٔ ضبط (web/index.html) پیدا نشد.")
        host = lan_ip()
        cert, key = ensure_certificate(host)
        last_error: OSError | None = None
        httpd: ThreadingHTTPServer | None = None
        for port in range(DEFAULT_PORT, DEFAULT_PORT + 20):
            try:
                httpd = ThreadingHTTPServer(("0.0.0.0", port), _Handler)
                break
            except OSError as exc:
                last_error = exc
        if httpd is None:
            raise RuntimeError(f"هیچ پورت آزادی پیدا نشد: {last_error}")
        httpd.daemon_threads = True
        httpd.owner = self  # type: ignore[attr-defined]
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(str(cert), str(key))
        httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
        self._httpd = httpd
        self.host = host
        self.port = int(httpd.server_address[1])
        self._thread = threading.Thread(
            target=httpd.serve_forever, name="saze-pulse-server", daemon=True
        )
        self._thread.start()
        return self.url

    def stop(self) -> None:
        httpd, self._httpd = self._httpd, None
        if httpd is not None:
            try:
                httpd.shutdown()
                httpd.server_close()
            except Exception:
                pass
        self._thread = None
        self.host = ""
        self.port = 0
        self.token = ""
