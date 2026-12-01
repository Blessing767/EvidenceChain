"""
EvidenceChain Flask Application

Provides web routes, investigator authentication
and API access to the evidence management service.
"""

import secrets
import hmac

from pathlib import Path
from functools import wraps

from flask import (
    Flask,
    jsonify,
    request,
    session,
    render_template
)

from .identity import IdentityStore
from .storage import BlockchainStorage
from .evidence import EvidenceService
from .network import NetworkManager


def create_app(data_directory=None):

    app = Flask(__name__)

    app.config.update(
        SECRET_KEY=secrets.token_hex(32),
        MAX_CONTENT_LENGTH=11 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Strict"
    )

    root = (
        Path(data_directory)
        if data_directory is not None
        else Path(__file__).parent / "data"
    )

    identities = IdentityStore(
        root / "identities"
    )

    storage = BlockchainStorage(
        root / "ledger.json"
    )

    blockchain = storage.load(
        identities.authorized_public_keys()
    )

    service = EvidenceService(
        blockchain, storage, identities
    )
    network = NetworkManager(
        blockchain, storage
    )

    def login_required(function):

        @wraps(function)
        def protected(*args, **kwargs):

            if "username" not in session:
                return jsonify({
                    "error": "Please log in first."
                }), 401

            return function(*args, **kwargs)

        return protected

    @app.before_request
    def protect_post_requests():

        if request.method == "POST":

            expected = session.get("csrf_token", "")
            supplied = request.headers.get(
                "X-CSRF-Token", ""
            )

            if not expected or not hmac.compare_digest(
                expected, supplied
            ):
                return jsonify({
                    "error": "Invalid security token."
                }), 403

    @app.errorhandler(ValueError)
    def handle_value_error(error):

        return jsonify({
            "error": str(error)
        }), 400

    @app.errorhandler(413)
    def handle_large_file(error):

        return jsonify({
            "error": "Uploaded file is too large."
        }), 413

    @app.get("/")
    def index():

        return render_template("index.html")

    @app.get("/api/session")
    def session_status():

        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(32)

        return jsonify({
            "username": session.get("username"),
            "authenticated": "username" in session,
            "csrf_token": session["csrf_token"]
        })

    @app.post("/api/login")
    def login():

        data = request.get_json(silent=True) or {}

        username = data.get("username", "")
        password = data.get("password", "")

        try:
            identities.unlock_identity(
                username, password
            )

        except ValueError:

            return jsonify({
                "error": "Invalid username or password."
            }), 401

        session.clear()

        session["username"] = username
        session["csrf_token"] = secrets.token_hex(32)

        return jsonify({
            "message": "Login successful.",
            "username": username,
            "csrf_token": session["csrf_token"]
        })

    @app.post("/api/logout")
    @login_required
    def logout():

        session.clear()

        return jsonify({
            "message": "Logged out successfully."
        })

    @app.get("/api/dashboard")
    @login_required
    def dashboard():

        with service.lock:

            evidence = service.list_evidence()

            return jsonify({
                "total_evidence": len(evidence),
                "total_blocks": len(blockchain.chain),
                "chain_valid": blockchain.is_chain_valid(),
                "total_investigators": len(
                    identities.get_registry()
                ),
                "evidence": evidence
            })

    @app.get("/api/investigators")
    @login_required
    def investigators():

        return jsonify({
            "investigators": sorted(
                identities.get_registry().keys()
            )
        })

    @app.post("/api/evidence/register")
    @login_required
    def register():

        uploaded_file = request.files.get("file")

        if uploaded_file is None:
            raise ValueError("Please select a file.")

        block = service.register_evidence(
            request.form.get("evidence_id", ""),
            uploaded_file.filename,
            uploaded_file.read(),
            session["username"],
            request.form.get("password", "")
        )

        return jsonify({
            "message": "Evidence registered successfully.",
            "block": block
        }), 201

    @app.post("/api/evidence/transfer")
    @login_required
    def transfer():

        data = request.get_json(silent=True) or {}

        block = service.transfer_custody(
            data.get("evidence_id", ""),
            session["username"],
            data.get("password", ""),
            data.get("recipient", "")
        )

        return jsonify({
            "message": "Custody transferred successfully.",
            "block": block
        })

    @app.post("/api/evidence/verify")
    @login_required
    def verify():

        uploaded_file = request.files.get("file")

        if uploaded_file is None:
            raise ValueError("Please select a file.")

        result = service.verify_evidence(
            request.form.get("evidence_id", ""),
            uploaded_file.read()
        )

        return jsonify(result)

    @app.get("/api/evidence/<evidence_id>/history")
    @login_required
    def history(evidence_id):

        return jsonify({
            "history": service.get_history(evidence_id)
        })

    @app.get("/api/blockchain")
    @login_required
    def view_blockchain():

        with service.lock:

            return jsonify(blockchain.to_dict())
    @app.get("/chain")
    def peer_chain():

        with service.lock:
            return jsonify(blockchain.to_dict())

    @app.get("/api/network")
    @login_required
    def network_status():

        with service.lock:

            return jsonify({
                "peers": sorted(network.peers),
                "length": len(blockchain.chain),
                "valid": blockchain.is_chain_valid()
            })

    @app.post("/api/network/register")
    @login_required
    def register_peer():

        data = request.get_json(silent=True) or {}

        address = data.get("address", "")

        if address not in (
            "http://127.0.0.1:5002",
            "http://127.0.0.1:5003"
        ):
            raise ValueError(
                "Only approved demonstration ports are allowed."
            )

        if address == request.host_url.rstrip("/"):
            raise ValueError(
                "A node cannot register itself."
            )

        with service.lock:

            peer = network.register_peer(address)

            return jsonify({
                "message": "Peer registered successfully.",
                "peer": peer
            })

    @app.post("/api/network/synchronize")
    @login_required
    def synchronize_network():

        with service.lock:

            result = network.synchronize()

            return jsonify(result)


    return app


if __name__ == "__main__":

    import argparse

    parser = argparse.ArgumentParser(
        description="EvidenceChain local blockchain node"
    )

    parser.add_argument(
        "--port",
        type=int,
        choices=[5002, 5003],
        default=5002
    )

    parser.add_argument(
        "--data-dir",
        default=None
    )

    args = parser.parse_args()

    app = create_app(args.data_dir)

    app.run(
        host="127.0.0.1",
        port=args.port,
        debug=False
    )