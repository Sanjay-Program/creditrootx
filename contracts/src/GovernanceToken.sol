// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/token/ERC20/extensions/ERC20Permit.sol";
import "@openzeppelin/contracts/token/ERC20/extensions/ERC20Votes.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/**
 * @title GovernanceToken
 * @notice CRT — CreditRoot Token. ERC20 governance token with:
 *         - ERC20Votes (on-chain governance voting)
 *         - ERC20Permit (gasless approvals)
 *         - Staking module with time-weighted rewards
 *         - Capped supply: 1,000,000,000 CRT
 *         - Minting: only by MINTER_ROLE (vesting/treasury contracts)
 */
contract GovernanceToken is ERC20, ERC20Permit, ERC20Votes, AccessControl, Pausable, ReentrancyGuard {

    bytes32 public constant MINTER_ROLE = keccak256("MINTER_ROLE");
    bytes32 public constant BURNER_ROLE = keccak256("BURNER_ROLE");
    bytes32 public constant PAUSER_ROLE = keccak256("PAUSER_ROLE");

    uint256 public constant MAX_SUPPLY = 1_000_000_000e18; // 1 Billion CRT

    // =========================================================
    // TOKENOMICS ALLOCATION
    // =========================================================
    uint256 public constant COMMUNITY_ALLOC   = 400_000_000e18; // 40%
    uint256 public constant TREASURY_ALLOC    = 200_000_000e18; // 20%
    uint256 public constant TEAM_ALLOC        = 150_000_000e18; // 15%
    uint256 public constant INVESTORS_ALLOC   = 100_000_000e18; // 10%
    uint256 public constant ECOSYSTEM_ALLOC   = 100_000_000e18; // 10%
    uint256 public constant LIQUIDITY_ALLOC   = 50_000_000e18;  // 5%

    // =========================================================
    // STAKING
    // =========================================================
    struct StakeInfo {
        uint256 amount;
        uint256 stakedAt;
        uint256 lockDuration;  // seconds
        uint256 lastClaimed;
        uint256 rewardDebt;
    }

    uint256 public stakingAPY      = 1200;   // 12% base
    uint256 public totalStaked;

    mapping(address => StakeInfo) public stakerInfo;

    address public treasury;
    address public rewardPool;

    // =========================================================
    // EVENTS
    // =========================================================
    event TokensStaked(address indexed user, uint256 amount, uint256 lockDuration);
    event TokensUnstaked(address indexed user, uint256 amount, uint256 reward);
    event RewardClaimed(address indexed user, uint256 amount);
    event StakingAPYUpdated(uint256 newAPY);

    // =========================================================
    // CONSTRUCTOR
    // =========================================================
    constructor(address admin, address _treasury)
        ERC20("CreditRoot Token", "CRT")
        EIP712("CreditRoot Token", "1")
    {
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(MINTER_ROLE, admin);
        _grantRole(PAUSER_ROLE, admin);
        treasury = _treasury;

        // Initial mints to protocol allocation addresses
        _mint(_treasury, TREASURY_ALLOC);
    }

    // =========================================================
    // MINTING / BURNING
    // =========================================================
    function mint(address to, uint256 amount) external onlyRole(MINTER_ROLE) whenNotPaused {
        require(totalSupply() + amount <= MAX_SUPPLY, "CRT: exceeds max supply");
        _mint(to, amount);
    }

    function burn(uint256 amount) external {
        _burn(msg.sender, amount);
    }

    function burnFrom(address account, uint256 amount) external onlyRole(BURNER_ROLE) {
        _burn(account, amount);
    }

    // =========================================================
    // STAKING
    // =========================================================

    /**
     * @notice Stake CRT tokens for governance power + yield.
     * @param amount       Amount of CRT to stake.
     * @param lockDuration Duration in seconds (0 = flexible, up to 2 years for multiplier).
     */
    function stakeCRT(uint256 amount, uint256 lockDuration) external whenNotPaused nonReentrant {
        require(amount > 0, "CRT: zero amount");
        require(lockDuration <= 730 days, "CRT: lock > 2 years");

        // Claim pending rewards first
        _claimPendingReward(msg.sender);

        _transfer(msg.sender, address(this), amount);

        StakeInfo storage info = stakerInfo[msg.sender];
        info.amount       += amount;
        info.stakedAt      = block.timestamp;
        info.lockDuration  = lockDuration;
        info.lastClaimed   = block.timestamp;
        totalStaked       += amount;

        emit TokensStaked(msg.sender, amount, lockDuration);
    }

    function unstakeCRT(uint256 amount) external whenNotPaused nonReentrant {
        StakeInfo storage info = stakerInfo[msg.sender];
        require(info.amount >= amount, "CRT: insufficient staked");
        require(
            block.timestamp >= info.stakedAt + info.lockDuration,
            "CRT: still locked"
        );

        uint256 reward = _pendingReward(msg.sender);
        info.amount   -= amount;
        totalStaked   -= amount;

        _transfer(address(this), msg.sender, amount);

        if (reward > 0) {
            info.lastClaimed = block.timestamp;
            // Mint reward from supply (or transfer from reward pool)
            if (totalSupply() + reward <= MAX_SUPPLY) {
                _mint(msg.sender, reward);
            }
        }

        emit TokensUnstaked(msg.sender, amount, reward);
    }

    function claimReward() external nonReentrant {
        uint256 reward = _pendingReward(msg.sender);
        require(reward > 0, "CRT: no reward");
        stakerInfo[msg.sender].lastClaimed = block.timestamp;
        if (totalSupply() + reward <= MAX_SUPPLY) {
            _mint(msg.sender, reward);
        }
        emit RewardClaimed(msg.sender, reward);
    }

    function pendingReward(address user) external view returns (uint256) {
        return _pendingReward(user);
    }

    // =========================================================
    // GOVERNANCE HELPERS
    // =========================================================

    /// @notice Voting power = tokens held + staked tokens (with lock multiplier)
    function votingPower(address account) external view returns (uint256) {
        uint256 base = getVotes(account);
        StakeInfo storage info = stakerInfo[account];
        if (info.amount == 0) return base;
        uint256 multiplier = 100 + (info.lockDuration * 100) / 730 days; // 100–200%
        return base + (info.amount * multiplier) / 100;
    }

    // =========================================================
    // ADMIN
    // =========================================================
    function setStakingAPY(uint256 apy) external onlyRole(DEFAULT_ADMIN_ROLE) {
        require(apy <= 5000, "CRT: APY > 50%");
        stakingAPY = apy;
        emit StakingAPYUpdated(apy);
    }

    function setTreasury(address _treasury) external onlyRole(DEFAULT_ADMIN_ROLE) {
        treasury = _treasury;
    }

    function pause()   external onlyRole(PAUSER_ROLE) { _pause(); }
    function unpause() external onlyRole(PAUSER_ROLE) { _unpause(); }

    // =========================================================
    // INTERNAL
    // =========================================================
    function _pendingReward(address user) internal view returns (uint256) {
        StakeInfo storage info = stakerInfo[user];
        if (info.amount == 0) return 0;
        uint256 elapsed = block.timestamp - info.lastClaimed;
        uint256 lockMultiplier = 100 + (info.lockDuration * 50) / 730 days; // 100–150%
        return (info.amount * stakingAPY * elapsed * lockMultiplier) / (10_000 * 365 days * 100);
    }

    function _claimPendingReward(address user) internal {
        uint256 reward = _pendingReward(user);
        if (reward > 0 && totalSupply() + reward <= MAX_SUPPLY) {
            stakerInfo[user].lastClaimed = block.timestamp;
            _mint(user, reward);
        }
    }

    // =========================================================
    // REQUIRED OVERRIDES
    // =========================================================
    function _update(address from, address to, uint256 value)
        internal override(ERC20, ERC20Votes)
    {
        super._update(from, to, value);
    }

    function nonces(address owner)
        public view override(ERC20Permit, Nonces) returns (uint256)
    {
        return super.nonces(owner);
    }
}
