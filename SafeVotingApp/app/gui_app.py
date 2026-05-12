import json
import sys
from pathlib import Path

import streamlit as st
from web3 import Web3

CURRENT_DIR = Path(__file__).resolve().parent
ROOT = CURRENT_DIR.parents[0]
BUILD_DIR = ROOT / "build"

sys.path.append(str(CURRENT_DIR))

from transaction_sender import (
    approve_vote_coin,
    send_add_candidate_transaction,
    send_batch_add_candidates_transaction,
    send_batch_update_candidates_transaction,
    send_mint_transaction,
    send_pause_transaction,
    send_register_transaction,
    send_resume_transaction,
    send_transfer_ownership_transaction,
    send_update_candidate_transaction,
    send_vote_transaction,
)

GANACHE_URL = "http://127.0.0.1:7545"
TOKEN_UNIT = 10 ** 18
MIN_VOTE_AMOUNT = 10 * TOKEN_UNIT
ADMIN_PASSWORD = "admin123"


def load_json(path: Path):
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_resource
def connect():
    w3 = Web3(Web3.HTTPProvider(GANACHE_URL))

    if not w3.is_connected():
        return None, None, None, None

    addresses = load_json(BUILD_DIR / "contract_addresses.json")
    core_abi = load_json(BUILD_DIR / "VotingCore_abi.json")
    coin_abi = load_json(BUILD_DIR / "VotingCoin_abi.json")

    if not addresses or not core_abi or not coin_abi:
        return w3, None, None, addresses

    core = w3.eth.contract(address=addresses["VotingCore"], abi=core_abi)
    coin = w3.eth.contract(address=addresses["VotingCoin"], abi=coin_abi)

    return w3, core, coin, addresses


def candidate_rows(core):
    rows = []

    try:
        count = core.functions.candidateCount().call()

        for i in range(count):
            name, votes = core.functions.getCandidate(i).call()
            rows.append({
                "ID": i,
                "Name": name,
                "Votes": votes
            })

    except Exception:
        pass

    return rows


def scan_address_history(w3, address):
    rows = []

    if not w3.is_address(address):
        return rows

    latest = w3.eth.block_number

    for block_number in range(0, latest + 1):
        block = w3.eth.get_block(block_number, full_transactions=True)

        for tx in block.transactions:
            tx_from = tx["from"]
            tx_to = tx["to"]

            if tx_from and tx_from.lower() == address.lower():
                action = "Sent Transaction"
            elif tx_to and tx_to.lower() == address.lower():
                action = "Received Transaction"
            else:
                continue

            rows.append({
                "Block": block_number,
                "Action": action,
                "ETH Value": str(w3.from_wei(tx["value"], "ether")),
                "Tx Hash": tx["hash"].hex()
            })

    return rows


def scan_all_accounts(w3):
    accounts = set(w3.eth.accounts)

    latest = w3.eth.block_number

    for block_number in range(0, latest + 1):
        block = w3.eth.get_block(block_number, full_transactions=True)

        for tx in block.transactions:
            if tx["from"]:
                accounts.add(tx["from"])
            if tx["to"]:
                accounts.add(tx["to"])

    return sorted(accounts)


st.set_page_config(page_title="Safe Voting App", layout="wide")
st.title("🛡️ Safe Voting App — Blockchain DApp")

w3, core, coin, addresses = connect()

if not w3 or not w3.is_connected():
    st.error(f"❌ Could not connect to Ganache on {GANACHE_URL}")
    st.stop()

if not core or not coin or not addresses:
    st.error("❌ Contract files are missing. Run scripts/deploy_setup.py first.")
    st.stop()

accounts = w3.eth.accounts
wallet = st.sidebar.selectbox("Select Wallet Address", accounts)

admin_address = core.functions.getAdmin().call()
is_admin_wallet = wallet.lower() == admin_address.lower()
paused = core.functions.paused().call()

st.sidebar.divider()
st.sidebar.write(f"Latest Block: `{w3.eth.block_number}`")
st.sidebar.write(f"Current Admin: `{admin_address}`")
st.sidebar.write(f"System Paused: `{paused}`")

