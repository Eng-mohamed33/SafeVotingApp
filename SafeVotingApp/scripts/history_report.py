import json
from pathlib import Path

from web3 import Web3

ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / "build"
REPORTS_DIR = ROOT / "reports"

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

    return addresses, core, coin


def build_vote_report(w3, core):
    latest = w3.eth.block_number
    total_candidates = core.functions.candidateCount().call()

    lines = []
    lines.append("========== DATA HISTORY REPORT ==========")
    lines.append("Report Type: Candidate Vote Tally")
    lines.append(f"Blocks Scanned: 0 -> {latest}")
    lines.append("-" * 60)
    lines.append(f"{'Candidate ID':<15}{'Candidate Name':<25}{'Vote Count':<12}")
    lines.append("-" * 60)

    if total_candidates == 0:
        lines.append("No candidates found.")
    else:
        for candidate_id in range(total_candidates):
            name, vote_count = core.functions.getCandidate(candidate_id).call()
            lines.append(f"{candidate_id:<15}{name:<25}{vote_count:<12}")

    lines.append("-" * 60)
    lines.append(f"Total Votes: {core.functions.totalVotes().call()}")
    lines.append("=" * 60)

    return "\n".join(lines)


def build_activity_report(w3, core, coin):
    latest = w3.eth.block_number
    lines = []

    lines.append("========== FULL BLOCKCHAIN ACTIVITY HISTORY ==========")
    lines.append(f"Blocks Scanned: 0 -> {latest}")
    lines.append("-" * 110)
    lines.append(f"{'Block':<8}{'Address':<44}{'Action':<22}{'Value'}")
    lines.append("-" * 110)

    reg_events = core.events.UserRegistered().get_logs(from_block=0, to_block=latest)
    vote_events = core.events.VoteCast().get_logs(from_block=0, to_block=latest)
    add_events = core.events.CandidateAdded().get_logs(from_block=0, to_block=latest)
    update_events = core.events.CandidateUpdated().get_logs(from_block=0, to_block=latest)
    transfer_events = coin.events.Transfer().get_logs(from_block=0, to_block=latest)

    activity_rows = []

    for event in reg_events:
        activity_rows.append((
            event.blockNumber,
            event.args.user,
            "REGISTER",
            event.args.name
        ))

    for event in vote_events:
        activity_rows.append((
            event.blockNumber,
            event.args.voter,
            "VOTE",
            f"Candidate {event.args.candidateId}"
        ))

    for event in add_events:
        activity_rows.append((
            event.blockNumber,
            "ADMIN",
            "ADD_CANDIDATE",
            f"{event.args.id}: {event.args.name}"
        ))

    for event in update_events:
        activity_rows.append((
            event.blockNumber,
            "ADMIN",
            "UPDATE_CANDIDATE",
            f"{event.args.id}: {event.args.oldName} -> {event.args.newName}"
        ))

    for event in transfer_events:
        from_addr = event.args["from"]
        to_addr = event.args["to"]
        value = event.args["amount"] if "amount" in event.args else event.args["value"]

        if int(from_addr, 16) == 0:
            action = "MINT"
            address = to_addr
        else:
            action = "TRANSFER"
            address = from_addr

        activity_rows.append((
            event.blockNumber,
            address,
            action,
            value
        ))

    activity_rows.sort(key=lambda row: row[0])

    if not activity_rows:
        lines.append("No activity found.")
    else:
        for block, address, action, value in activity_rows:
            lines.append(f"{block:<8}{address:<44}{action:<22}{value}")

    lines.append("-" * 110)
    lines.append("=" * 110)

    return "\n".join(lines)


def main():
    w3 = connect()
    _, core, coin = load_contracts(w3)

    vote_report = build_vote_report(w3, core)
    activity_report = build_activity_report(w3, core, coin)

    REPORTS_DIR.mkdir(exist_ok=True)

    vote_path = REPORTS_DIR / "voting_history_report.txt"
    activity_path = REPORTS_DIR / "activity_history_report.txt"

    vote_path.write_text(vote_report, encoding="utf-8")
    activity_path.write_text(activity_report, encoding="utf-8")

    print(vote_report)
    print("\n")
    print(activity_report)

    print(f"\nSaved vote report to: {vote_path}")
    print(f"Saved activity report to: {activity_path}")


if __name__ == "__main__":
    main()