# SafeVotingApp

SafeVotingApp is a blockchain-based voting DApp built for a Technologies of Cryptocurrencies final project.

The project uses:

- Solidity smart contracts
- Custom ERC-20 token: `VotingCoin`
- Python
- web3.py
- Ganache
- Terminal App
- Optional GUI App using Streamlit
- Blockchain scanning scripts for reports, testing, alerts, and snapshots

---

## 1. Project Overview

SafeVotingApp is a secure voting system where votes are stored on blockchain and cannot be faked or deleted.

The system has two roles:

### Normal User

Normal users can:

- Register with a display name
- View candidates
- Vote once only
- Check Voting Coin balance and ETH balance
- View personal blockchain activity history

### Admin

The Admin can:

- Add candidates
- Update candidates
- Add candidates in batch
- Update candidates in batch
- Mint Voting Coin
- Pause the system
- Resume the system
- Transfer ownership
- View reports and analytics

Security is enforced inside the smart contracts using:

- `onlyOwner`
- `whenNotPaused`
- `require`

---

## 2. Folder Structure

```text
SafeVotingApp/
│
├── contracts/
│   ├── VotingCore.sol
│   └── VotingCoin.sol
│
├── app/
│   ├── terminal_app.py
│   ├── gui_app.py
│   └── transaction_sender.py
│
├── scripts/
│   ├── deploy_setup.py
│   ├── admin_dashboard.py
│   ├── history_report.py
│   ├── balance_snapshot.py
│   ├── live_alert.py
│   ├── security_test.py
│   └── ownership_transfer_test.py
│
├── build/
│   ├── contract_addresses.json
│   ├── VotingCore_abi.json
│   ├── VotingCoin_abi.json
│   ├── VotingCore_bytecode.txt
│   └── VotingCoin_bytecode.txt
│
├── reports/
│   ├── admin_dashboard_report.txt
│   ├── voting_history_report.txt
│   ├── activity_history_report.txt
│   ├── balance_snapshot.csv
│   └── balance_snapshot_report.txt
│
└── README.md
````

---

## 3. Requirements

Install the following:

* Python 3.10 or later
* Ganache
* VS Code or any code editor

Install Python packages:

```bash
pip install web3 py-solc-x streamlit
```

---

## 4. Ganache Setup

Open Ganache and make sure the RPC Server is:

```text
http://127.0.0.1:7545
```

This project is configured to use:

```python
GANACHE_URL = "http://127.0.0.1:7545"
```

Keep Ganache open while running the project.

---

# 5. First-Time Run

Use these steps when opening the project for the first time or after changing Solidity contracts.

## Step 1: Open Terminal in Project Folder

Go inside the project folder:

```bash
cd SafeVotingApp
```

## Step 2: Make Sure Ganache Is Running

Open Ganache and confirm:

```text
RPC Server: HTTP://127.0.0.1:7545
```
ganache --port 7545

## Step 3: Deploy Contracts and Setup Sample Data

Run:

```bash
python scripts/deploy_setup.py
```

This script will:

* Compile `VotingCoin.sol`
* Compile `VotingCore.sol`
* Deploy both contracts to Ganache
* Save ABI files and contract addresses inside `build/`
* Add sample candidates
* Mint 10 VOTE coins to sample users
* Create a deployment setup report

Expected result:

```text
Setup completed successfully.
```

## Step 4: Run Security Test

```bash
python scripts/security_test.py
```

Expected final result:

```text
FINAL RESULT: PASS
```

## Step 5: Run Terminal App

```bash
python app/terminal_app.py
```

Default Admin Password:

```text
admin123
```

---

# 6. Normal Daily Run

Use these steps every time you open the project again without changing the Solidity contracts.

## Step 1: Open Ganache

Make sure Ganache is open on:

```text
http://127.0.0.1:7545
```

## Step 2: Open Terminal in Project Folder

```bash
cd SafeVotingApp
```

## Step 3: Run the Terminal App

```bash
python app/terminal_app.py
```

Do not run `deploy_setup.py` every time unless you want to redeploy fresh contracts and reset the project data.

---

# 7. When Should I Run `deploy_setup.py` Again?

Run this command again only if:

* You changed `VotingCore.sol`
* You changed `VotingCoin.sol`
* You restarted Ganache and lost the blockchain state
* `contract_addresses.json` is missing
* The app says contract address not found
* You want to reset the project with fresh sample data

Command:

```bash
python scripts/deploy_setup.py
```

---

## 8. Terminal App Menu

Run:

```bash
python app/terminal_app.py
```

Main menu:

```text
1. Register
2. Vote
3. View Results
4. Check Coin + ETH Balance
5. Personal Activity History
6. Switch Account
7. Hidden Admin Menu
0. Exit
```

---

## 9. Normal User Guide

### Register

The user enters a display name. The name is saved on-chain using:

```solidity
mapping(address => string) public userNames;
```

Each wallet can register once only.

### Vote

Voting requires:

* User must be registered
* User must not have voted before
* User must have at least 10 VOTE coins
* System must not be paused

Voting uses:

```solidity
approve()
vote()
```

The vote deducts:

```text
10 VOTE
```

### View Results

Displays:

* Candidate ID
* Candidate name
* Vote count
* Total votes

### Check Balance

Shows:

* Voting Coin balance
* ETH balance

### Personal Activity History

Scans blockchain blocks and shows activity for a selected address.

---

## 10. Admin Guide

Open the hidden admin menu from the terminal app.

Admin password:

```text
admin123
```

The selected wallet must also be the current admin wallet.

Admin menu:

```text
1. Add Candidate
2. Update Candidate
3. Batch Add Candidates
4. Batch Update Candidates
5. Mint Voting Coins
6. Pause System
7. Resume System
8. Transfer Core Ownership
9. Back
```

---

## 11. GUI App

The GUI is optional bonus.

Run:

```bash
streamlit run app/gui_app.py
```

The GUI includes:

* User registration
* Voting
* Candidate table
* Balance checking
* Admin panel
* Minting coins
* Pause and resume
* Reports
* System status

---

## 12. Scripts

### Deploy and Setup

```bash
python scripts/deploy_setup.py
```

Compiles and deploys contracts, adds sample candidates, and mints sample coins.

### Admin Dashboard

```bash
python scripts/admin_dashboard.py
```

Shows:

* Total candidates
* Total votes
* Total coins minted
* Total contract transactions
* Top 3 active addresses
* Candidate summary

Saves:

```text
reports/admin_dashboard_report.txt
```

### History Report

```bash
python scripts/history_report.py
```

Generates:

```text
reports/voting_history_report.txt
reports/activity_history_report.txt
```

### Balance Snapshot

```bash
python scripts/balance_snapshot.py
```

Scans blockchain accounts and exports:

```text
reports/balance_snapshot.csv
reports/balance_snapshot_report.txt
```

### Live Alert System

```bash
python scripts/live_alert.py
```

Prints this message whenever a new vote happens:

```text
ALERT: A new vote just happened!
```

### Security Test

```bash
python scripts/security_test.py
```

Tests that a normal user cannot perform admin actions.

Expected:

```text
FINAL RESULT: PASS
```

### Ownership Transfer Test

```bash
python scripts/ownership_transfer_test.py
```

Tests:

1. Original admin can perform admin action
2. Ownership transfers to second account
3. Old admin is blocked
4. New admin can perform admin action

Expected:

```text
FINAL RESULT: PASS
```

---

## 13. Recommended Full Demo Order

Use this order when presenting the project:

```bash
python scripts/deploy_setup.py
python scripts/security_test.py
python app/terminal_app.py
```

Inside the terminal app:

1. Select a normal user account
2. Register
3. Vote
4. View results
5. Check balance
6. View personal activity history
7. Switch to admin account
8. Open hidden admin menu
9. Add candidate
10. Batch add candidates
11. Pause system
12. Try voting while paused
13. Resume system

Then run:

```bash
python scripts/admin_dashboard.py
python scripts/history_report.py
python scripts/balance_snapshot.py
python scripts/ownership_transfer_test.py
```

For live alerts:

Open one terminal:

```bash
python scripts/live_alert.py
```

Open another terminal and vote using:

```bash
python app/terminal_app.py
```

---

## 14. Smart Contracts

### VotingCoin.sol

Implements a simple ERC-20 style token.

Includes:

* `name`
* `symbol`
* `decimals`
* `totalSupply`
* `balanceOf`
* `allowance`
* `approve`
* `transfer`
* `transferFrom`
* `mint`
* `onlyOwner`
* `transferOwnership`
* `getAdmin`

Only the admin can mint new coins.

### VotingCore.sol

Handles the voting system.

Includes:

* Candidate storage
* Add candidate
* Update candidate
* Batch add candidates
* Batch update candidates
* User registration
* Vote once only
* Pause and resume
* Ownership transfer
* Vote count
* Transaction count
* `onlyOwner`
* `whenNotPaused`

---

## 15. Common Errors and Fixes

### Error: Could not connect to Ganache

Fix:

* Open Ganache
* Confirm RPC Server is `http://127.0.0.1:7545`
* Keep Ganache running

