import json
from collections import Counter
from pathlib import Path

from web3 import Web3

ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / "build"
REPORTS_DIR = ROOT / "reports"

GANACHE_URL = "http://127.0.0.1:7545"
TOKEN_UNIT = 10 ** 18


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

    core_address = w3.to_checksum_address(addresses["VotingCore"])
    coin_address = w3.to_checksum_address(addresses["VotingCoin"])

    core = w3.eth.contract(address=core_address, abi=core_abi)
    coin = w3.eth.contract(address=coin_address, abi=coin_abi)

    return addresses, core, coin, core_address, coin_address


def scan_contract_activity(w3, core_address, coin_address):
    latest = w3.eth.block_number
    activity = Counter()
    total_contract_txs = 0
    addresses_seen = set()

    for block_number in range(0, latest + 1):
        block = w3.eth.get_block(block_number, full_transactions=True)

        for tx in block.transactions:
            tx_from = tx["from"]
            tx_to = tx["to"]

            if tx_from:
                addresses_seen.add(tx_from)

            if tx_to:
                addresses_seen.add(tx_to)

            if tx_to:
                to_checksum = w3.to_checksum_address(tx_to)

                if to_checksum in {core_address, coin_address}:
                    total_contract_txs += 1
                    activity[tx_from] += 1

    return latest, total_contract_txs, activity, addresses_seen


def format_report(core, coin, latest, total_contract_txs, activity):
    total_candidates = core.functions.candidateCount().call()
    total_votes = core.functions.totalVotes().call()
    total_core_transactions = core.functions.totalTransactions().call()
    total_minted_raw = coin.functions.totalSupply().call()
    total_minted_vote = total_minted_raw / TOKEN_UNIT
    admin = core.functions.getAdmin().call()
    paused = core.functions.paused().call()

    lines = []
    lines.append("========== ADMIN DASHBOARD ==========")
    lines.append(f"Blocks Scanned                  : 0 -> {latest}")
    lines.append(f"Current Admin                   : {admin}")
    lines.append(f"System Paused                   : {paused}")
    lines.append("-" * 50)
    lines.append(f"Total Candidates                : {total_candidates}")
    lines.append(f"Total Votes                     : {total_votes}")
    lines.append(f"Total Coins Minted              : {total_minted_vote} VOTE")
    lines.append(f"Total Contract Transactions     : {total_contract_txs}")
    lines.append(f"Total Core State Transactions   : {total_core_transactions}")
    lines.append("-" * 50)

    lines.append("Candidate Summary:")
    lines.append(f"{'ID':<6}{'Name':<25}{'Votes':<10}")
    lines.append("-" * 50)

    if total_candidates == 0:
        lines.append("No candidates found.")
    else:
        for i in range(total_candidates):
            name, votes = core.functions.getCandidate(i).call()
            lines.append(f"{i:<6}{name:<25}{votes:<10}")

    lines.append("-" * 50)
    lines.append("Top 3 Active User Addresses:")

    top_users = activity.most_common(3)

    if not top_users:
        lines.append("No contract activity found.")
    else:
        for rank, (addr, count) in enumerate(top_users, 1):
            lines.append(f"{rank}. {addr} -> {count} contract transaction(s)")

    lines.append("=" * 50)

    return "\n".join(lines)


def main():
    w3 = connect()
    _, core, coin, core_address, coin_address = load_contracts(w3)

    latest, total_contract_txs, activity, _ = scan_contract_activity(
        w3=w3,
        core_address=core_address,
        coin_address=coin_address
    )

    report = format_report(
        core=core,
        coin=coin,
        latest=latest,
        total_contract_txs=total_contract_txs,
        activity=activity
    )

    print(report)

    REPORTS_DIR.mkdir(exist_ok=True)
    output_path = REPORTS_DIR / "admin_dashboard_report.txt"
    output_path.write_text(report, encoding="utf-8")

    print(f"\nSaved to: {output_path}")


if __name__ == "__main__":
    main()