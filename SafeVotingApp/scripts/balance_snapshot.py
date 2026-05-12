import csv
import json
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


def load_coin_contract(w3):
    addresses = load_json(BUILD_DIR / "contract_addresses.json")
    coin_abi = load_json(BUILD_DIR / "VotingCoin_abi.json")

    coin = w3.eth.contract(
        address=w3.to_checksum_address(addresses["VotingCoin"]),
        abi=coin_abi
    )

    return coin


def collect_accounts_from_chain(w3):
    accounts = set(w3.eth.accounts)
    latest = w3.eth.block_number

    for block_number in range(0, latest + 1):
        block = w3.eth.get_block(block_number, full_transactions=True)

        for tx in block.transactions:
            if tx["from"]:
                accounts.add(w3.to_checksum_address(tx["from"]))

            if tx["to"]:
                accounts.add(w3.to_checksum_address(tx["to"]))

    return sorted(accounts), latest


def main():
    w3 = connect()
    coin = load_coin_contract(w3)

    REPORTS_DIR.mkdir(exist_ok=True)

    accounts, latest = collect_accounts_from_chain(w3)

    rows = []

    for account in accounts:
        vote_balance_raw = coin.functions.balanceOf(account).call()
        vote_balance = vote_balance_raw / TOKEN_UNIT
        eth_balance = w3.from_wei(w3.eth.get_balance(account), "ether")

        rows.append({
            "Account Address": account,
            "Voting Coin Balance": vote_balance,
            "ETH Balance": eth_balance
        })

    csv_path = REPORTS_DIR / "balance_snapshot.csv"

    with csv_path.open(mode="w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "Account Address",
                "Voting Coin Balance",
                "ETH Balance"
            ]
        )
        writer.writeheader()
        writer.writerows(rows)

    lines = []
    lines.append("========== BALANCE SNAPSHOT EXPORTER ==========")
    lines.append(f"Blocks Scanned: 0 -> {latest}")
    lines.append(f"Total Accounts: {len(rows)}")
    lines.append("-" * 90)
    lines.append(f"{'Account Address':<44}{'Voting Coin Balance':<25}{'ETH Balance'}")
    lines.append("-" * 90)

    for row in rows:
        lines.append(
            f"{row['Account Address']:<44}"
            f"{str(row['Voting Coin Balance']):<25}"
            f"{row['ETH Balance']}"
        )

    output = "\n".join(lines)
    txt_path = REPORTS_DIR / "balance_snapshot_report.txt"
    txt_path.write_text(output, encoding="utf-8")

    print(output)
    print(f"\nCSV saved to: {csv_path}")
    print(f"Text report saved to: {txt_path}")


if __name__ == "__main__":
    main()