### Error: contract_addresses.json not found

Fix:

```bash
python scripts/deploy_setup.py
```

### Error: Transaction reverted

Possible reasons:

* User is not registered
* User already voted
* User does not have 10 VOTE
* System is paused
* Selected wallet is not admin
* Candidate ID is invalid

### Error: Admin access denied

Fix:

* Select the current admin wallet
* Enter password:

```text
admin123
```

### Error: Port already in use

Only use this command if you intentionally want to stop a process using port 8545:

```powershell
Stop-Process -Id (Get-NetTCPConnection -LocalPort 8545).OwningProcess -Force
```

Note: This project currently uses port `7545`, so normally you do not need this command.

---

## 16. Final Submission Checklist

Before submission, make sure these are included:

* `contracts/VotingCore.sol`
* `contracts/VotingCoin.sol`
* `app/terminal_app.py`
* `app/gui_app.py`
* `app/transaction_sender.py`
* all files inside `scripts/`
* generated ABI files inside `build/`
* generated reports inside `reports/`
* this `README.md`
* screenshots showing deployment, terminal app, voting, admin menu, reports, and tests

---

## 17. Final Notes

* The main required app is terminal-based.
* The GUI is included as bonus.
* All voting and admin rules are enforced by Solidity contracts.
* Reports scan real blockchain blocks from Ganache.
* The project uses no external blockchain framework beyond `web3.py`, `py-solc-x`, and standard Solidity.

