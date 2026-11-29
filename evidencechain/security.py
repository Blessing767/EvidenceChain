"""
EvidenceChain Security Module

Provides SHA-256 evidence hashing, RSA key generation,
digital signing and signature verification.
"""

import hashlib
import json
import base64

from Crypto.PublicKey import RSA
from Crypto.Signature import pss
from Crypto.Hash import SHA256


def hash_bytes(data):
    """Generate a SHA-256 hash from binary data."""

    return hashlib.sha256(data).hexdigest()


def hash_file(file_path):
    """Calculate the SHA-256 fingerprint of a file."""

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(
            lambda: file.read(65536), b""
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


def generate_key_pair():
    """Generate a 2048-bit RSA key pair."""

    key = RSA.generate(2048)

    private_key = key.export_key().decode("utf-8")

    public_key = key.publickey().export_key().decode(
        "utf-8"
    )

    return {
        "private_key": private_key,
        "public_key": public_key
    }


def canonical_record(record):
    """Convert a record into consistent binary data."""

    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False
    ).encode("utf-8")


def sign_record(record, private_key):
    """Sign an evidence record using an RSA private key."""

    key = RSA.import_key(private_key)

    record_hash = SHA256.new(
        canonical_record(record)
    )

    signature = pss.new(key).sign(record_hash)

    return base64.b64encode(signature).decode(
        "utf-8"
    )


def verify_signature(record, signature, public_key):
    """Verify the authenticity of a signed record."""

    try:
        key = RSA.import_key(public_key)

        record_hash = SHA256.new(
            canonical_record(record)
        )

        decoded_signature = base64.b64decode(
            signature,
            validate=True
        )

        pss.new(key).verify(
            record_hash,
            decoded_signature
        )

        return True

    except (ValueError, TypeError):
        return False


def get_key_fingerprint(public_key):
    """Generate a unique identifier for a public key."""

    key = RSA.import_key(public_key)

    public_bytes = key.publickey().export_key(
        format="DER"
    )

    return hashlib.sha256(
        public_bytes
    ).hexdigest()
