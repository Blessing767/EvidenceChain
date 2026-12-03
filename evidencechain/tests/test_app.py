"""
Automated Flask application tests for EvidenceChain.
"""

import io
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from evidencechain.app import create_app
from evidencechain.identity import IdentityStore


class TestEvidenceChainApp(unittest.TestCase):

    def setUp(self):

        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        self.password_a = "TestPasswordA2026!"
        self.password_b = "TestPasswordB2026!"

        identities = IdentityStore(
            self.root / "identities"
        )

        identities.create_identity(
            "investigator_a",
            self.password_a
        )

        identities.create_identity(
            "investigator_b",
            self.password_b
        )

        self.app = create_app(self.root)
        self.app.config["TESTING"] = True

        self.client = self.app.test_client()

        response = self.client.get("/api/session")

        self.csrf = response.get_json()["csrf_token"]

        self.original = b"Original forensic evidence"
        self.modified = b"Modified forensic evidence"

    def post_json(self, endpoint, data):

        return self.client.post(
            endpoint,
            json=data,
            headers={
                "X-CSRF-Token": self.csrf
            }
        )

    def login(self):

        response = self.post_json(
            "/api/login",
            {
                "username": "investigator_a",
                "password": self.password_a
            }
        )

        self.assertEqual(response.status_code, 200)

        self.csrf = response.get_json()["csrf_token"]

        return response

    def register_sample(self):

        response = self.client.post(
            "/api/evidence/register",
            data={
                "evidence_id": "EV-001",
                "password": self.password_a,
                "file": (
                    io.BytesIO(self.original),
                    "network_log.txt"
                )
            },
            headers={
                "X-CSRF-Token": self.csrf
            },
            content_type="multipart/form-data"
        )

        self.assertEqual(response.status_code, 201)

        return response

    def verify_sample(self, content):

        return self.client.post(
            "/api/evidence/verify",
            data={
                "evidence_id": "EV-001",
                "file": (
                    io.BytesIO(content),
                    "network_log.txt"
                )
            },
            headers={
                "X-CSRF-Token": self.csrf
            },
            content_type="multipart/form-data"
        )

    def transfer_sample(self):

        return self.post_json(
            "/api/evidence/transfer",
            {
                "evidence_id": "EV-001",
                "recipient": "investigator_b",
                "password": self.password_a
            }
        )

    def test_unauthenticated_access(self):

        response = self.client.get("/api/dashboard")

        self.assertEqual(response.status_code, 401)

    def test_successful_login(self):

        self.login()

        response = self.client.get("/api/session")

        self.assertTrue(
            response.get_json()["authenticated"]
        )

    def test_incorrect_password(self):

        response = self.post_json(
            "/api/login",
            {
                "username": "investigator_a",
                "password": "IncorrectPassword"
            }
        )

        self.assertEqual(response.status_code, 401)

    def test_initial_dashboard(self):

        self.login()

        response = self.client.get("/api/dashboard")

        self.assertEqual(response.status_code, 200)

        data = response.get_json()

        self.assertEqual(data["total_evidence"], 0)
        self.assertEqual(data["total_blocks"], 1)
        self.assertEqual(data["total_investigators"], 2)
        self.assertTrue(data["chain_valid"])

    def test_evidence_registration(self):

        self.login()
        self.register_sample()

        data = self.client.get(
            "/api/dashboard"
        ).get_json()

        self.assertEqual(data["total_evidence"], 1)
        self.assertEqual(data["total_blocks"], 2)
        self.assertTrue(data["chain_valid"])

    def test_original_file_verification(self):

        self.login()
        self.register_sample()

        response = self.verify_sample(self.original)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["verified"])

    def test_modified_file_detection(self):

        self.login()
        self.register_sample()

        response = self.verify_sample(self.modified)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["verified"])

    def test_custody_transfer(self):

        self.login()
        self.register_sample()

        response = self.transfer_sample()

        self.assertEqual(response.status_code, 200)

        data = self.client.get(
            "/api/dashboard"
        ).get_json()

        self.assertEqual(data["total_blocks"], 3)

        self.assertEqual(
            data["evidence"][0]["custodian"],
            "investigator_b"
        )

    def test_unauthorized_transfer(self):

        self.login()
        self.register_sample()

        first = self.transfer_sample()

        self.assertEqual(first.status_code, 200)

        second = self.transfer_sample()

        self.assertEqual(second.status_code, 400)

        data = self.client.get(
            "/api/dashboard"
        ).get_json()

        self.assertEqual(data["total_blocks"], 3)

    def test_evidence_history(self):

        self.login()
        self.register_sample()

        self.assertEqual(
            self.transfer_sample().status_code,
            200
        )

        response = self.client.get(
            "/api/evidence/EV-001/history"
        )

        self.assertEqual(response.status_code, 200)

        history = response.get_json()["history"]

        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["action"], "REGISTER")
        self.assertEqual(history[1]["action"], "TRANSFER")

    def test_blockchain_explorer(self):

        self.login()
        self.register_sample()

        response = self.client.get("/api/blockchain")

        self.assertEqual(response.status_code, 200)

        chain = response.get_json()["chain"]

        self.assertEqual(len(chain), 2)

        self.assertEqual(
            chain[1]["previous_hash"],
            chain[0]["hash"]
        )

    def test_csrf_protection(self):

        self.login()

        response = self.client.post(
            "/api/logout"
        )

        self.assertEqual(response.status_code, 403)

    def test_logout(self):

        self.login()

        response = self.post_json("/api/logout", {})

        self.assertEqual(response.status_code, 200)

        response = self.client.get("/api/dashboard")

        self.assertEqual(response.status_code, 401)

    def test_network_status(self):

        self.login()

        response = self.client.get("/api/network")

        self.assertEqual(response.status_code, 200)

        data = response.get_json()

        self.assertEqual(data["length"], 1)
        self.assertTrue(data["valid"])
        self.assertEqual(data["peers"], [])

    def test_peer_registration(self):

        self.login()

        response = self.post_json(
            "/api/network/register",
            {
                "address": "http://127.0.0.1:5002"
            }
        )

        self.assertEqual(response.status_code, 200)

        data = self.client.get(
            "/api/network"
        ).get_json()

        self.assertIn(
            "http://127.0.0.1:5002",
            data["peers"]
        )

    def test_unapproved_peer_rejected(self):

        self.login()

        response = self.post_json(
            "/api/network/register",
            {
                "address": "http://example.com"
            }
        )

        self.assertEqual(response.status_code, 400)

    def test_synchronization_endpoint(self):

        self.login()

        expected = {
            "length": 1,
            "peers": [],
            "replaced": False,
            "valid": True
        }

        with patch(
            "evidencechain.app.NetworkManager.synchronize",
            return_value=expected
        ) as synchronize:

            response = self.post_json(
                "/api/network/synchronize",
                {}
            )

            self.assertEqual(response.status_code, 200)

            self.assertEqual(
                response.get_json(),
                expected
            )

            synchronize.assert_called_once()

    def test_public_peer_chain(self):

        response = self.client.get("/chain")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            len(response.get_json()["chain"]),
            1
        )


if __name__ == "__main__":
    unittest.main()
