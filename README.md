# EvidenceChain

## Project Overview

EvidenceChain is a blockchain-based digital evidence chain of
custody system designed to demonstrate evidence integrity,
authorized custody transfers and auditable investigation records.

## Team Members

- Blessing Muhwezi
- Micheal Melchor

## Technologies

- Python
- Flask
- HTML, CSS and JavaScript
- SHA-256 hashing
- Digital signatures

## Starter Code Acknowledgement

The initial blockchain and blockchain client code was provided
by our course instructor as part of the blockchain course.

EvidenceChain will extend and adapt this starter code for
digital evidence management rather than cryptocurrency transactions.

## Project Status

Core blockchain and evidence management application implemented.

Manual browser testing and local two-node blockchain
synchronization completed successfully.

All 61 automated tests passed on Windows.

Final integration and cross-platform verification pending.

## Technical Documentation

- [Blockchain Core](docs/BLOCKCHAIN_CORE.md)
- [Evidence Application](docs/EVIDENCE_APP.md)

## Running Automated Tests

Windows PowerShell:

    .\.venv\Scripts\python.exe -m unittest discover -s evidencechain/tests -v

macOS:

    ./.venv/bin/python -m unittest discover -s evidencechain/tests -v

Expected result:

    Ran 61 tests
    OK



## Installation and Setup

Python 3 and Git are required.

Clone the repository:

    git clone https://github.com/Blessing767/EvidenceChain.git
    cd EvidenceChain

### Windows PowerShell

Create a virtual environment and install dependencies:

    python3 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Create the demonstration investigator identities:

    .\.venv\Scripts\python.exe -m evidencechain.setup_demo

Launch the application:

    .\.venv\Scripts\python.exe -m evidencechain.app --port 5002

### macOS

Create a virtual environment and install dependencies:

    python3 -m venv .venv
    ./.venv/bin/python -m pip install -r requirements.txt

Create the demonstration investigator identities:

    ./.venv/bin/python -m evidencechain.setup_demo

Launch the application:

    ./.venv/bin/python -m evidencechain.app --port 5002

### Access the Application

Open the following address in a web browser:

    http://127.0.0.1:5002

Sign in using one of the demonstration investigator accounts:

- investigator_a
- investigator_b

Use the passwords selected during demonstration setup.

Passwords and private keys must not be committed to GitHub.

## Demonstration Workflow

1. Sign in as investigator_a.
2. Register a sample evidence file using a unique evidence ID.
3. Verify the original evidence file.
4. Verify a modified copy to demonstrate tampering detection.
5. Transfer custody to investigator_b.
6. Attempt another transfer as investigator_a to demonstrate
   unauthorized transfer rejection.
7. Inspect the evidence history.
8. Inspect the blockchain explorer.

## Two-Node Network Demonstration

Each node uses a separate storage directory.

- Node A: port 5002, evidencechain/data/
- Node B: port 5003, evidencechain/data_node_b/

For a fresh local demonstration, prepare Node B after
creating Node A's investigator identities.

Windows PowerShell:

    New-Item -ItemType Directory -Force evidencechain/data_node_b
    Copy-Item evidencechain/data/identities -Destination evidencechain/data_node_b -Recurse

macOS:

    mkdir -p evidencechain/data_node_b
    cp -R evidencechain/data/identities evidencechain/data_node_b/

Do not copy the ledger.json file. Node B should initially
contain only its genesis block.

Launch Node A in the first terminal using port 5002.

Launch Node B in a second terminal.

Windows PowerShell:

    .\.venv\Scripts\python.exe -m evidencechain.app --port 5003 --data-dir evidencechain/data_node_b

macOS:

    ./.venv/bin/python -m evidencechain.app --port 5003 --data-dir evidencechain/data_node_b

Open Node A in a normal browser window and Node B in
a private or incognito window.

On Node B:

1. Sign in as an investigator.
2. Open the Network tab.
3. Register http://127.0.0.1:5002 as a peer.
4. Click Synchronize blockchain.
5. Confirm that the longer valid blockchain is adopted.
6. Compare the evidence records and block hashes.

## Final Testing Results

The complete automated test suite passed on Windows:

| Test category | Passed |
|---|---:|
| Blockchain backend | 34 |
| Evidence service | 9 |
| Flask application | 18 |
| Total | 61 |

Final execution time: 50.965 seconds.

## Security and Limitations

EvidenceChain is an educational digital forensics prototype.

The network demonstration uses two local server instances
on one physical computer.

Only fictional evidence should be used.

Copying encrypted demonstration identities between local
nodes is for classroom testing convenience only.

Production deployment would require stronger key management,
authenticated and encrypted peer communication, secure
evidence storage and further independent security testing.
