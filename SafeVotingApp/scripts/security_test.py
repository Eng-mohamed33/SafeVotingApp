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


def load_contracts(w3):
    addresses = load_json(BUILD_DIR / "contract_addresses.json")
    core_abi = load_json(BUILD_DIR / "VotingCore_abi.json")
    coin_abi = load_json(BUILD_DIR / "VotingCoin_abi.json")

    core = w3.eth.contract(
        address=w3.to_checksum_address(addresses["VotingCore"]),
        abi=core_abi
    )

    coin = w3.eth.contract(
        address=w3.to_checksum_address(addresses["VotingCoin"]),
        abi=coin_abi
    )

    return core, coin


def expect_revert(w3, function_call, sender, label):
    try:
        tx = function_call.transact({
            "from": sender,
            "gas": 500_000
        })

        receipt = w3.eth.wait_for_transaction_receipt(tx)

        if receipt.status == 0:
            print(f"{label}: PASS - transaction reverted as expected.")
            return True

        print(f"{label}: FAIL - transaction unexpectedly succeeded.")
        return False

    except Exception as exc:
        print(f"{label}: PASS - blocked as expected.")
        print(f"  Error: {exc}")
        return True


def expect_success(w3, function_call, sender, label):
    try:
        tx = function_call.transact({
            "from": sender,
            "gas": 500_000
        })

        receipt = w3.eth.wait_for_transaction_receipt(tx)

        if receipt.status == 1:
            print(f"{label}: PASS - transaction succeeded.")
            return True

        print(f"{label}: FAIL - transaction reverted.")
        return False

    except Exception as exc:
        print(f"{label}: FAIL - unexpected error.")
        print(f"  Error: {exc}")
        return False


def main():
    w3 = connect()
    core, coin = load_contracts(w3)

    admin = core.functions.getAdmin().call()
    accounts = w3.eth.accounts

    normal_user = None
    for account in accounts:
        if account.lower() != admin.lower():
            normal_user = account
            break

    if not normal_user:
        raise RuntimeError("No normal user account found.")

    print("================================")
    print("        Security Test")
    print("================================")
    print(f"Admin account       : {admin}")
    print(f"Normal user account : {normal_user}")
    print("--------------------------------")

    results = []

    results.append(
        expect_revert(
            w3,
            core.functions.addCandidate("Illegal Candidate"),
            normal_user,
            "Test 1 - Normal user cannot add candidate"
        )
    )

    results.append(
        expect_revert(
            w3,
            core.functions.updateCandidate(0, "Illegal Update"),
            normal_user,
            "Test 2 - Normal user cannot update candidate"
        )
    )

    results.append(
        expect_revert(
            w3,
            core.functions.pause(),
            normal_user,
            "Test 3 - Normal user cannot pause system"
        )
    )

    results.append(
        expect_revert(
            w3,
            core.functions.transferOwnership(normal_user),
            normal_user,
            "Test 4 - Normal user cannot transfer ownership"
        )
    )

    results.append(
        expect_revert(
            w3,
            coin.functions.mint(normal_user, 10 * 10 ** 18),
            normal_user,
            "Test 5 - Normal user cannot mint VotingCoin"
        )
    )

    results.append(
        expect_success(
            w3,
            core.functions.addCandidate("Security Test Admin Candidate"),
            admin,
            "Test 6 - Admin can perform admin action"
        )
    )

    print("--------------------------------")

    if all(results):
        print("FINAL RESULT: PASS")
    else:
        print("FINAL RESULT: FAIL")


if __name__ == "__main__":
    main()