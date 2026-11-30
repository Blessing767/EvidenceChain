"""
EvidenceChain Evidence Management Service

Connects evidence registration, custody transfers,
file verification and history to the blockchain core.
"""

import re
import hmac

from threading import RLock

from .security import (
    hash_bytes,
    sign_record
)


class EvidenceService:

    def __init__(self, blockchain, storage, identities):

        self.blockchain = blockchain
        self.storage = storage
        self.identities = identities
        self.lock = RLock()

    def validate_evidence_id(self, evidence_id):

        if not isinstance(evidence_id, str):
            raise ValueError("Invalid evidence ID.")

        evidence_id = evidence_id.strip().upper()

        if not re.fullmatch(
            r"[A-Z0-9_-]{1,50}", evidence_id
        ):
            raise ValueError(
                "Evidence ID must contain only letters, "
                "numbers, hyphens or underscores."
            )

        return evidence_id

    def submit_record(self, record, username, password):

        with self.lock:

            private_key = self.identities.unlock_identity(
                username, password
            )

            identity = self.identities.get_identity(
                username
            )

            record = dict(record)

            record["actor"] = identity["fingerprint"]

            signature = sign_record(
                record, private_key
            )

            signed_record = {
                "record": record,
                "signature": signature
            }

            block = self.blockchain.add_block(
                [signed_record]
            )

            try:
                self.storage.save(self.blockchain)

            except Exception:
                self.blockchain.chain.pop()
                raise

            return block.to_dict()

    def register_evidence(
        self, evidence_id, filename,
        file_data, username, password
    ):

        evidence_id = self.validate_evidence_id(
            evidence_id
        )

        if not isinstance(filename, str):
            raise ValueError("Invalid filename.")

        filename = filename.replace(
            "\\", "/"
        ).split("/")[-1].strip()

        if not filename or filename in (".", ".."):
            raise ValueError("Filename is required.")

        if len(filename) > 255:
            raise ValueError("Filename is too long.")

        if not isinstance(file_data, bytes):
            raise ValueError("Invalid file data.")

        if not file_data:
            raise ValueError(
                "Evidence file cannot be empty."
            )

        if len(file_data) > 10 * 1024 * 1024:
            raise ValueError(
                "Evidence file exceeds the 10 MB limit."
            )

        record = {
            "evidence_id": evidence_id,
            "action": "REGISTER",
            "filename": filename,
            "file_hash": hash_bytes(file_data)
        }

        return self.submit_record(
            record, username, password
        )

    def transfer_custody(
        self, evidence_id, username,
        password, recipient_username
    ):

        evidence_id = self.validate_evidence_id(
            evidence_id
        )

        recipient = self.identities.get_identity(
            recipient_username
        )

        record = {
            "evidence_id": evidence_id,
            "action": "TRANSFER",
            "recipient": recipient["fingerprint"]
        }

        return self.submit_record(
            record, username, password
        )

    def verify_evidence(self, evidence_id, file_data):

        evidence_id = self.validate_evidence_id(
            evidence_id
        )

        if not isinstance(file_data, bytes):
            raise ValueError("Invalid file data.")

        if not file_data:
            raise ValueError("Evidence file is empty.")

        if len(file_data) > 10 * 1024 * 1024:
            raise ValueError("File exceeds the 10 MB limit.")

        with self.lock:

            if not self.blockchain.is_chain_valid():
                raise ValueError("Blockchain is invalid.")

            state = self.blockchain.get_evidence_state()

            if evidence_id not in state:
                raise ValueError("Evidence not found.")

            original_hash = state[evidence_id]["file_hash"]

            submitted_hash = hash_bytes(file_data)

            verified = hmac.compare_digest(
                original_hash, submitted_hash
            )

            return {
                "evidence_id": evidence_id,
                "verified": verified,
                "original_hash": original_hash,
                "submitted_hash": submitted_hash,
                "message": (
                    "Evidence integrity verified."
                    if verified
                    else "Evidence integrity check failed."
                )
            }

    def list_evidence(self):

        with self.lock:

            if not self.blockchain.is_chain_valid():
                raise ValueError("Blockchain is invalid.")

            state = self.blockchain.get_evidence_state()

            registry = self.identities.get_registry()

            names = {
                identity["fingerprint"]: username
                for username, identity in registry.items()
            }

            return [
                {
                    "evidence_id": evidence_id,
                    "filename": details["filename"],
                    "file_hash": details["file_hash"],
                    "custodian": names.get(
                        details["custodian"],
                        details["custodian"]
                    ),
                    "custodian_fingerprint": (
                        details["custodian"]
                    )
                }
                for evidence_id, details in state.items()
            ]

    def get_history(self, evidence_id):

        evidence_id = self.validate_evidence_id(
            evidence_id
        )

        with self.lock:

            if not self.blockchain.is_chain_valid():
                raise ValueError("Blockchain is invalid.")

            state = self.blockchain.get_evidence_state()

            if evidence_id not in state:
                raise ValueError("Evidence not found.")

            registry = self.identities.get_registry()

            names = {
                identity["fingerprint"]: username
                for username, identity in registry.items()
            }

            history = []

            for block in self.blockchain.chain:

                for signed in block.records:

                    record = signed["record"]

                    if record["evidence_id"] != evidence_id:
                        continue

                    actor = record["actor"]
                    recipient = record.get("recipient")

                    history.append({
                        "block_index": block.index,
                        "timestamp": block.timestamp,
                        "action": record["action"],
                        "actor": names.get(actor, actor),
                        "recipient": names.get(
                            recipient, recipient
                        ),
                        "block_hash": block.hash,
                        "signature": signed["signature"]
                    })

            return history
