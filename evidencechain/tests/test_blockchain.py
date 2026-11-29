"""
Automated tests for the EvidenceChain blockchain engine.
"""

import unittest

from evidencechain.blockchain import Blockchain


class TestBlockchain(unittest.TestCase):

    def setUp(self):
        self.chain = Blockchain()

        self.record = {
            "evidence_id": "EV-001",
            "action": "REGISTER",
            "filename": "network_log.txt"
        }

    def test_genesis_block(self):

        self.assertEqual(len(self.chain.chain), 1)
        self.assertEqual(self.chain.latest_block.index, 0)
        self.assertEqual(
            self.chain.latest_block.previous_hash,
            "0" * 64
        )
        self.assertTrue(self.chain.is_chain_valid())

    def test_add_block(self):

        block = self.chain.add_block([self.record])

        self.assertEqual(block.index, 1)
        self.assertEqual(len(self.chain.chain), 2)
        self.assertEqual(block.records[0], self.record)

    def test_sha256_hash(self):

        block = self.chain.add_block([self.record])

        self.assertEqual(len(block.hash), 64)
        self.assertEqual(
            block.hash,
            block.calculate_hash()
        )

    def test_proof_of_work(self):

        block = self.chain.add_block([self.record])

        self.assertTrue(
            block.hash.startswith(
                "0" * self.chain.DIFFICULTY
            )
        )

    def test_previous_hash_link(self):

        block = self.chain.add_block([self.record])

        self.assertEqual(
            block.previous_hash,
            self.chain.chain[0].hash
        )

    def test_valid_chain(self):

        self.chain.add_block([self.record])

        self.assertTrue(self.chain.is_chain_valid())

    def test_record_tampering(self):

        self.chain.add_block([self.record])

        self.chain.chain[1].records[0][
            "filename"
        ] = "tampered.txt"

        self.assertFalse(self.chain.is_chain_valid())

    def test_previous_hash_tampering(self):

        self.chain.add_block([self.record])

        self.chain.chain[1].previous_hash = "0" * 64

        self.assertFalse(self.chain.is_chain_valid())

    def test_empty_block_rejected(self):

        with self.assertRaises(ValueError):
            self.chain.add_block([])

    def test_invalid_record_type(self):

        with self.assertRaises(ValueError):
            self.chain.add_block(["invalid record"])


if __name__ == "__main__":
    unittest.main()