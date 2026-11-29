# EvidenceChain - Blockchain Core Documentation

## Developer

Blessing Muhwezi

## Development Branch

feature/blockchain-core

## Overview

The EvidenceChain blockchain core provides the technical foundation for digital evidence registration, integrity verification, authorized custody transfers and blockchain synchronization.

## Implemented Modules

### blockchain.py

Provides:
- Genesis block creation
- Block creation
- SHA-256 block hashing
- Proof of Work
- Previous hash linking
- Blockchain validation
- Tampering detection

Main classes:
- Block
- Blockchain

### security.py

Provides:
- SHA-256 evidence file hashing
- RSA-2048 key generation
- RSA-PSS digital signatures
- Signature verification
- Investigator public key fingerprints

Main functions:
- hash_bytes(data)
- hash_file(file_path)
- generate_key_pair()
- sign_record(record, private_key)
- verify_signature(record, signature, public_key)
- get_key_fingerprint(public_key)

### policy.py

Provides:
- Investigator authorization
- Signed evidence registration
- Duplicate evidence rejection
- Custody transfer restrictions
- Historical signature validation

Main class:
- EvidenceBlockchain

### storage.py

Provides:
- Persistent JSON blockchain storage
- Atomic file replacement
- Blockchain recovery
- Stored ledger validation

Main class:
- BlockchainStorage

### identity.py

Provides:
- Persistent investigator identities
- Encrypted RSA private keys
- Password-based key protection
- Trusted investigator public key registry

Main class:
- IdentityStore

### network.py

Provides:
- Local peer registration
- Candidate blockchain validation
- Longest-valid-chain selection
- HTTP blockchain synchronization

Main class:
- NetworkManager

## Evidence Registration Record

{
    "evidence_id": "EV-001",
    "action": "REGISTER",
    "filename": "network_log.txt",
    "file_hash": "<64-character SHA-256 hash>",
    "actor": "<investigator fingerprint>"
}

## Custody Transfer Record

{
    "evidence_id": "EV-001",
    "action": "TRANSFER",
    "actor": "<current custodian fingerprint>",
    "recipient": "<receiving investigator fingerprint>"
}

## Signed Record Format

{
    "record": record,
    "signature": signature
}

Records must be signed using sign_record() before
submission to EvidenceBlockchain.add_block().

## Blockchain Initialization

Use the trusted investigator public keys:

    chain = EvidenceBlockchain(
        identity_store.authorized_public_keys()
    )

To restore a saved blockchain, use:

    chain = storage.load(
        identity_store.authorized_public_keys()
    )

After successful record submission:

    storage.save(chain)

## Evidence Verification

Obtain the original evidence hash using:

    state = chain.get_evidence_state()

Compare the SHA-256 hash of the selected file against:

    state[evidence_id]["file_hash"]

## Testing

Run from the repository root:

    python -m unittest discover -s evidencechain/tests -v

Backend test results recorded on November 29, 2026:

- Total automated tests: 34
- Passed: 34
- Failures: 0
- Errors: 0
- Execution time: 34.275 seconds

## Integration Responsibilities

The application developer will connect the blockchain core to the evidence management service, Flask routes, web interface and application testing.

Runtime data and private keys must remain outside version control.

## Prototype Limitations

- Low Proof of Work difficulty for classroom use.
- HTTP synchronization restricted to local nodes.
- No TLS or mutual peer authentication.
- No production-grade distributed consensus.
- No investigator key revocation.
- No complete transaction replay protection.
- Equal-length competing chains are not resolved.
- Evidence authenticity before registration cannot be independently guaranteed.

The application is an educational prototype, not a production-ready forensic evidence management system.