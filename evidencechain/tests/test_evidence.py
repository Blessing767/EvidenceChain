"""
Automated tests for the EvidenceChain evidence service.
"""

import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from evidencechain.identity import IdentityStore
from evidencechain.storage import BlockchainStorage
from evidencechain.evidence import EvidenceService


class TestEvidenceService(unittest.TestCase):

    def setUp(self):

        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        self.password_a = "TestPasswordA2026!"
        self.password_b = "TestPasswordB2026!"

        self.identities = IdentityStore(
            self.root / "identities"
        )

        self.identities.create_identity(
            "investigator_a",
            self.password_a
        )

        self.identities.create_identity(
            "investigator_b",
            self.password_b
        )

        self.storage = BlockchainStorage(
            self.root / "ledger.json"
        )

        self.blockchain = self.storage.load(
            self.identities.authorized_public_keys()
        )

        self.service = EvidenceService(
            self.blockchain,
            self.storage,
            self.identities
        )

        self.original = b"Original forensic evidence"
        self.modified = b"Modified forensic evidence"

    def register_sample(self):

        return self.service.register_evidence(
            "EV-001",
            "network_log.txt",
            self.original,
            "investigator_a",
            self.password_a
        )

    def test_register_evidence(self):

        self.register_sample()

        records = self.service.list_evidence()

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["evidence_id"], "EV-001")
        self.assertEqual(records[0]["custodian"], "investigator_a")
        self.assertEqual(len(self.blockchain.chain), 2)
        self.assertTrue(self.blockchain.is_chain_valid())

    def test_verify_original_evidence(self):

        self.register_sample()

        result = self.service.verify_evidence(
            "EV-001",
            self.original
        )

        self.assertTrue(result["verified"])

    def test_detect_modified_evidence(self):

        self.register_sample()

        result = self.service.verify_evidence(
            "EV-001",
            self.modified
        )

        self.assertFalse(result["verified"])

    def test_duplicate_registration(self):

        self.register_sample()

        with self.assertRaises(ValueError):

            self.register_sample()

        self.assertEqual(len(self.blockchain.chain), 2)

    def test_authorized_custody_transfer(self):

        self.register_sample()

        self.service.transfer_custody(
            "EV-001",
            "investigator_a",
            self.password_a,
            "investigator_b"
        )

        records = self.service.list_evidence()

        self.assertEqual(
            records[0]["custodian"],
            "investigator_b"
        )

        self.assertEqual(len(self.blockchain.chain), 3)
        self.assertTrue(self.blockchain.is_chain_valid())

    def test_unauthorized_custody_transfer(self):

        self.register_sample()

        with self.assertRaises(ValueError):

            self.service.transfer_custody(
                "EV-001",
                "investigator_b",
                self.password_b,
                "investigator_a"
            )

        self.assertEqual(len(self.blockchain.chain), 2)

    def test_evidence_history(self):

        self.register_sample()

        self.service.transfer_custody(
            "EV-001",
            "investigator_a",
            self.password_a,
            "investigator_b"
        )

        history = self.service.get_history("EV-001")

        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["action"], "REGISTER")
        self.assertEqual(history[1]["action"], "TRANSFER")
        self.assertEqual(
            history[1]["recipient"],
            "investigator_b"
        )

    def test_persistent_storage(self):

        self.register_sample()

        self.assertTrue(self.storage.file_path.exists())

        restored = self.storage.load(
            self.identities.authorized_public_keys()
        )

        self.assertTrue(restored.is_chain_valid())

        self.assertEqual(
            restored.to_dict(),
            self.blockchain.to_dict()
        )

    def test_incorrect_password(self):

        with self.assertRaises(ValueError):

            self.service.register_evidence(
                "EV-001",
                "network_log.txt",
                self.original,
                "investigator_a",
                "IncorrectPassword"
            )

        self.assertEqual(len(self.blockchain.chain), 1)


if __name__ == "__main__":
    unittest.main()