user_tab, admin_tab, reports_tab, status_tab = st.tabs([
    "👤 User Panel",
    "🔑 Admin Panel",
    "📊 Reports",
    "⚙️ System Status"
])

with user_tab:
    st.subheader("User Interaction")

    is_registered = core.functions.registered(wallet).call()

    if is_registered:
        user_name = core.functions.userNames(wallet).call()
        st.success(f"Welcome back, **{user_name}**")
    else:
        st.warning("Wallet is not registered.")
        reg_name = st.text_input("Enter your display name")

        if st.button("Register"):
            result = send_register_transaction(core, wallet, reg_name)

            if result.get("success"):
                st.success("✅ Registered successfully.")
                st.cache_resource.clear()
                st.rerun()
            else:
                st.error(result.get("error"))

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Candidates")
        rows = candidate_rows(core)

        if rows:
            st.table(rows)
        else:
            st.info("No candidates available.")

    with col2:
        st.subheader("Cast Vote")

        balance = coin.functions.balanceOf(wallet).call()
        eth_balance = w3.eth.get_balance(wallet)

        st.info(f"Voting Coin Balance: **{balance / TOKEN_UNIT} VOTE**")
        st.info(f"ETH Balance: **{w3.from_wei(eth_balance, 'ether')} ETH**")

        rows = candidate_rows(core)

        if rows:
            selected = st.selectbox(
                "Select Candidate",
                rows,
                format_func=lambda x: f"{x['ID']} - {x['Name']}"
            )

            if st.button("Submit Vote"):
                if paused:
                    st.error("❌ Voting is paused.")
                elif balance < MIN_VOTE_AMOUNT:
                    st.error("❌ You need at least 10 VOTE to vote.")
                else:
                    with st.spinner("Approving 10 VOTE..."):
                        approve_result = approve_vote_coin(
                            w3,
                            coin,
                            addresses["VotingCore"],
                            wallet
                        )

                    if not approve_result.get("success"):
                        st.error(f"❌ Approval failed: {approve_result.get('error')}")
                    else:
                        with st.spinner("Sending vote transaction..."):
                            vote_result = send_vote_transaction(core, wallet, int(selected["ID"]))

                        if vote_result.get("success"):
                            st.success("✅ Vote submitted successfully.")
                            st.cache_resource.clear()
                            st.rerun()
                        else:
                            st.error(f"❌ Vote failed: {vote_result.get('error')}")
        else\
            st.info("Voting unavailable because there are no candidates.")

    st.divider()
    st.subheader("Personal Activity History")

    history_address = st.text_input("Address to scan", value=wallet)

    if st.button("Scan Address History"):
        history = scan_address_history(w3, history_address)

        if history:
            st.table(history)
        else:
            st.info("No activity found for this address.")

