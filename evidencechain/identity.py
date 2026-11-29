"""
EvidenceChain Investigator Identity Management

Maintains persistent investigator identities,
trusted public keys and encrypted private keys.
"""

import json
import os
import re

from pathlib import Path
from Crypto.PublicKey import RSA

from .security import (
    generate_key_pair,
    get_key_fingerprint
)


class IdentityStore:

    def __init__(self, directory):

        self.directory = Path(directory)

        self.directory.mkdir(
            parents=True,
            exist_ok=True,
            mode=0o700
        )

        self.registry_path = (
            self.directory / "investigators.json"
        )

    def get_registry(self):

        if not self.registry_path.exists():
            return {}

        with self.registry_path.open(
            "r", encoding="utf-8"
        ) as file:

            return json.load(file)

    def create_identity(self, username, password):

        if not isinstance(username, str):
            raise ValueError("Invalid username.")

        if not re.fullmatch(
            r"[a-zA-Z0-9_-]{1,50}", username
        ):
            raise ValueError("Invalid username.")

        if (
            not isinstance(password, str)
            or len(password) < 12
        ):
            raise ValueError(
                "Password must contain at least "
                "12 characters."
            )

        registry = self.get_registry()

        if username in registry:
            raise ValueError(
                "Investigator already exists."
            )

        identity = generate_key_pair()

        public_key = identity["public_key"]

        fingerprint = get_key_fingerprint(
            public_key
        )

        private_key = RSA.import_key(
            identity["private_key"]
        )

        encrypted_key = private_key.export_key(
            format="PEM",
            passphrase=password,
            pkcs=8,
            protection=(
                "PBKDF2WithHMAC-SHA512AndAES256-CBC"
            ),
            prot_params={
                "iteration_count": 210000
            }
        )

        key_path = (
            self.directory / f"{username}.pem"
        )

        descriptor = os.open(
            key_path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600
        )

        with os.fdopen(descriptor, "wb") as file:
            file.write(encrypted_key)

        registry[username] = {
            "username": username,
            "public_key": public_key,
            "fingerprint": fingerprint
        }

        with self.registry_path.open(
            "w", encoding="utf-8"
        ) as file:

            json.dump(registry, file, indent=4)

        return registry[username]

    def get_identity(self, username):

        registry = self.get_registry()

        if username not in registry:
            raise ValueError(
                "Investigator not found."
            )

        return registry[username]

    def unlock_identity(self, username, password):

        identity = self.get_identity(username)

        key_path = (
            self.directory / f"{username}.pem"
        )

        try:

            private_key = RSA.import_key(
                key_path.read_bytes(),
                passphrase=password
            )

        except (ValueError, IndexError, TypeError):
            raise ValueError(
                "Unable to unlock investigator identity."
            )

        fingerprint = get_key_fingerprint(
            private_key.publickey().export_key()
        )

        if fingerprint != identity["fingerprint"]:
            raise ValueError(
                "Investigator key mismatch."
            )

        return private_key.export_key().decode(
            "utf-8"
        )

    def authorized_public_keys(self):

        return [
            identity["public_key"]
            for identity in
            self.get_registry().values()
        ]
