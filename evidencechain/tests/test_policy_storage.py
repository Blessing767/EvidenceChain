"""
Automated tests for authorization, custody rules,
persistent storage and investigator identities.
"""

import unittest
import json
import os

from pathlib import Path
from tempfile import TemporaryDirectory

from evidencechain.policy import EvidenceBlockchain
from evidencechain.storage import BlockchainStorage
from evidencechain.identity import IdentityStore

from evidencechain.security import (
    generate_key_pair,
    get_key_fingerprint,
    hash_bytes,
    sign_record
)


class TestPolicyStorage(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.a = generate_key_pair()
        cls.b = generate_key_pair()
        cls.outsider = generate_key_pair()

        cls.a_id = get_key_fingerprint(
            cls.a["public_key"]
        )

        cls.b_id = get_key_fingerprint(
            cls.b["public_key"]
        )

        cls.keys = [
            cls.a["public_key"],
            cls.b["public_key"]
        ]

    def setUp(self):

        self.chain = EvidenceBlockchain(self.keys)

        self.record = {
            "evidence_id": "EV-001",
            "action": "REGISTER",
            "filename": "network_log.txt",
            "file_hash": hash_bytes(b"Sample evidence"),
            "actor": self.a_id
        }

    def signed(self, record, identity):

        return {
            "record": record,
            "signature": sign_record(
                record,
                identity["private_key"]
            )
        }

    def register_evidence(self):

        self.chain.add_block([
            self.signed(self.record, self.a)
        ])

    def test_authorized_registration(self):

        self.register_evidence()

        self.assertIn(
            "EV-001",
            self.chain.get_evidence_state()
        )

    def test_duplicate_registration(self):

        self.register_evidence()

        with self.assertRaises(ValueError):
            self.register_evidence()

    def test_unauthorized_investigator(self):

        record = dict(self.record)

        record["actor"] = get_key_fingerprint(
            self.outsider["public_key"]
        )

        with self.assertRaises(ValueError):

            self.chain.add_block([
                self.signed(record, self.outsider)
            ])

    def test_invalid_signature(self):

        with self.assertRaises(ValueError):

            self.chain.add_block([
                self.signed(self.record, self.b)
            ])

    def test_valid_custody_transfer(self):

        self.register_evidence()

        transfer = {
            "evidence_id": "EV-001",
            "action": "TRANSFER",
            "actor": self.a_id,
            "recipient": self.b_id
        }

        self.chain.add_block([
            self.signed(transfer, self.a)
        ])

        self.assertEqual(
            self.chain.get_evidence_state()[
                "EV-001"
            ]["custodian"],
            self.b_id
        )

    def test_unauthorized_custody_transfer(self):

        self.register_evidence()

        transfer = {
            "evidence_id": "EV-001",
            "action": "TRANSFER",
            "actor": self.b_id,
            "recipient": self.a_id
        }

        with self.assertRaises(ValueError):

            self.chain.add_block([
                self.signed(transfer, self.b)
            ])

    def test_nonexistent_evidence_transfer(self):

        transfer = {
            "evidence_id": "EV-999",
            "action": "TRANSFER",
            "actor": self.a_id,
            "recipient": self.b_id
        }

        with self.assertRaises(ValueError):

            self.chain.add_block([
                self.signed(transfer, self.a)
            ])

    def test_invalid_file_hash(self):

        record = dict(self.record)
        record["file_hash"] = "invalid-hash"

        with self.assertRaises(ValueError):

            self.chain.add_block([
                self.signed(record, self.a)
            ])

    def test_historical_signature_tampering(self):

        self.register_evidence()

        block = self.chain.chain[1]

        block.records[0]["record"][
            "filename"
        ] = "tampered.txt"

        block.hash = block.calculate_hash()
        block.mine(self.chain.DIFFICULTY)

        self.assertFalse(self.chain.is_chain_valid())

    def test_storage_recovery(self):

        self.register_evidence()

        with TemporaryDirectory() as directory:

            storage = BlockchainStorage(
                Path(directory) / "ledger.json"
            )

            storage.save(self.chain)

            restored = storage.load(self.keys)

            self.assertEqual(
                restored.to_dict(),
                self.chain.to_dict()
            )

    def test_tampered_storage_rejected(self):

        self.register_evidence()

        with TemporaryDirectory() as directory:

            path = Path(directory) / "ledger.json"

            storage = BlockchainStorage(path)

            storage.save(self.chain)

            data = json.loads(path.read_text())

            data["chain"][1]["records"][0][
                "record"
            ]["filename"] = "tampered.txt"

            path.write_text(json.dumps(data))

            with self.assertRaises(ValueError):
                storage.load(self.keys)

    def test_invalid_chain_save_rejected(self):

        self.register_evidence()

        self.chain.chain[1].records[0][
            "record"
        ]["filename"] = "modified.txt"

        with TemporaryDirectory() as directory:

            storage = BlockchainStorage(
                Path(directory) / "ledger.json"
            )

            with self.assertRaises(ValueError):
                storage.save(self.chain)


class TestIdentity(unittest.TestCase):

    def test_persistent_encrypted_identity(self):

        with TemporaryDirectory() as directory:

            store = IdentityStore(directory)

            password = "TemporaryTestPassword2026!"

            original = store.create_identity(
                "investigator_a", password
            )

            reopened = IdentityStore(directory)

            recovered = reopened.get_identity(
                "investigator_a"
            )

            self.assertEqual(
                original["fingerprint"],
                recovered["fingerprint"]
            )

            key_path = (
                Path(directory) / "investigator_a.pem"
            )

            self.assertIn(
                b"ENCRYPTED PRIVATE KEY",
                key_path.read_bytes()
            )
            if os.name == "posix":
                 self.assertEqual(
                    key_path.stat().st_mode & 0o777,
                     0o600
            )

            with self.assertRaises(ValueError):

                reopened.unlock_identity(
                    "investigator_a",
                    "incorrect-password"
                )

            private_key = reopened.unlock_identity(
                "investigator_a", password
            )

            self.assertTrue(private_key)

            with self.assertRaises(ValueError):

                reopened.create_identity(
                    "investigator_a", password
                )


if __name__ == "__main__":
    unittest.main()