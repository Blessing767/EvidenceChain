"""
EvidenceChain Persistent Storage

Saves blockchain records to JSON and validates
the ledger when it is loaded from disk.
"""

import json
import os
import tempfile

from pathlib import Path
from .blockchain import Block
from .policy import EvidenceBlockchain


class BlockchainStorage:

    def __init__(self, file_path):

        self.file_path = Path(file_path)

        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    def save(self, blockchain):

        if not blockchain.is_chain_valid():
            raise ValueError(
                "Cannot save an invalid blockchain."
            )

        data = blockchain.to_dict()

        temporary_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.file_path.parent,
                delete=False
            ) as file:

                temporary_path = Path(file.name)

                json.dump(data, file, indent=4)

                file.flush()
                os.fsync(file.fileno())

            os.replace(
                temporary_path,
                self.file_path
            )

        finally:

            if (
                temporary_path is not None
                and temporary_path.exists()
            ):
                temporary_path.unlink()

    def load(self, authorized_keys):

        blockchain = EvidenceBlockchain(
            authorized_keys
        )

        if not self.file_path.exists():
            return blockchain

        try:

            with self.file_path.open(
                "r", encoding="utf-8"
            ) as file:

                data = json.load(file)

            stored_blocks = data["chain"]

            if not isinstance(stored_blocks, list):
                raise ValueError("Invalid block list.")

            if data["length"] != len(stored_blocks):
                raise ValueError(
                    "Blockchain length mismatch."
                )

            restored_blocks = []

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
                        "Stored block hash mismatch."
                    )

                restored_blocks.append(block)

            blockchain.chain = restored_blocks

            if not blockchain.is_chain_valid():
                raise ValueError(
                    "Stored blockchain failed validation."
                )

            return blockchain

        except (
            KeyError,
            TypeError,
            ValueError,
            OSError
        ) as error:

            raise ValueError(
                f"Unable to load blockchain: {error}"
            ) from error
