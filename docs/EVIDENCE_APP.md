# EvidenceChain Application

## Contributor

Michael Melchor

## 1. Application Overview

The EvidenceChain application provides a web-based interface
for managing digital forensic evidence using blockchain
technology.

The application integrates the blockchain core with an
evidence management service, Flask API, investigator
authentication and a browser-based user interface.

## 2. Implemented Features

- Investigator authentication and logout.
- Digital evidence registration.
- SHA-256 file integrity verification.
- Modified evidence detection.
- Digitally signed custody transfers.
- Unauthorized custody transfer rejection.
- Chronological evidence history.
- Blockchain explorer.
- Persistent blockchain storage.
- HTTP-based blockchain synchronization.
- Cross-Site Request Forgery (CSRF) protection.

## 3. Application Architecture

The application consists of the following components:

| Component | Responsibility |
|---|---|
| evidence.py | Evidence management service |
| app.py | Flask application and API routes |
| setup_demo.py | Demonstration environment setup |
| templates/index.html | Browser user interface |
| static/css/style.css | Application styling |
| static/js/app.js | Browser interaction and API requests |
| tests/test_evidence.py | Evidence service tests |
| tests/test_app.py | Flask application tests |

The application integrates with the existing blockchain,
security, identity, policy, storage and networking modules.

## 4. Evidence Registration

An authenticated investigator submits a unique evidence ID,
an evidence file and their password.

The application calculates a SHA-256 hash of the file,
creates an evidence registration record and digitally signs
the record using the investigator's RSA private key.

The signed record is included in a mined blockchain block.

Only the file hash and associated metadata are retained in
the blockchain ledger, rather than the original file content.

## 5. Evidence Integrity Verification

A submitted file is hashed using SHA-256 and compared
against the original registered fingerprint.

Matching hashes indicate that the submitted file matches
the registered file content.

Different hashes indicate that the submitted file differs
from the original evidence.

## 6. Chain of Custody

Only the current authorized custodian may transfer evidence
to another registered investigator.

Each successful transfer creates a digitally signed
blockchain record.

Previous custody records are preserved to provide an
auditable investigation history.

Unauthorized transfers are rejected without creating
additional blockchain blocks.

## 7. Authentication and Security

The application uses:

- Investigator identities with unique RSA-2048 key pairs.
- RSA-PSS digital signatures.
- Encrypted private key storage.
- Password-based identity unlocking.
- Flask session authentication.
- CSRF security tokens for POST requests.
- Evidence custody authorization rules.
- Restricted local demonstration peer addresses.
- Git exclusions for private keys and runtime data.

## 8. Network Synchronization

The application supports two local blockchain nodes
running on separate ports:

- Node A: 127.0.0.1:5002
- Node B: 127.0.0.1:5003

Each node maintains a separate blockchain storage directory.

Node B can register Node A as a peer, retrieve its blockchain
through HTTP, validate the received chain and adopt the
longer valid blockchain.

The synchronized blockchain is saved through the
persistent storage component.

## 9. Demonstration Results

The following results were observed during manual testing:

| Scenario | Result |
|---|---|
| Evidence registration | PASS |
| Original file verification | PASS |
| Modified file detection | PASS |
| Authorized custody transfer | PASS |
| Unauthorized transfer rejection | PASS |
| Evidence history | PASS |
| Blockchain explorer | PASS |
| Peer registration | PASS |
| Blockchain synchronization | PASS |
| Matching block hashes across nodes | PASS |

Before synchronization, Node B contained one genesis block
and no evidence records.

After synchronization, Node B contained three valid blocks,
one evidence record and the correct current custodian.

## 10. Automated Testing

The complete automated test suite contains 61 tests:

- Original blockchain backend: 34 tests.
- Evidence management service: 9 tests.
- Flask application: 18 tests.

Final Windows test results:

- Tests executed: 61
- Tests passed: 61
- Failures: 0
- Errors: 0
- Execution time: 50.965 seconds

The automated tests use temporary testing environments
to avoid modifying demonstration data.

The Flask synchronization endpoint test uses a mocked
network response. Actual HTTP synchronization was tested
separately using live local nodes.

## 11. Limitations

EvidenceChain is an educational blockchain prototype
and is not intended for production forensic investigations.

Current limitations include:

- Two local nodes running on one physical computer.
- Manual initiation of blockchain synchronization.
- Demonstration-level Proof of Work difficulty.
- Local JSON-based blockchain storage.
- No TLS encryption for local peer communication.
- Unauthenticated local peer-chain retrieval.
- Encrypted demonstration identities copied locally
  between nodes for testing convenience.
- Windows file permissions are not validated using
  Unix-specific permission assertions.
- Automated testing does not establish complete
  protection against every possible security vulnerability.

A production implementation would require authenticated
peer communication, stronger key management, secure
evidence storage, unique investigator passwords and
additional independent security testing.

## 12. Conclusion

The EvidenceChain application demonstrates how blockchain
technology can support digital evidence integrity,
authorized custody transfers, auditable investigation
history and consistent evidence records across local
blockchain nodes.
