import json
import sys
from pathlib import Path
from web3 import Web3

ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / "build"

GANACHE_URL = "http://127.0.0.1:7545"
ADMIN_PASSWORD = "admin123"
TOKEN_UNIT = 10 ** 18
MIN_VOTE_AMOUNT = 10 * TOKEN_UNIT


def connect():
    w3 = Web3(Web3.HTTPProvider(GANACHE_URL))

    if not w3.is_connected():
        print("❌ Error: Could not connect to Ganache.")
        print(f"Check that Ganache is running on: {GANACHE_URL}")
        sys.exit(1)

    return w3


def load_contracts(w3):
    addr_file = BUILD_DIR / "contract_addresses.json"
    core_abi_file = BUILD_DIR / "VotingCore_abi.json"
    coin_abi_file = BUILD_DIR / "VotingCoin_abi.json"

    if not addr_file.exists():
        print("❌ contract_addresses.json not found. Run deploy_setup.py first.")
        sys.exit(1)

    addrs = json.loads(addr_file.read_text(encoding="utf-8"))
    core_abi = json.loads(core_abi_file.read_text(encoding="utf-8"))
    coin_abi = json.loads(coin_abi_file.read_text(encoding="utf-8"))

    core = w3.eth.contract(address=addrs["VotingCore"], abi=core_abi)
    coin = w3.eth.contract(address=addrs["VotingCoin"], abi=coin_abi)

    return core, coin, addrs


def select_account(w3, admin_addr):
    accounts = w3.eth.accounts

    print("\n=== Available Accounts ===")
    for i, acc in enumerate(accounts):
        role = "ADMIN" if acc.lower() == admin_addr.lower() else "USER"
        print(f"{i}: {acc} ({role})")

    while True:
        try:
            choice = int(input("Select account index: "))
            if 0 <= choice < len(accounts):
                selected = accounts[choice]
                role = "ADMIN" if selected.lower() == admin_addr.lower() else "USER"
                return selected, role
        except ValueError:
            pass

        print("❌ Invalid selection. Try again.")


def format_vote(amount_wei):
    return amount_wei / TOKEN_UNIT


def wait_tx(w3, tx_hash):
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

    if receipt.status != 1:
        raise RuntimeError("Transaction reverted")

    return receipt


def show_balance(w3, coin):
    addr = input("Enter address: ").strip()

    if not w3.is_address(addr):
        print("❌ Invalid address.")
        return

    try:
        coin_balance = coin.functions.balanceOf(addr).call()
        eth_balance = w3.eth.get_balance(addr)

        print("\n---------------- BALANCE ----------------")
        print(f"Address             : {addr}")
        print(f"Voting Coin Balance : {format_vote(coin_balance)} VOTE")
        print(f"ETH Balance         : {w3.from_wei(eth_balance, 'ether')} ETH")
        print("-----------------------------------------")

    except Exception as e:
        print(f"❌ Error: {e}")


def view_results(core):
    try:
        count = core.functions.candidateCount().call()
        total_votes = core.functions.totalVotes().call()

        print("\n------------- VOTING RESULTS -------------")
        print(f"Total Candidates: {count}")
        print(f"Total Votes     : {total_votes}")
        print("------------------------------------------")
        print(f"{'ID':<5}{'Candidate':<25}{'Votes':<10}")
        print("-" * 40)

        for i in range(count):
            name, votes = core.functions.getCandidate(i).call()
            print(f"{i:<5}{name:<25}{votes:<10}")

        print("-" * 40)

    except Exception as e:
        print(f"❌ Error: {e}")


def personal_activity_history(w3, target_address):
    if not w3.is_address(target_address):
        print("❌ Invalid address.")
        return

    latest = w3.eth.block_number
    rows = []

    for block_number in range(0, latest + 1):
        block = w3.eth.get_block(block_number, full_transactions=True)

        for tx in block.transactions:
            tx_from = tx["from"]
            tx_to = tx["to"]

            if tx_from and tx_from.lower() == target_address.lower():
                action = "Sent Transaction"
            elif tx_to and tx_to.lower() == target_address.lower():
                action = "Received Transaction"
            else:
                continue

            rows.append({
                "block": block_number,
                "action": action,
                "value": w3.from_wei(tx["value"], "ether"),
                "hash": tx["hash"].hex()
            })

    print("\n---------------- PERSONAL ACTIVITY HISTORY ----------------")
    print(f"Address: {target_address}")
    print(f"{'Block':<10}{'Action':<25}{'ETH Value':<15}{'Tx Hash'}")
    print("-" * 100)

    if not rows:
        print("No blockchain activity found for this address.")
    else:
        for row in rows:
            print(f"{row['block']:<10}{row['action']:<25}{str(row['value']):<15}{row['hash']}")

    print("-" * 100)


def register_user(w3, core, current_user):
    try:
        if core.functions.registered(current_user).call():
            print("⚠️ This wallet is already registered.")
            return

        name = input("Enter display name: ").strip()

        if not name:
            print("❌ Name cannot be empty.")
            return

        tx = core.functions.registerUser(name).transact({"from": current_user})
        wait_tx(w3, tx)

        print("✅ Registered successfully.")

    except Exception as e:
        print(f"❌ Error: {e}")


