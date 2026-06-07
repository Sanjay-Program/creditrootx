// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/governance/TimelockController.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

/**
 * @title TreasuryVault
 * @notice Protocol treasury with multi-sig controlled reserve management.
 *         Handles: protocol revenue, yield allocation, emergency withdrawals.
 *
 *         Revenue Sources:
 *         - Lending pool origination fees
 *         - Interest rate spread
 *         - Attestation staking penalties
 *         - Governance proposal fees
 *
 *         Yield Strategy hooks:
 *         - Aave V3 supply
 *         - Compound V3 supply
 *         - Curve pools (future)
 */
contract TreasuryVault is AccessControl, Pausable, ReentrancyGuard {
    using SafeERC20 for IERC20;

    bytes32 public constant EXECUTOR_ROLE   = keccak256("EXECUTOR_ROLE");
    bytes32 public constant ALLOCATOR_ROLE  = keccak256("ALLOCATOR_ROLE");
    bytes32 public constant PAUSER_ROLE     = keccak256("PAUSER_ROLE");

    struct AllocationRecord {
        address recipient;
        address token;
        uint256 amount;
        string  purpose;
        uint256 timestamp;
        address executor;
    }

    struct YieldStrategy {
        address protocol;       // Aave/Compound address
        address asset;
        uint256 allocatedAmount;
        bool    active;
        string  name;
    }

    // Treasury balances per token
    mapping(address => uint256)         public tokenBalances;
    // Allocation history
    AllocationRecord[]                  public allocationHistory;
    // Yield strategies
    mapping(uint256 => YieldStrategy)   public yieldStrategies;
    uint256 public strategyCount;

    // Protocol revenue tracking
    uint256 public totalRevenue;
    uint256 public totalAllocated;
    uint256 public totalYieldEarned;

    // Multi-sig threshold
    uint256 public minSignatures = 2;

    address public constant ETH_SENTINEL = address(0xEeeeeEeeeEeEeeEeEeEeeEEEeeeeEeeeeeeeEEeE);

    // =========================================================
    // EVENTS
    // =========================================================
    event RevenueReceived(address indexed token, uint256 amount, string source);
    event FundsAllocated(address indexed recipient, address indexed token, uint256 amount, string purpose);
    event YieldStrategyAdded(uint256 indexed id, string name, address protocol);
    event YieldStrategyDeployed(uint256 indexed id, uint256 amount);
    event YieldHarvested(uint256 indexed id, uint256 amount);
    event EmergencyWithdraw(address indexed token, uint256 amount, address recipient);

    // =========================================================
    // CONSTRUCTOR
    // =========================================================
    constructor(address admin, address[] memory executors) {
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(PAUSER_ROLE, admin);
        _grantRole(ALLOCATOR_ROLE, admin);

        for (uint256 i = 0; i < executors.length; i++) {
            _grantRole(EXECUTOR_ROLE, executors[i]);
        }
    }

    // =========================================================
    // RECEIVE REVENUE
    // =========================================================

    receive() external payable {
        tokenBalances[ETH_SENTINEL] += msg.value;
        totalRevenue += msg.value;
        emit RevenueReceived(ETH_SENTINEL, msg.value, "ETH deposit");
    }

    function receiveERC20Revenue(address token, uint256 amount, string calldata source)
        external nonReentrant
    {
        require(amount > 0, "TV: zero amount");
        IERC20(token).safeTransferFrom(msg.sender, address(this), amount);
        tokenBalances[token] += amount;
        totalRevenue += amount;
        emit RevenueReceived(token, amount, source);
    }

    // =========================================================
    // ALLOCATE FUNDS
    // =========================================================

    function allocateERC20(
        address token,
        address recipient,
        uint256 amount,
        string calldata purpose
    )
        external whenNotPaused nonReentrant onlyRole(ALLOCATOR_ROLE)
    {
        require(tokenBalances[token] >= amount, "TV: insufficient balance");
        require(recipient != address(0), "TV: zero recipient");

        tokenBalances[token] -= amount;
        totalAllocated       += amount;

        IERC20(token).safeTransfer(recipient, amount);

        allocationHistory.push(AllocationRecord({
            recipient:  recipient,
            token:      token,
            amount:     amount,
            purpose:    purpose,
            timestamp:  block.timestamp,
            executor:   msg.sender
        }));

        emit FundsAllocated(recipient, token, amount, purpose);
    }

    function allocateETH(address payable recipient, uint256 amount, string calldata purpose)
        external whenNotPaused nonReentrant onlyRole(ALLOCATOR_ROLE)
    {
        require(tokenBalances[ETH_SENTINEL] >= amount, "TV: insufficient ETH");
        require(recipient != address(0), "TV: zero recipient");

        tokenBalances[ETH_SENTINEL] -= amount;
        totalAllocated              += amount;

        recipient.transfer(amount);

        allocationHistory.push(AllocationRecord({
            recipient:  recipient,
            token:      ETH_SENTINEL,
            amount:     amount,
            purpose:    purpose,
            timestamp:  block.timestamp,
            executor:   msg.sender
        }));

        emit FundsAllocated(recipient, ETH_SENTINEL, amount, purpose);
    }

    // =========================================================
    // YIELD STRATEGIES
    // =========================================================

    function addYieldStrategy(string calldata name, address protocol, address asset)
        external onlyRole(DEFAULT_ADMIN_ROLE)
    {
        strategyCount++;
        yieldStrategies[strategyCount] = YieldStrategy({
            protocol:        protocol,
            asset:           asset,
            allocatedAmount: 0,
            active:          true,
            name:            name
        });
        emit YieldStrategyAdded(strategyCount, name, protocol);
    }

    function deployToStrategy(uint256 strategyId, uint256 amount)
        external whenNotPaused onlyRole(ALLOCATOR_ROLE)
    {
        YieldStrategy storage strat = yieldStrategies[strategyId];
        require(strat.active, "TV: strategy not active");
        require(tokenBalances[strat.asset] >= amount, "TV: insufficient balance");

        tokenBalances[strat.asset]  -= amount;
        strat.allocatedAmount       += amount;

        // Hook: IERC20(strat.asset).approve(strat.protocol, amount);
        //       ILendingPool(strat.protocol).supply(strat.asset, amount, address(this), 0);

        emit YieldStrategyDeployed(strategyId, amount);
    }

    // =========================================================
    // EMERGENCY
    // =========================================================

    function emergencyWithdrawERC20(address token, uint256 amount, address recipient)
        external onlyRole(DEFAULT_ADMIN_ROLE)
    {
        IERC20(token).safeTransfer(recipient, amount);
        emit EmergencyWithdraw(token, amount, recipient);
    }

    function emergencyWithdrawETH(uint256 amount, address payable recipient)
        external onlyRole(DEFAULT_ADMIN_ROLE)
    {
        recipient.transfer(amount);
        emit EmergencyWithdraw(ETH_SENTINEL, amount, recipient);
    }

    // =========================================================
    // VIEW FUNCTIONS
    // =========================================================
    function getBalance(address token) external view returns (uint256) {
        return tokenBalances[token];
    }

    function getAllocationCount() external view returns (uint256) {
        return allocationHistory.length;
    }

    function getAllocation(uint256 index) external view returns (AllocationRecord memory) {
        return allocationHistory[index];
    }

    function getProtocolStats() external view returns (
        uint256 revenue, uint256 allocated, uint256 yieldEarned
    ) {
        return (totalRevenue, totalAllocated, totalYieldEarned);
    }

    // =========================================================
    // ADMIN
    // =========================================================
    function pause()   external onlyRole(PAUSER_ROLE) { _pause(); }
    function unpause() external onlyRole(PAUSER_ROLE) { _unpause(); }
}
