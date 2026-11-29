"""
EvidenceChain Authorization Policy

Validates signed evidence records and enforces
chain-of-custody rules.
"""

from copy import deepcopy

from .blockchain import Blockchain
from .security import (
    verify_signature,
    get_key_fingerprint
)


class EvidenceBlockchain(Blockchain):

    def __init__(self, authorized_keys):

        self.authorized_keys = {
            get_key_fingerprint(key): key
            for key in authorized_keys
        }

        super().__init__()

    def validate_record(self, signed_record, state):

        record = signed_record["record"]
        signature = signed_record["signature"]

        evidence_id = record["evidence_id"]
        action = record["action"]
        actor = record["actor"]

        if not isinstance(evidence_id, str):
            raise ValueError("Invalid evidence ID.")

        if not evidence_id.strip():
            raise ValueError("Evidence ID is required.")

        if actor not in self.authorized_keys:
            raise ValueError("Unauthorized investigator.")

        public_key = self.authorized_keys[actor]

        if not verify_signature(
            record, signature, public_key
        ):
            raise ValueError("Invalid digital signature.")

        if action == "REGISTER":

            if evidence_id in state:
                raise ValueError(
                    "Evidence ID already exists."
                )

            file_hash = record["file_hash"]
            filename = record["filename"]

            if not isinstance(filename, str):
                raise ValueError("Invalid filename.")

            if not filename.strip():
                raise ValueError("Filename is required.")

            if (
                not isinstance(file_hash, str)
                or len(file_hash) != 64
                or any(
                    char not in "0123456789abcdef"
                    for char in file_hash
                )
            ):
                raise ValueError("Invalid SHA-256 hash.")

            state[evidence_id] = {
                "filename": filename,
                "file_hash": file_hash,
                "custodian": actor
            }

        elif action == "TRANSFER":

            if evidence_id not in state:
                raise ValueError("Evidence not found.")

            if state[evidence_id]["custodian"] != actor:
                raise ValueError(
                    "Only the current custodian "
                    "can transfer evidence."
                )

            recipient = record["recipient"]

            if recipient not in self.authorized_keys:
                raise ValueError(
                    "Recipient is not authorized."
                )

            if recipient == actor:
                raise ValueError(
                    "Cannot transfer to current custodian."
                )

            state[evidence_id]["custodian"] = recipient

        else:
            raise ValueError("Unsupported evidence action.")

    def get_evidence_state(self):

        state = {}

        for block in self.chain[1:]:

            for signed_record in block.records:

                self.validate_record(
                    signed_record, state
                )

        return state

    def is_chain_valid(self):

        if not super().is_chain_valid():
            return False

        try:
            self.get_evidence_state()
            return True

        except (ValueError, KeyError, TypeError):
            return False

    def add_block(self, records):

        if not isinstance(records, list) or not records:
            raise ValueError("Evidence records required.")

        candidate_records = deepcopy(records)

        state = self.get_evidence_state()

        for record in candidate_records:

            self.validate_record(record, state)

        return super().add_block(candidate_records)
