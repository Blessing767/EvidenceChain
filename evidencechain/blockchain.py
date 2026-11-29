"""
EvidenceChain Blockchain Engine

Implements hash-linked blocks, Proof of Work
and blockchain integrity validation.
"""

import hashlib
import json
from datetime import datetime, timezone
from copy import deepcopy


class Block:

    def __init__(self, index, records, previous_hash,
                 timestamp=None, nonce=0):

        self.index = index
        self.timestamp = timestamp or datetime.now(
            timezone.utc
        ).isoformat()

        self.records = deepcopy(records)
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.hash = self.calculate_hash()

    def calculate_hash(self):

        block_data = {
            "index": self.index,
            "timestamp": self.timestamp,
            "records": self.records,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce
        }

        encoded_data = json.dumps(
            block_data,
            sort_keys=True,
            separators=(",", ":")
        ).encode("utf-8")

        return hashlib.sha256(encoded_data).hexdigest()

    def mine(self, difficulty):

        target = "0" * difficulty

        while not self.hash.startswith(target):
            self.nonce += 1
            self.hash = self.calculate_hash()

    def to_dict(self):

        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "records": deepcopy(self.records),
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
            "hash": self.hash
        }


class Blockchain:

    DIFFICULTY = 2

    def __init__(self):

        self.chain = [self.create_genesis_block()]

    def create_genesis_block(self):

        genesis = Block(
            index=0,
            records=[],
            previous_hash="0" * 64,
            timestamp="2026-01-01T00:00:00+00:00"
        )

        genesis.mine(self.DIFFICULTY)

        return genesis

    @property
    def latest_block(self):

        return self.chain[-1]

    def add_block(self, records):

        if not isinstance(records, list) or not records:
            raise ValueError("Block requires evidence records.")

        if not all(isinstance(record, dict)
                   for record in records):
            raise ValueError("Records must be dictionaries.")

        if not self.is_chain_valid():
            raise ValueError("Existing blockchain is invalid.")

        new_block = Block(
            index=len(self.chain),
            records=records,
            previous_hash=self.latest_block.hash
        )

        new_block.mine(self.DIFFICULTY)

        self.chain.append(new_block)

        return new_block

    def is_chain_valid(self):

        if not self.chain:
            return False

        expected_genesis = self.create_genesis_block()

        if self.chain[0].to_dict() != expected_genesis.to_dict():
            return False

        for index, current in enumerate(self.chain):

            if current.index != index:
                return False

            if current.hash != current.calculate_hash():
                return False

            if not current.hash.startswith(
                "0" * self.DIFFICULTY
            ):
                return False

            if index > 0:
                previous = self.chain[index - 1]

                if current.previous_hash != previous.hash:
                    return False

                if not current.records:
                    return False

        return True

    def to_dict(self):

        return {
            "length": len(self.chain),
            "valid": self.is_chain_valid(),
            "chain": [
                block.to_dict() for block in self.chain
            ]
        }
