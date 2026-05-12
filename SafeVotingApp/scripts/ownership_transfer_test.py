import json
from pathlib import Path

from web3 import Web3

ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / "build"

GANACHE_URL = "http://127.0.0.1:7545"


def load_json(path):
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")

    return json.loads(path.read_text(encoding="utf-8"))


def connect():
    w3 = Web3(Web3.HTTPProvider(GANACHE_URL))

    if not w3.is_connected():
        raise ConnectionError(f"Could not connect to Ganache at {GANACHE_URL}")

    return w3


def load_core_contract(w3):
    addresses = load_json(BUILD_DIR / "contract_addresses.json")
    core_abi = load_json(BUILD_DIR / "VotingCore_abi.json")

    core = w3.eth.contract(
        address=w3.to_checksum_address(addresses["VotingCore"]),
        abi=core_abi
    )

    return core


def send_and_expect_success(w3, function_call, sender, label):
    try:
        tx = function_call.transact({
            "from": sender,
            "gas": 500_000
        })

        receipt = w3.eth.wait_for_transaction_receipt(tx)

        if receipt.status == 1:
            print(f"{label}: PASS")
            print(f"  Tx    : {tx.hex()}")
            print(f"  Block : {receipt.blockNumber}")
            return True

        print(f"{label}: FAIL - transaction reverted.")
        return False

    except Exception as exc:
        print(f"{label}: FAIL - unexpected error.")
        print(f"  Error: {exc}")
        return False


def send_and_expect_fail(w3, function_call, sender, label):
    try:
        tx = function_call.transact({
            "from": sender,
            "gas": 500_000
        })

        receipt = w3.eth.wait_for_transaction_receipt(tx)

        if receipt.status == 0:
            print(f"{label}: PASS - reverted as expected.")
            return True

        print(f"{label}: FAIL - transaction unexpectedly succeeded.")
        return False

    except Exception as exc:
        print(f"{label}: PASS - blocked as expected.")
        print(f"  Error: {exc}")
        return True


def main():
    w3 = connect()
    core = load_core_contract(w3)

    original_admin = core.functions.getAdmin().call()

    new_admin = None
    for account in w3.eth.accounts:
        if account.lower() != original_admin.lower():
            new_admin = account
            break

    if not new_admin:
        raise RuntimeError("No second account available for ownership transfer test.")

    print("================================")
    print("      Ownership Transfer Test")
    print("================================")
    print(f"Original admin : {original_admin}")
    print(f"New admin      : {new_admin}")
    print("--------------------------------")

    results = []

    results.append(
        send_and_expect_success(
            w3,
            core.functions.addCandidate("Before Transfer"),
            original_admin,
            "Step 1 - Original admin action before transfer"
        )
    )

    results.append(
        send_and_expect_success(
            w3,
            core.functions.transferOwnership(new_admin),
            original_admin,
            "Step 2 - Transfer ownership to new admin"
        )
    )

    current_admin = core.functions.getAdmin().call()
    print(f"Current admin after transfer: {current_admin}")

    results.append(
        send_and_expect_fail(
            w3,
            core.functions.addCandidate("Should Fail From Old Admin"),
            original_admin,
            "Step 3 - Old admin blocked after transfer"
        )
    )

    results.append(
        send_and_expect_success(
            w3,
            core.functions.addCandidate("After Transfer"),
            new_admin,
            "Step 4 - New admin action after transfer"
        )
    )

    print("--------------------------------")

    if all(results):
        print("FINAL RESULT: PASS")
    else:
        print("FINAL RESULT: FAIL")

    print("\nOwnership transfer test completed.")


if __name__ == "__main__":
    main()