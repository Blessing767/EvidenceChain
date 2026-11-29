"""
Automated tests for EvidenceChain cryptographic security.
"""

import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from Crypto.PublicKey import RSA

from evidencechain.security import (
    hash_bytes,
    hash_file,
    generate_key_pair,
    sign_record,
    verify_signature,
    get_key_fingerprint
)


class TestSecurity(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.a = generate_key_pair()
        cls.b = generate_key_pair()

        cls.record = {
            "evidence_id": "EV-001",
            "action": "REGISTER",
            "filename": "network_log.txt"
        }

    def test_hash_length(self):

        self.assertEqual(
            len(hash_bytes(b"evidence")), 64
        )

    def test_hash_consistency(self):

        self.assertEqual(
            hash_bytes(b"evidence"),
            hash_bytes(b"evidence")
        )

    def test_hash_avalanche(self):

        self.assertNotEqual(
            hash_bytes(b"evidence"),
            hash_bytes(b"Evidence")
        )

    def test_file_integrity(self):

        with TemporaryDirectory() as directory:

            path = Path(directory) / "evidence.txt"

            path.write_bytes(b"Original evidence")

            original_hash = hash_file(path)

            path.write_bytes(b"Modified evidence")

            self.assertNotEqual(
                original_hash,
                hash_file(path)
            )

    def test_rsa_key_size(self):

        key = RSA.import_key(self.a["public_key"])

        self.assertEqual(key.size_in_bits(), 2048)

    def test_valid_signature(self):

        signature = sign_record(
            self.record,
            self.a["private_key"]
        )

        self.assertTrue(
            verify_signature(
                self.record,
                signature,
                self.a["public_key"]
            )
        )

    def test_wrong_public_key(self):

        signature = sign_record(
            self.record,
            self.a["private_key"]
        )

        self.assertFalse(
            verify_signature(
                self.record,
                signature,
                self.b["public_key"]
            )
        )

    def test_modified_record(self):

        signature = sign_record(
            self.record,
            self.a["private_key"]
        )

        modified = dict(self.record)
        modified["filename"] = "modified.txt"

        self.assertFalse(
            verify_signature(
                modified,
                signature,
                self.a["public_key"]
            )
        )

    def test_invalid_signature(self):

        self.assertFalse(
            verify_signature(
                self.record,
                "invalid-signature",
                self.a["public_key"]
            )
        )

    def test_unique_fingerprints(self):

        self.assertNotEqual(
            get_key_fingerprint(self.a["public_key"]),
            get_key_fingerprint(self.b["public_key"])
        )


if __name__ == "__main__":
    unittest.main()