with admin_tab:
    st.subheader("Administrative Controls")

    admin_pass = st.text_input("Enter Admin Password", type="password")

    if admin_pass == ADMIN_PASSWORD and is_admin_wallet:
        st.success("Admin access verified.")

        add_col, update_col = st.columns(2)

        with add_col:
            st.write("### Add Candidate")
            new_candidate = st.text_input("New Candidate Name")

            if st.button("Add Candidate"):
                result = send_add_candidate_transaction(core, wallet, new_candidate)

                if result.get("success"):
                    st.success("✅ Candidate added.")
                    st.cache_resource.clear()
                    st.rerun()
                else:
                    st.error(result.get("error"))

        with update_col:
            st.write("### Update Candidate")
            candidate_id = st.number_input("Candidate ID", min_value=0, step=1)
            new_name = st.text_input("Updated Candidate Name")

            if st.button("Update Candidate"):
                result = send_update_candidate_transaction(core, wallet, int(candidate_id), new_name)

                if result.get("success"):
                    st.success("✅ Candidate updated.")
                    st.cache_resource.clear()
                    st.rerun()
                else:
                    st.error(result.get("error"))

        st.divider()

        batch_add_col, batch_update_col = st.columns(2)

        with batch_add_col:
            st.write("### Batch Add Candidates")
            batch_names = st.text_area("Candidate names, one per line")

            if st.button("Batch Add"):
                names = [x.strip() for x in batch_names.splitlines() if x.strip()]
                result = send_batch_add_candidates_transaction(core, wallet, names)

                if result.get("success"):
                    st.success("✅ Batch candidates added.")
                    st.cache_resource.clear()
                    st.rerun()
                else:
                    st.error(result.get("error"))

        with batch_update_col:
            st.write("### Batch Update Candidates")
            ids_text = st.text_input("IDs comma separated, example: 0,1,2")
            names_text = st.text_area("New names, one per line")

            if st.button("Batch Update"):
                try:
                    ids = [int(x.strip()) for x in ids_text.split(",") if x.strip()]
                    names = [x.strip() for x in names_text.splitlines() if x.strip()]

                    result = send_batch_update_candidates_transaction(core, wallet, ids, names)

                    if result.get("success"):
                        st.success("✅ Batch candidates updated.")
                        st.cache_resource.clear()
                        st.rerun()
                    else:
                        st.error(result.get("error"))

                except Exception as e:
                    st.error(str(e))

        st.divider()

        mint_col, pause_col, own_col = st.columns(3)

        with mint_col:
            st.write("### Mint Voting Coins")
            target_user = st.text_input("Receiver Address", value=wallet)
            amount = st.number_input("Amount in VOTE", min_value=1.0, value=10.0, step=1.0)

            if st.button("Mint Coins"):
                amount_wei = int(amount * TOKEN_UNIT)
                result = send_mint_transaction(coin, wallet, target_user, amount_wei)

                if result.get("success"):
                    st.success(f"✅ Minted {amount} VOTE.")
                    st.cache_resource.clear()
                else:
                    st.error(result.get("error"))

        with pause_col:
            st.write("### Emergency Stop")

            if st.button("Pause System"):
                result = send_pause_transaction(core, wallet)

                if result.get("success"):
                    st.success("⏸️ System paused.")
                    st.cache_resource.clear()
                    st.rerun()
                else:
                    st.error(result.get("error"))

            if st.button("Resume System"):
                result = send_resume_transaction(core, wallet)

                if result.get("success"):
                    st.success("▶️ System resumed.")
                    st.cache_resource.clear()
                    st.rerun()
                else:
                    st.error(result.get("error"))

        with own_col:
            st.write("### Transfer Ownership")
            new_admin = st.text_input("New Admin Address")

            if st.button("Transfer Core Ownership"):
                result = send_transfer_ownership_transaction(core, wallet, new_admin)

                if result.get("success"):
                    st.success("✅ Ownership transferred.")
                    st.cache_resource.clear()
                    st.rerun()
                else:
                    st.error(result.get("error"))

    elif admin_pass == ADMIN_PASSWORD and not is_admin_wallet:
        st.error("❌ This selected wallet is not the current admin wallet.")
    else:
        st.info("Enter the admin password and select the admin wallet.")

with reports_tab:
    st.subheader("Audit & Reports")

    st.write("### Candidate Vote Report")
    st.table(candidate_rows(core))

    st.divider()

    st.write("### Balance Snapshot")
    if st.button("Generate Balance Snapshot"):
        snapshot = []

        for account in scan_all_accounts(w3):
            snapshot.append({
                "Account Address": account,
                "Voting Coin Balance": coin.functions.balanceOf(account).call() / TOKEN_UNIT,
                "ETH Balance": str(w3.from_wei(w3.eth.get_balance(account), "ether"))
            })

        st.table(snapshot)

with status_tab:
    st.subheader("System Status")

    status = {
        "Connection": "Active",
        "Ganache URL": GANACHE_URL,
        "Latest Block": w3.eth.block_number,
        "Core Contract": addresses["VotingCore"],
        "Coin Contract": addresses["VotingCoin"],
        "Admin Address": core.functions.getAdmin().call(),
        "Selected Wallet": wallet,
        "System Paused": core.functions.paused().call(),
        "Candidate Count": core.functions.candidateCount().call(),
        "Total Votes": core.functions.totalVotes().call(),
        "Total Core Transactions": core.functions.totalTransactions().call(),
        "Selected Wallet VOTE Balance": coin.functions.balanceOf(wallet).call() / TOKEN_UNIT,
        "Selected Wallet ETH Balance": str(w3.from_wei(w3.eth.get_balance(wallet), "ether"))
    }

    st.json(status)