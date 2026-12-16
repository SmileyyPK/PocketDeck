"""Per-installation CA and short-lived public certificate download."""

import ipaddress
import secrets
import tempfile
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization as ser
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

from . import transport


def write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        file.write(data)
    Path(file.name).replace(path)


def key_bytes(key):
    return key.private_bytes(
        ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption()
    )


def issue(key, signer, issuer=None, ip=None):
    root = issuer is None
    now = datetime.now(timezone.utc)
    name = x509.Name(
        [
            x509.NameAttribute(
                NameOID.COMMON_NAME, "PocketDeck Local CA" if root else str(ip)
            )
        ]
    )
    build = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name if root else issuer.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=10))
        .not_valid_after(now + timedelta(days=3650 if root else 90))
        .add_extension(x509.BasicConstraints(root, 0 if root else None), True)
        .add_extension(
            x509.KeyUsage(
                not root, False, False, False, False, root, root, False, False
            ),
            True,
        )
        .add_extension(
            x509.SubjectKeyIdentifier.from_public_key(key.public_key()), False
        )
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(signer.public_key()),
            False,
        )
    )
    if not root:
        build = build.add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ip)]), False
        ).add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), False)
    return build.sign(signer, hashes.SHA256())


def prepare(folder, address):
    ip = ipaddress.IPv4Address(address)
    directory = folder / "auto-tls"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    identity = directory / "authority.pem"
    if identity.exists():
        data = identity.read_bytes()
        signer = ser.load_pem_private_key(data, None)
        ca = x509.load_pem_x509_certificate(data)
        if signer.public_key() != ca.public_key():
            raise ValueError("Invalid CA")
    else:
        signer = ec.generate_private_key(ec.SECP256R1())
        ca = issue(signer, signer)
        write(identity, key_bytes(signer) + ca.public_bytes(ser.Encoding.PEM))
    if ca.not_valid_after_utc <= datetime.now(timezone.utc) + timedelta(days=90):
        raise ValueError("Replace expired authority")
    # Keep the leaf and its key together so renewal is atomic.
    bundle = directory / "server.pem"
    renew = True
    if bundle.exists():
        leaf = x509.load_pem_x509_certificate(bundle.read_bytes())
        names = leaf.extensions.get_extension_for_class(
            x509.SubjectAlternativeName
        ).value
        renew = (
            ip not in names.get_values_for_type(x509.IPAddress)
            or leaf.not_valid_after_utc
            < datetime.now(timezone.utc) + timedelta(days=21)
            or leaf.extensions.get_extension_for_class(
                x509.AuthorityKeyIdentifier
            ).value.key_identifier
            != ca.extensions.get_extension_for_class(
                x509.SubjectKeyIdentifier
            ).value.digest
        )
    if renew:
        key = ec.generate_private_key(ec.SECP256R1())
        leaf = issue(key, signer, ca, ip)
        write(bundle, leaf.public_bytes(ser.Encoding.PEM) + key_bytes(key))
    return transport.context(bundle, bundle), ca


def download(address, ca):
    path = "/" + secrets.token_urlsafe(18) + "/PocketDeck.cer"
    public = ca.public_bytes(ser.Encoding.DER)

    class Certificate(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path != path or self.headers.get("Host") != host:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type", "application/x-x509-ca-cert")
            self.send_header("Content-Length", str(len(public)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(public)

    server = ThreadingHTTPServer((address, 0), Certificate)
    host = "%s:%d" % server.server_address
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def close():
        server.shutdown()
        server.server_close()

    timer = threading.Timer(300, close)
    timer.daemon = True
    timer.start()
    return dict(
        link="http://" + host + path,
        fingerprint=ca.fingerprint(hashes.SHA256()).hex(":").upper(),
    )


def enable(folder, address):
    _, ca = prepare(folder, address)
    result = download(address, ca)
    write(folder / "transport.json", b'{"automatic":true}')
    return result
