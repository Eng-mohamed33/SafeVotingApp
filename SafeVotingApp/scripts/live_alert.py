import json
import time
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


def main():
    w3 = connect()
    core = load_core_contract(w3)

    last_block = w3.eth.block_number

    print("================================")
    print("        Live Alert System")
    print("================================")
    print(f"Ganache URL: {GANACHE_URL}")
    print(f"Listening for new vote events.")
    print(f"Current block: {last_block}")
    print("Press Ctrl+C to stop.")
    print("================================")

    try:
        while True:
            current_block = w3.eth.block_number

            if current_block > last_block:
                for block_number in range(last_block + 1, current_block + 1):
                    vote_events = core.events.VoteCast().get_logs(
                        from_block=block_number,
                        to_block=block_number
                    )

                    for event in vote_events:
                        print("ALERT: A new vote just happened!")
                        print(f"  Block        : {block_number}")
                        print(f"  Voter        : {event.args.voter}")
                        print(f"  Candidate ID : {event.args.candidateId}")
                        print(f"  Amount       : {event.args.amount}")
                        print("-" * 40)

                last_block = current_block

            time.sleep(2)

    except KeyboardInterrupt:
        print("\nLive alert stopped.")


if __name__ == "__main__":
    main()