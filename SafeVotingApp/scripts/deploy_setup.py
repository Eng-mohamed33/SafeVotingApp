import json
from pathlib import Path

from solcx import compile_standard, install_solc
from web3 import Web3

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS_DIR = ROOT / "contracts"
BUILD_DIR = ROOT / "build"
REPORTS_DIR = ROOT / "reports"

GANACHE_URL = "http://127.0.0.1:7545"
SOLC_VERSION = "0.8.19"

TOKEN_UNIT = 10 ** 18
MIN_VOTE_AMOUNT = 10 * TOKEN_UNIT


def connect():
    print("Connecting to Ganache...")
    w3 = Web3(Web3.HTTPProvider(GANACHE_URL))

    if not w3.is_connected():
        raise ConnectionError(f"Could not connect to Ganache at {GANACHE_URL}")

    print(f"Connected to Ganache. Latest block: {w3.eth.block_number}")
    return w3


def compile_contracts():
    print("Installing/using Solidity compiler...")
    install_solc(SOLC_VERSION)

    print("Compiling Solidity contracts...")

    coin_path = CONTRACTS_DIR / "VotingCoin.sol"
    core_path = CONTRACTS_DIR / "VotingCore.sol"

    if not coin_path.exists():
        raise FileNotFoundError(f"Missing contract file: {coin_path}")

    if not core_path.exists():
        raise FileNotFoundError(f"Missing contract file: {core_path}")

    coin_source = coin_path.read_text(encoding="utf-8")
    core_source = core_path.read_text(encoding="utf-8")

    compiled = compile_standard(
        {
            "language": "Solidity",
            "sources": {
                "VotingCoin.sol": {"content": coin_source},
                "VotingCore.sol": {"content": core_source},
            },
            "settings": {
                "optimizer": {
                    "enabled": True,
                    "runs": 200
                },
                "outputSelection": {
                    "*": {
                        "*": [
                            "abi",
                            "metadata",
                            "evm.bytecode",
                            "evm.deployedBytecode",
                            "evm.sourceMap"
                        ]
                    }
                },
            },
        },
        solc_version=SOLC_VERSION,
    )

    return compiled


def deploy_contract(w3, abi, bytecode, constructor_args=None, sender=None, label="Contract"):
    constructor_args = constructor_args or []
    contract = w3.eth.contract(abi=abi, bytecode=bytecode)

    tx_hash = contract.constructor(*constructor_args).transact({
        "from": sender,
        "gas": 5_000_000
    })

    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

    if receipt.status != 1:
        raise RuntimeError(f"{label} deployment failed.")

    print(f"{label} deployed at: {receipt.contractAddress}")
    print(f"Deployment tx: {tx_hash.hex()} | block: {receipt.blockNumber}")

    return receipt.contractAddress


def wait_success(w3, tx_hash, label):
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

    if receipt.status != 1:
        raise RuntimeError(f"{label} failed. Tx: {tx_hash.hex()}")

    print(f"{label}: success | tx: {tx_hash.hex()} | block: {receipt.blockNumber}")
    return receipt


def save_build_files(compiled, coin_abi, coin_bytecode, core_abi, core_bytecode, addresses):
    BUILD_DIR.mkdir(exist_ok=True)
    REPORTS_DIR.mkdir(exist_ok=True)

    (BUILD_DIR / "compiled_contracts.json").write_text(
        json.dumps(compiled, indent=4),
        encoding="utf-8"
    )

    (BUILD_DIR / "contract_addresses.json").write_text(
        json.dumps(addresses, indent=4),
        encoding="utf-8"
    )

    (BUILD_DIR / "VotingCoin_abi.json").write_text(
        json.dumps(coin_abi, indent=4),
        encoding="utf-8"
    )

    (BUILD_DIR / "VotingCore_abi.json").write_text(
        json.dumps(core_abi, indent=4),
        encoding="utf-8"
    )

    (BUILD_DIR / "VotingCoin_bytecode.txt").write_text(
        coin_bytecode,
        encoding="utf-8"
    )

    (BUILD_DIR / "VotingCore_bytecode.txt").write_text(
        core_bytecode,
        encoding="utf-8"
    )

    print("Build files saved successfully.")


def main():
    w3 = connect()
    accounts = w3.eth.accounts

    if len(accounts) < 4:
        raise RuntimeError("Ganache must have at least 4 accounts.")

    admin = accounts[0]
    sample_users = accounts[1:4]

    print(f"Admin account: {admin}")

    compiled = compile_contracts()

    coin_data = compiled["contracts"]["VotingCoin.sol"]["VotingCoin"]
    core_data = compiled["contracts"]["VotingCore.sol"]["VotingCore"]

    coin_abi = coin_data["abi"]
    coin_bytecode = coin_data["evm"]["bytecode"]["object"]

    core_abi = core_data["abi"]
    core_bytecode = core_data["evm"]["bytecode"]["object"]

    coin_address = deploy_contract(
        w3=w3,
        abi=coin_abi,
        bytecode=coin_bytecode,
        sender=admin,
        label="VotingCoin"
    )

    core_address = deploy_contract(
        w3=w3,
        abi=core_abi,
        bytecode=core_bytecode,
        constructor_args=[coin_address],
        sender=admin,
        label="VotingCore"
    )

    addresses = {
        "VotingCoin": coin_address,
        "VotingCore": core_address,
        "Admin": admin,
        "GanacheURL": GANACHE_URL
    }

    save_build_files(
        compiled=compiled,
        coin_abi=coin_abi,
        coin_bytecode=coin_bytecode,
        core_abi=core_abi,
        core_bytecode=core_bytecode,
        addresses=addresses
    )

    core = w3.eth.contract(address=core_address, abi=core_abi)
    coin = w3.eth.contract(address=coin_address, abi=coin_abi)

    print("\nSeeding sample candidates...")
    candidates = ["Ahmed", "Mona", "Youssef"]

    for candidate in candidates:
        tx = core.functions.addCandidate(candidate).transact({
            "from": admin,
            "gas": 500_000
        })
        wait_success(w3, tx, f"Add candidate: {candidate}")

    print("\nMinting VotingCoin to sample users...")

    for user in sample_users:
        tx = coin.functions.mint(user, MIN_VOTE_AMOUNT).transact({
            "from": admin,
            "gas": 500_000
        })
        wait_success(w3, tx, f"Mint 10 VOTE to {user}")

    setup_report = []
    setup_report.append("========== DEPLOYMENT SETUP REPORT ==========")
    setup_report.append(f"Ganache URL       : {GANACHE_URL}")
    setup_report.append(f"Admin             : {admin}")
    setup_report.append(f"VotingCoin        : {coin_address}")
    setup_report.append(f"VotingCore        : {core_address}")
    setup_report.append(f"Sample Candidates : {', '.join(candidates)}")
    setup_report.append("Sample Users Minted:")
    for user in sample_users:
        setup_report.append(f"  - {user}: 10 VOTE")
    setup_report.append("Status            : SUCCESS")

    REPORTS_DIR.mkdir(exist_ok=True)
    (REPORTS_DIR / "deployment_setup_report.txt").write_text(
        "\n".join(setup_report),
        encoding="utf-8"
    )

    print("\nSetup completed successfully.")
    print("Report saved to reports/deployment_setup_report.txt")


if __name__ == "__main__":
    main()