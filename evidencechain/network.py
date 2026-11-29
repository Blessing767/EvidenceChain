"""
EvidenceChain Network Synchronization

Validates candidate blockchains and synchronizes
with explicitly configured peer nodes.
"""

from urllib.parse import urlparse

import requests

from .blockchain import Block
from .policy import EvidenceBlockchain


class NetworkManager:

    def __init__(self, blockchain, storage=None):

        self.blockchain = blockchain
        self.storage = storage
        self.peers = set()

    def register_peer(self, address):

        if not isinstance(address, str):
            raise ValueError("Invalid peer address.")

        parsed = urlparse(address)

        if (
            parsed.scheme != "http"
            or parsed.hostname not in (
                "127.0.0.1", "localhost"
            )
            or parsed.port is None
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in ("", "/")
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError(
                "Only local demonstration nodes "
                "with explicit ports are supported."
            )

        normalized = (
            f"http://127.0.0.1:{parsed.port}"
        )

        self.peers.add(normalized)

        return normalized

    def validate_candidate(self, data):

        try:

            if not isinstance(data, dict):
                raise ValueError("Invalid chain data.")

            stored_blocks = data["chain"]

            if not isinstance(stored_blocks, list):
                raise ValueError("Invalid block list.")

            if data["length"] != len(stored_blocks):
                raise ValueError("Chain length mismatch.")

            candidate = EvidenceBlockchain(
                list(
                    self.blockchain
                    .authorized_keys.values()
                )
            )

            restored = []

            for stored in stored_blocks:

                block = Block(
                    index=stored["index"],
                    records=stored["records"],
                    previous_hash=stored[
                        "previous_hash"
                    ],
                    timestamp=stored["timestamp"],
                    nonce=stored["nonce"]
                )

                if block.hash != stored["hash"]:
                    raise ValueError(
                        "Candidate block hash mismatch."
                    )

                restored.append(block)

            candidate.chain = restored

            if not candidate.is_chain_valid():
                raise ValueError(
                    "Candidate blockchain is invalid."
                )

            return candidate

        except (
            ValueError,
            KeyError,
            TypeError,
            AttributeError
        ) as error:

            raise ValueError(
                f"Candidate rejected: {error}"
            ) from error

    def adopt_chain(self, data):

        candidate = self.validate_candidate(data)

        if len(candidate.chain) <= len(
            self.blockchain.chain
        ):
            return False

        if self.storage is not None:
            self.storage.save(candidate)

        self.blockchain.chain = candidate.chain

        return True

    def synchronize(self):

        replaced = False
        results = []

        for peer in sorted(self.peers):

            try:

                response = requests.get(
                    f"{peer}/chain",
                    timeout=5,
                    allow_redirects=False
                )

                if response.status_code != 200:
                    raise ValueError(
                        "Peer returned an invalid response."
                    )

                data = response.json()

                adopted = self.adopt_chain(data)

                if adopted:
                    replaced = True

                results.append({
                    "peer": peer,
                    "status": (
                        "Chain adopted"
                        if adopted
                        else "No longer chain available"
                    )
                })

            except (
                requests.RequestException,
                ValueError
            ) as error:

                results.append({
                    "peer": peer,
                    "status": f"Rejected: {error}"
                })

        return {
            "replaced": replaced,
            "length": len(self.blockchain.chain),
            "valid": self.blockchain.is_chain_valid(),
            "peers": results
        }
