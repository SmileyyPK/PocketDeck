import hashlib
import ssl
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from cryptography import x509

from pocketdeck import transport
from pocketdeck.__main__ import serve
from pocketdeck.core import Deck


class AutomaticTLS(unittest.TestCase):
    def test_setup_and_renew(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            deck = Deck(folder / "profiles.json")
            op = dict(op="autoTls")
            with self.assertRaises(PermissionError):
                deck.request(deck.admin, op)
            self.assertEqual(
                deck.request(deck.admin, op, True)["error"], "noTlsAddress"
            )
            deck.auto_address = "127.0.0.1"
            result = deck.request(deck.admin, op, True)
            with urlopen(result["link"], timeout=4) as response:
                public = response.read()
            self.assertEqual(
                hashlib.sha256(public).digest().hex(":").upper(), result["fingerprint"]
            )
            ca = x509.load_der_x509_certificate(public)
            client = ssl.create_default_context(cadata=public)
            ctx, host = transport.load(folder, address=deck.auto_address)
            self.assertFalse(host)
            remote = serve(deck.auto_address, deck, False, ctx)
            try:
                with urlopen(
                    "https://" + remote.host, context=client, timeout=4
                ) as response:
                    self.assertEqual(response.status, 200)
            finally:
                remote.shutdown()
                remote.server_close()
            bundle = folder / "auto-tls/server.pem"
            first = bundle.read_bytes()
            transport.load(folder, address=deck.auto_address)
            self.assertEqual(first, bundle.read_bytes())
            transport.load(folder, address="192.168.1.2")
            self.assertNotEqual(first, bundle.read_bytes())
            x509.load_pem_x509_certificate(
                bundle.read_bytes()
            ).verify_directly_issued_by(ca)