def vote(w3, core, coin, addresses, current_user):
    try:
        if not core.functions.registered(current_user).call():
            print("❌ You must register first.")
            return

        if core.functions.hasVoted(current_user).call():
            print("❌ This wallet has already voted.")
            return

        balance = coin.functions.balanceOf(current_user).call()

        if balance < MIN_VOTE_AMOUNT:
            print(f"❌ You need at least 10 VOTE to vote. Current balance: {format_vote(balance)} VOTE")
            return

        count = core.functions.candidateCount().call()

        if count == 0:
            print("❌ No candidates available.")
            return

        print("\nCandidates:")
        for i in range(count):
            name, votes = core.functions.getCandidate(i).call()
            print(f"{i}: {name} | Votes: {votes}")

        cid = int(input("Candidate ID: "))

        print("Approving 10 VOTE...")
        approve_tx = coin.functions.approve(addresses["VotingCore"], MIN_VOTE_AMOUNT).transact({
            "from": current_user
        })
        wait_tx(w3, approve_tx)

        print("Sending vote...")
        vote_tx = core.functions.vote(cid).transact({
            "from": current_user
        })
        wait_tx(w3, vote_tx)

        print("✅ Vote successful. 10 VOTE deducted.")

    except Exception as e:
        print(f"❌ Error: {e}")


def main():
    w3 = connect()
    core, coin, addresses = load_contracts(w3)

    admin_addr = core.functions.getAdmin().call()
    current_user, role = select_account(w3, admin_addr)

    while True:
        try:
            is_registered = core.functions.registered(current_user).call()
            user_name = core.functions.userNames(current_user).call() if is_registered else ""
            paused = core.functions.paused().call()
        except Exception:
            user_name = ""
            paused = False

        admin_addr = core.functions.getAdmin().call()
        role = "ADMIN" if current_user.lower() == admin_addr.lower() else "USER"

        print("\n==============================")
        print(" Safe Voting Blockchain System")
        print("==============================")
        print(f"User   : {user_name if user_name else 'Not Registered'}")
        print(f"Address: {current_user}")
        print(f"Role   : {role}")
        print(f"Paused : {paused}")
        print("==============================")
        print("1. Register")
        print("2. Vote")
        print("3. View Results")
        print("4. Check Coin + ETH Balance")
        print("5. Personal Activity History")
        print("6. Switch Account")
        print("7. Hidden Admin Menu")
        print("0. Exit")

        choice = input("Choice: ").strip()

        if choice == "1":
            register_user(w3, core, current_user)

        elif choice == "2":
            vote(w3, core, coin, addresses, current_user)

        elif choice == "3":
            view_results(core)

        elif choice == "4":
            show_balance(w3, coin)

        elif choice == "5":
            addr = input("Enter address to scan: ").strip()
            personal_activity_history(w3, addr)

        elif choice == "6":
            current_user, role = select_account(w3, admin_addr)

        elif choice == "7":
            pwd = input("Enter Admin Password: ").strip()

            if pwd != ADMIN_PASSWORD:
                print("❌ Wrong password.")
                continue

            if current_user.lower() != admin_addr.lower():
                print("❌ Access denied. Selected wallet is not the current admin.")
                continue

            admin_loop(w3, core, coin, current_user)

        elif choice == "0":
            print("👋 Exiting...")
            break

        else:
            print("❌ Invalid choice.")


def admin_loop(w3, core, coin, admin):
    while True:
        print("\n======= ADMIN PANEL =======")
        print("1. Add Candidate")
        print("2. Update Candidate")
        print("3. Batch Add Candidates")
        print("4. Batch Update Candidates")
        print("5. Mint Voting Coins")
        print("6. Pause System")
        print("7. Resume System")
        print("8. Transfer Core Ownership")
        print("9. Back")

        c = input("Choice: ").strip()

        try:
            if c == "1":
                name = input("Candidate Name: ").strip()
                tx = core.functions.addCandidate(name).transact({"from": admin})
                wait_tx(w3, tx)
                print("✅ Candidate added.")

            elif c == "2":
                cid = int(input("Candidate ID: "))
                new_name = input("New Candidate Name: ").strip()
                tx = core.functions.updateCandidate(cid, new_name).transact({"from": admin})
                wait_tx(w3, tx)
                print("✅ Candidate updated.")

            elif c == "3":
                names = input("Names comma separated: ").split(",")
                names = [n.strip() for n in names if n.strip()]

                tx = core.functions.addCandidatesBatch(names).transact({
                    "from": admin,
                    "gas": 900000
                })
                wait_tx(w3, tx)
                print("✅ Batch candidates added.")

            elif c == "4":
                ids_raw = input("IDs comma separated: ").split(",")
                names_raw = input("New names comma separated: ").split(",")

                ids = [int(x.strip()) for x in ids_raw if x.strip()]
                names = [x.strip() for x in names_raw if x.strip()]

                tx = core.functions.updateCandidatesBatch(ids, names).transact({
                    "from": admin,
                    "gas": 900000
                })
                wait_tx(w3, tx)
                print("✅ Batch candidates updated.")

            elif c == "5":
                receiver = input("Receiver address: ").strip()
                amount = float(input("Amount in VOTE: "))
                amount_wei = int(amount * TOKEN_UNIT)

                tx = coin.functions.mint(receiver, amount_wei).transact({"from": admin})
                wait_tx(w3, tx)
                print("✅ Coins minted.")

            elif c == "6":
                tx = core.functions.pause().transact({"from": admin})
                wait_tx(w3, tx)
                print("⏸️ System paused.")

            elif c == "7":
                tx = core.functions.resume().transact({"from": admin})
                wait_tx(w3, tx)
                print("▶️ System resumed.")

            elif c == "8":
                new_admin = input("New admin address: ").strip()
                tx = core.functions.transferOwnership(new_admin).transact({"from": admin})
                wait_tx(w3, tx)
                print("✅ Core ownership transferred.")

            elif c == "9":
                break

            else:
                print("❌ Invalid choice.")

        except Exception as e:
            print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()