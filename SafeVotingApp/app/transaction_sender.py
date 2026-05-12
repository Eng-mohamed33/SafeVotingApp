from typing import Any, Dict
from web3 import Web3


TOKEN_UNIT = 10 ** 18
MIN_VOTE_AMOUNT = 10 * TOKEN_UNIT


def send_transaction_safely(w3: Web3, function_call, sender: str, gas: int = 500000) -> Dict[str, Any]:
    try:
        tx_hash = function_call.transact({
            "from": sender,
            "gas": gas
        })

        receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

        if receipt.status == 1:
            return {
                "success": True,
                "tx": tx_hash.hex(),
                "block": receipt.blockNumber,
                "gasUsed": receipt.gasUsed
            }

        return {
            "success": False,
            "tx": tx_hash.hex(),
            "error": "Transaction reverted"
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def approve_vote_coin(w3: Web3, coin, core_address: str, sender: str) -> Dict[str, Any]:
    return send_transaction_safely(
        w3,
        coin.functions.approve(core_address, MIN_VOTE_AMOUNT),
        sender
    )


def send_vote_transaction(core, sender: str, candidate_id: int) -> Dict[str, Any]:
    return send_transaction_safely(
        core.w3,
        core.functions.vote(candidate_id),
        sender
    )


def send_register_transaction(core, sender: str, name: str) -> Dict[str, Any]:
    return send_transaction_safely(
        core.w3,
        core.functions.registerUser(name),
        sender
    )


def send_add_candidate_transaction(core, admin: str, name: str) -> Dict[str, Any]:
    return send_transaction_safely(
        core.w3,
        core.functions.addCandidate(name),
        admin
    )


def send_update_candidate_transaction(core, admin: str, candidate_id: int, new_name: str) -> Dict[str, Any]:
    return send_transaction_safely(
        core.w3,
        core.functions.updateCandidate(candidate_id, new_name),
        admin
    )


def send_batch_add_candidates_transaction(core, admin: str, names: list[str]) -> Dict[str, Any]:
    return send_transaction_safely(
        core.w3,
        core.functions.addCandidatesBatch(names),
        admin,
        gas=900000
    )


def send_batch_update_candidates_transaction(core, admin: str, ids: list[int], names: list[str]) -> Dict[str, Any]:
    return send_transaction_safely(
        core.w3,
        core.functions.updateCandidatesBatch(ids, names),
        admin,
        gas=900000
    )


def send_mint_transaction(coin, admin: str, receiver: str, amount_wei: int) -> Dict[str, Any]:
    return send_transaction_safely(
        coin.w3,
        coin.functions.mint(receiver, amount_wei),
        admin
    )


def send_pause_transaction(core, admin: str) -> Dict[str, Any]:
    return send_transaction_safely(
        core.w3,
        core.functions.pause(),
        admin
    )


def send_resume_transaction(core, admin: str) -> Dict[str, Any]:
    return send_transaction_safely(
        core.w3,
        core.functions.resume(),
        admin
    )


def send_transfer_ownership_transaction(core, admin: str, new_admin: str) -> Dict[str, Any]:
    return send_transaction_safely(
        core.w3,
        core.functions.transferOwnership(new_admin),
        admin
    )