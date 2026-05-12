// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

interface IVotingCoin {
    function balanceOf(address account) external view returns (uint256);
    function transferFrom(address sender, address recipient, uint256 amount) external returns (bool);
}

contract VotingCore {
    address public admin;
    bool public paused;
    uint256 public candidateCount;
    uint256 public totalVotes;
    uint256 public totalTransactions;

    IVotingCoin public votingCoin;

    uint256 public constant MIN_VOTE_AMOUNT = 10 * 10 ** 18;

    struct Candidate {
        uint256 id;
        string name;
        uint256 voteCount;
        bool exists;
    }

    mapping(uint256 => Candidate) public candidates;
    mapping(address => string) public userNames;
    mapping(address => bool) public registered;
    mapping(address => bool) public hasVoted;

    event UserRegistered(address indexed user, string name);
    event VoteCast(address indexed voter, uint256 indexed candidateId, uint256 amount);
    event CandidateAdded(uint256 indexed id, string name);
    event CandidateUpdated(uint256 indexed id, string oldName, string newName);
    event SystemPaused(address indexed admin);
    event SystemResumed(address indexed admin);
    event OwnershipTransferred(address indexed oldAdmin, address indexed newAdmin);

    constructor(address _coinAddress) {
        require(_coinAddress != address(0), "Invalid coin address");

        admin = msg.sender;
        votingCoin = IVotingCoin(_coinAddress);
    }

    modifier onlyOwner() {
        require(msg.sender == admin, "Only admin can do this");
        _;
    }

    modifier whenNotPaused() {
        require(!paused, "Contract is paused");
        _;
    }

    function getAdmin() public view returns (address) {
        return admin;
    }

    function addCandidate(string memory name) public onlyOwner {
        require(bytes(name).length > 0, "Invalid candidate name");

        candidates[candidateCount] = Candidate(candidateCount, name, 0, true);

        emit CandidateAdded(candidateCount, name);

        candidateCount++;
        totalTransactions++;
    }

    function updateCandidate(uint256 candidateId, string memory newName) public onlyOwner {
        require(candidates[candidateId].exists, "Candidate does not exist");
        require(bytes(newName).length > 0, "Invalid candidate name");

        string memory oldName = candidates[candidateId].name;
        candidates[candidateId].name = newName;

        emit CandidateUpdated(candidateId, oldName, newName);

        totalTransactions++;
    }

    function addCandidatesBatch(string[] memory names) public onlyOwner {
        require(names.length > 0, "Empty batch");

        for (uint256 i = 0; i < names.length; i++) {
            require(bytes(names[i]).length > 0, "Invalid candidate name in batch");
        }

        for (uint256 i = 0; i < names.length; i++) {
            candidates[candidateCount] = Candidate(candidateCount, names[i], 0, true);

            emit CandidateAdded(candidateCount, names[i]);

            candidateCount++;
            totalTransactions++;
        }
    }

    function updateCandidatesBatch(uint256[] memory ids, string[] memory newNames) public onlyOwner {
        require(ids.length > 0, "Empty batch");
        require(ids.length == newNames.length, "Array length mismatch");

        for (uint256 i = 0; i < ids.length; i++) {
            require(candidates[ids[i]].exists, "Candidate does not exist");
            require(bytes(newNames[i]).length > 0, "Invalid candidate name in batch");
        }

        for (uint256 i = 0; i < ids.length; i++) {
            string memory oldName = candidates[ids[i]].name;
            candidates[ids[i]].name = newNames[i];

            emit CandidateUpdated(ids[i], oldName, newNames[i]);

            totalTransactions++;
        }
    }

    function pause() public onlyOwner {
        require(!paused, "Already paused");

        paused = true;
        totalTransactions++;

        emit SystemPaused(msg.sender);
    }

    function resume() public onlyOwner {
        require(paused, "Already active");

        paused = false;
        totalTransactions++;

        emit SystemResumed(msg.sender);
    }

    function transferOwnership(address newAdmin) public onlyOwner {
        require(newAdmin != address(0), "Invalid new admin address");
        require(newAdmin != admin, "New admin is already admin");

        address oldAdmin = admin;
        admin = newAdmin;

        totalTransactions++;

        emit OwnershipTransferred(oldAdmin, newAdmin);
    }

    function registerUser(string memory name) public whenNotPaused {
        require(!registered[msg.sender], "Already registered");
        require(bytes(name).length > 0, "Invalid name");

        userNames[msg.sender] = name;
        registered[msg.sender] = true;

        totalTransactions++;

        emit UserRegistered(msg.sender, name);
    }

    function vote(uint256 candidateId) public whenNotPaused {
        require(registered[msg.sender], "Register first");
        require(!hasVoted[msg.sender], "Already voted");
        require(candidates[candidateId].exists, "Invalid candidate");
        require(votingCoin.balanceOf(msg.sender) >= MIN_VOTE_AMOUNT, "Need at least 10 VOTE coins to vote");
        require(votingCoin.transferFrom(msg.sender, address(this), MIN_VOTE_AMOUNT), "Coin transfer failed");

        candidates[candidateId].voteCount++;
        totalVotes++;
        totalTransactions++;
        hasVoted[msg.sender] = true;

        emit VoteCast(msg.sender, candidateId, MIN_VOTE_AMOUNT);
    }

    function getCandidate(uint256 id) public view returns (string memory name, uint256 voteCount) {
        require(candidates[id].exists, "Candidate does not exist");
        return (candidates[id].name, candidates[id].voteCount);
    }
}