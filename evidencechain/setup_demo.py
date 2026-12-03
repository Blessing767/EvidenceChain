"""
Administrator-controlled demonstration identity setup.
"""

from pathlib import Path
from getpass import getpass

from .identity import IdentityStore


def main():

    root = Path(__file__).parent / "data"

    store = IdentityStore(root / "identities")

    print("=== EVIDENCECHAIN DEMO SETUP ===")

    for username in ("investigator_a", "investigator_b"):

        if username in store.get_registry():
            print(f"{username} already exists.")
            continue

        while True:

            password = getpass(
                f"Create password for {username}: "
            )

            confirm = getpass("Confirm password: ")

            if password != confirm:
                print("Passwords do not match.")
                continue

            try:
                store.create_identity(
                    username, password
                )

                print(f"{username} created successfully.")
                break

            except ValueError as error:
                print(error)

    print("Demonstration identities are ready.")


if __name__ == "__main__":
    main()
