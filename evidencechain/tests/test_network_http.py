"""
EvidenceChain Live HTTP Integration Test

Demonstrates communication, blockchain synchronization
and persistent storage between two local HTTP nodes.
"""

import unittest
import requests

from threading import Thread
from tempfile import TemporaryDirectory
from pathlib import Path

from flask import Flask, jsonify
from werkzeug.serving import make_server

from evidencechain.policy import EvidenceBlockchain
from evidencechain.network import NetworkManager
from evidencechain.storage import BlockchainStorage

from evidencechain.security import (
    generate_key_pair,
    get_key_fingerprint,
    hash_bytes,
    sign_record
)


def create_node_app(name, blockchain):

    app = Flask(name)

    @app.route("/chain", methods=["GET"])
    def get_chain():

        return jsonify(blockchain.to_dict())

    return app


class LocalNodeServer:

    def __init__(self, name, blockchain):

        self.app = create_node_app(
            name, blockchain
        )

        self.server = make_server(
            "127.0.0.1", 0, self.app
        )

        self.port = self.server.server_port

        self.url = (
            f"http://127.0.0.1:{self.port}"
        )

        self.thread = Thread(
            target=self.server.serve_forever,
            daemon=True
        )

    def start(self):

        self.thread.start()

    def stop(self):

        self.server.shutdown()
        self.thread.join(timeout=5)
        self.server.server_close()


class TestLiveNetwork(unittest.TestCase):

    def test_http_synchronization(self):

        print(
            "\n=== EVIDENCECHAIN LIVE HTTP TEST ==="
        )

        a = generate_key_pair()
        b = generate_key_pair()

        a_id = get_key_fingerprint(
            a["public_key"]
        )

        b_id = get_key_fingerprint(
            b["public_key"]
        )

        keys = [
            a["public_key"],
            b["public_key"]
        ]

        node_a = EvidenceBlockchain(keys)
        node_b = EvidenceBlockchain(keys)

        registration = {
            "evidence_id": "EV-001",
            "action": "REGISTER",
            "filename": "network_log.txt",
            "file_hash": hash_bytes(
                b"Sample digital forensic evidence"
            ),
            "actor": a_id
        }

        node_a.add_block([{
            "record": registration,
            "signature": sign_record(
                registration,
                a["private_key"]
            )
        }])

        transfer = {
            "evidence_id": "EV-001",
            "action": "TRANSFER",
            "actor": a_id,
            "recipient": b_id
        }

        node_a.add_block([{
            "record": transfer,
            "signature": sign_record(
                transfer,
                a["private_key"]
            )
        }])

        server_a = LocalNodeServer(
            "node_a", node_a
        )

        server_b = LocalNodeServer(
            "node_b", node_b
        )

        server_a.start()
        self.addCleanup(server_a.stop)

        server_b.start()
        self.addCleanup(server_b.stop)

        print("\nTEST 1: LIVE NODE INITIALIZATION")

        print("Node A URL:", server_a.url)
        print("Node B URL:", server_b.url)

        response_a = requests.get(
            f"{server_a.url}/chain",
            timeout=5
        )

        response_b = requests.get(
            f"{server_b.url}/chain",
            timeout=5
        )

        self.assertEqual(
            response_a.status_code, 200
        )

        self.assertEqual(
            response_b.status_code, 200
        )

        print("Node A HTTP status:",
              response_a.status_code)

        print("Node B HTTP status:",
              response_b.status_code)

        print("\nTEST 2: BEFORE SYNCHRONIZATION")

        length_a = response_a.json()["length"]
        length_b = response_b.json()["length"]

        print("Node A blocks:", length_a)
        print("Node B blocks:", length_b)

        self.assertEqual(length_a, 3)
        self.assertEqual(length_b, 1)

        with TemporaryDirectory() as directory:

            ledger_path = (
                Path(directory) / "node_b.json"
            )

            storage = BlockchainStorage(
                ledger_path
            )

            network = NetworkManager(
                node_b, storage
            )

            network.register_peer(server_a.url)

            print("\nTEST 3: HTTP SYNCHRONIZATION")

            result = network.synchronize()

            self.assertTrue(result["replaced"])

            print("Blockchain adopted:",
                  result["replaced"])

            print("Peer response:",
                  result["peers"])

            print("Node B blocks:",
                  result["length"])

            print("Node B valid:",
                  result["valid"])

            self.assertTrue(result["valid"])

            print("\nTEST 4: VERIFY BOTH HTTP NODES")

            updated_a = requests.get(
                f"{server_a.url}/chain",
                timeout=5
            )

            updated_b = requests.get(
                f"{server_b.url}/chain",
                timeout=5
            )

            updated_a.raise_for_status()
            updated_b.raise_for_status()

            final_a = updated_a.json()
            final_b = updated_b.json()

            self.assertEqual(final_a, final_b)

            print("Node A final blocks:",
                  final_a["length"])

            print("Node B final blocks:",
                  final_b["length"])

            print("Identical HTTP blockchain data:",
                  final_a == final_b)

            print("Matching latest hashes:",
                  node_a.latest_block.hash
                  == node_b.latest_block.hash)

            print("Custody records synchronized:",
                  node_a.get_evidence_state()
                  == node_b.get_evidence_state())

            self.assertEqual(
                node_b.get_evidence_state()[
                    "EV-001"
                ]["custodian"],
                b_id
            )

            print("\nTEST 5: SYNCHRONIZED STORAGE")

            restored = storage.load(keys)

            self.assertEqual(
                restored.to_dict(),
                node_a.to_dict()
            )

            print("Synchronized ledger saved:",
                  ledger_path.exists())

            print("Restored chain valid:",
                  restored.is_chain_valid())

            print("Restored chain matches Node A:",
                  restored.to_dict()
                  == node_a.to_dict())

            print("\nTEST 6: REPEATED SYNCHRONIZATION")

            repeated = network.synchronize()

            self.assertFalse(
                repeated["replaced"]
            )

            print("Equal-length chain adopted:",
                  repeated["replaced"])

        print("\n=== LIVE HTTP TEST COMPLETE ===")


if __name__ == "__main__":

    unittest.main(verbosity=2)
