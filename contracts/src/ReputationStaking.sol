// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/**
 * @title ReputationStaking
 * @notice Stake CRT tokens to guarantee borrowers. Shared risk pools.
 *         Stakers earn yield but share default risk. Slashed on borrower default.
 *
 *         Tiers:
 *         - Bronze:  1,000 CRT  → can guarantee 1 borrower
 *         - Silver:  5,000 CRT  → can guarantee 3 borrowers
 *         - Gold:   20,000 CRT  → can guarantee 5 borrowers
 *         - Diamond:100,000 CRT → can guarantee 10 borrowers
 */
contract ReputationStaking is AccessControl, Pausable, ReentrancyGuard {
    using SafeERC20 for IERC20;

    bytes32 public constant SLASHER_ROLE = keccak256("SLASHER_ROLE");
    bytes32 public constant PAUSER_ROLE  = keccak256("PAUSER_ROLE");

    IERC20 public crtToken;

    enum StakeTier { None, Bronze, Silver, Gold, Diamond }

    struct StakePosition {
        uint256 amount;
        uint256 stakedAt;
        uint256 lastRewardClaim;
        uint256 slashedAmount;
        uint256 guaranteeCount;
        StakeTier tier;
    }

    struct Guarantee {
        address staker;
        address borrower;
        uint256 loanId;
        uint256 guaranteedAmount;  // CRT at risk
        bool    active;
        bool    defaulted;
    }

    uint256 public constant BRONZE_THRESHOLD  = 1_000e18;
    uint256 public constant SILVER_THRESHOLD  = 5_000e18;
    uint256 public constant GOLD_THRESHOLD    = 20_000e18;
    uint256 public constant DIAMOND_THRESHOLD = 100_000e18;

    uint256 public stakingAPY   = 800;    // 8% base APY in basis points
    uint256 public slashRate    = 2000;   // 20% of guaranteed amount slashed on default
    uint256 public LOCK_PERIOD  = 7 days;

    mapping(address => StakePosition) public stakes;
    mapping(uint256 => Guarantee)     public guarantees;
    mapping(address => mapping(address => uint256)) public stakerBorrowerGuarantee;

    uint256 private _guaranteeCounter;
    uint256 public totalStaked;
    uint256 public totalSlashed;

    event Staked(address indexed staker, uint256 amount, StakeTier tier);
    event Unstaked(address indexed staker, uint256 amount, uint256 reward);
    event GuaranteeCreated(uint256 indexed id, address indexed staker, address indexed borrower, uint256 loanId);
    event GuaranteeReleased(uint256 indexed id);
    event StakerSlashed(address indexed staker, uint256 amount, uint256 loanId);
    event RewardClaimed(address indexed staker, uint256 amount);

    constructor(address admin, address _crtToken) {
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(SLASHER_ROLE, admin);
        _grantRole(PAUSER_ROLE, admin);
        crtToken = IERC20(_crtToken);
    }

    function stake(uint256 amount) external whenNotPaused nonReentrant {
        require(amount >= BRONZE_THRESHOLD, "RS: below minimum stake");
        crtToken.safeTransferFrom(msg.sender, address(this), amount);

        StakePosition storage pos = stakes[msg.sender];
        // Claim pending rewards before modifying stake
        if (pos.amount > 0) {
            uint256 pending = _pendingReward(msg.sender);
            if (pending > 0) {
                pos.lastRewardClaim = block.timestamp;
                // In production: mint reward tokens or transfer from reward pool
            }
        }

        pos.amount += amount;
        pos.stakedAt         = block.timestamp;
        pos.lastRewardClaim  = block.timestamp;
        pos.tier             = _computeTier(pos.amount);
        totalStaked         += amount;

        emit Staked(msg.sender, amount, pos.tier);
    }

    function unstake(uint256 amount) external whenNotPaused nonReentrant {
        StakePosition storage pos = stakes[msg.sender];
        require(pos.amount >= amount, "RS: insufficient stake");
        require(block.timestamp >= pos.stakedAt + LOCK_PERIOD, "RS: locked");
        require(pos.guaranteeCount == 0, "RS: active guarantees");

        uint256 reward = _pendingReward(msg.sender);
        pos.amount -= amount;
        pos.tier    = _computeTier(pos.amount);
        totalStaked -= amount;

        crtToken.safeTransfer(msg.sender, amount);
        // Transfer reward
        emit Unstaked(msg.sender, amount, reward);
    }

    function guaranteeBorrower(address borrower, uint256 loanId, uint256 guaranteedAmount)
        external whenNotPaused nonReentrant returns (uint256)
    {
        StakePosition storage pos = stakes[msg.sender];
        require(pos.amount > 0, "RS: not staking");
        require(guaranteedAmount <= pos.amount / 4, "RS: exceeds 25% of stake");
        require(stakerBorrowerGuarantee[msg.sender][borrower] == 0, "RS: already guaranteeing");

        uint256 maxGuarantees = _maxGuarantees(pos.tier);
        require(pos.guaranteeCount < maxGuarantees, "RS: guarantee limit reached");

        _guaranteeCounter++;
        uint256 id = _guaranteeCounter;
        guarantees[id] = Guarantee({
            staker:           msg.sender,
            borrower:         borrower,
            loanId:           loanId,
            guaranteedAmount: guaranteedAmount,
            active:           true,
            defaulted:        false
        });

        pos.guaranteeCount++;
        stakerBorrowerGuarantee[msg.sender][borrower] = id;

        emit GuaranteeCreated(id, msg.sender, borrower, loanId);
        return id;
    }

    function releaseGuarantee(uint256 guaranteeId) external whenNotPaused nonReentrant {
        Guarantee storage g = guarantees[guaranteeId];
        require(g.staker == msg.sender, "RS: not guarantor");
        require(g.active, "RS: not active");

        g.active = false;
        stakes[msg.sender].guaranteeCount--;
        stakerBorrowerGuarantee[msg.sender][g.borrower] = 0;

        emit GuaranteeReleased(guaranteeId);
    }

    function slashStaker(uint256 guaranteeId) external onlyRole(SLASHER_ROLE) {
        Guarantee storage g = guarantees[guaranteeId];
        require(g.active && !g.defaulted, "RS: invalid guarantee");

        g.defaulted = true;
        g.active    = false;

        StakePosition storage pos = stakes[g.staker];
        uint256 slashAmount = (g.guaranteedAmount * slashRate) / 10_000;
        if (slashAmount > pos.amount) slashAmount = pos.amount;

        pos.amount         -= slashAmount;
        pos.slashedAmount  += slashAmount;
        pos.guaranteeCount  = pos.guaranteeCount > 0 ? pos.guaranteeCount - 1 : 0;
        pos.tier            = _computeTier(pos.amount);
        totalStaked        -= slashAmount;
        totalSlashed       += slashAmount;

        stakerBorrowerGuarantee[g.staker][g.borrower] = 0;

        emit StakerSlashed(g.staker, slashAmount, g.loanId);
    }

    function claimReward() external nonReentrant {
        uint256 reward = _pendingReward(msg.sender);
        require(reward > 0, "RS: no reward");
        stakes[msg.sender].lastRewardClaim = block.timestamp;
        emit RewardClaimed(msg.sender, reward);
    }

    // =========================================================
    // VIEW FUNCTIONS
    // =========================================================
    function pendingReward(address staker) external view returns (uint256) {
        return _pendingReward(staker);
    }

    function getStakePosition(address staker) external view returns (StakePosition memory) {
        return stakes[staker];
    }

    // =========================================================
    // ADMIN
    // =========================================================
    function setStakingAPY(uint256 apy) external onlyRole(DEFAULT_ADMIN_ROLE) {
        require(apy <= 5000, "RS: APY too high");
        stakingAPY = apy;
    }

    function setSlashRate(uint256 rate) external onlyRole(DEFAULT_ADMIN_ROLE) {
        require(rate <= 5000, "RS: slash rate too high");
        slashRate = rate;
    }

    function pause()   external onlyRole(PAUSER_ROLE) { _pause(); }
    function unpause() external onlyRole(PAUSER_ROLE) { _unpause(); }

    // =========================================================
    // INTERNAL
    // =========================================================
    function _pendingReward(address staker) internal view returns (uint256) {
        StakePosition storage pos = stakes[staker];
        if (pos.amount == 0) return 0;
        uint256 elapsed = block.timestamp - pos.lastRewardClaim;
        return (pos.amount * stakingAPY * elapsed) / (10_000 * 365 days);
    }

    function _computeTier(uint256 amount) internal pure returns (StakeTier) {
        if (amount >= DIAMOND_THRESHOLD) return StakeTier.Diamond;
        if (amount >= GOLD_THRESHOLD)    return StakeTier.Gold;
        if (amount >= SILVER_THRESHOLD)  return StakeTier.Silver;
        if (amount >= BRONZE_THRESHOLD)  return StakeTier.Bronze;
        return StakeTier.None;
    }

    function _maxGuarantees(StakeTier tier) internal pure returns (uint256) {
        if (tier == StakeTier.Diamond) return 10;
        if (tier == StakeTier.Gold)    return 5;
        if (tier == StakeTier.Silver)  return 3;
        if (tier == StakeTier.Bronze)  return 1;
        return 0;
    }
}
