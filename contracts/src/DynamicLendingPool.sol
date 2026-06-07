// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

/**
 * @title DynamicLendingPool
 * @notice Undercollateralized lending pool with score-based LTV and dynamic APY.
 *         Supports multi-asset lending (USDC, DAI, ETH-equivalent).
 *         Integrates with CreditScorer for eligibility and APY calculation.
 *
 *         Score-based LTV:
 *         - Poor  (<400): 0%   (no loan)
 *         - Fair  (<500): 30%  collateral required
 *         - Good  (<650): 60%  collateral
 *         - VGood (<800): 80%  collateral
 *         - Excel (≥800): 110% (uncollateralized)
 *
 *         Dynamic APY:
 *         - baseAPY + riskPremium(score) + utilizationPremium
 */
contract DynamicLendingPool is AccessControl, Pausable, ReentrancyGuard {
    using SafeERC20 for IERC20;

    // =========================================================
    // ROLES
    // =========================================================
    bytes32 public constant LIQUIDATOR_ROLE = keccak256("LIQUIDATOR_ROLE");
    bytes32 public constant ORACLE_ROLE     = keccak256("ORACLE_ROLE");
    bytes32 public constant PAUSER_ROLE     = keccak256("PAUSER_ROLE");

    // =========================================================
    // CONSTANTS
    // =========================================================
    uint256 public constant SECONDS_PER_YEAR   = 365 days;
    uint256 public constant BASIS_POINTS       = 10_000;
    uint256 public constant LIQUIDATION_BONUS  = 500;    // 5% bonus for liquidators
    uint256 public constant RESERVE_FACTOR     = 1000;   // 10% of interest to reserves
    uint256 public constant GRACE_PERIOD       = 3 days; // before liquidation eligible

    // =========================================================
    // LOAN PARAMETERS
    // =========================================================
    uint256 public baseAPY        = 500;   // 5% base in basis points
    uint256 public maxLoanAmount  = 50_000e6;  // 50,000 USDC (6 decimals)
    uint256 public minLoanAmount  = 100e6;     // 100 USDC
    uint256 public minScore       = 400;       // minimum credit score to borrow
    uint256 public maxLoanDuration= 365 days;
    uint256 public minLoanDuration= 7 days;

    // =========================================================
    // POOL STATE
    // =========================================================
    IERC20 public lendingAsset;     // Primary lending asset (USDC)
    uint256 public totalDeposits;
    uint256 public totalBorrowed;
    uint256 public reserveBalance;

    // =========================================================
    // LOAN DATA
    // =========================================================
    enum LoanStatus { None, Active, Repaid, Defaulted, Liquidated }

    struct Loan {
        uint256 id;
        address borrower;
        uint256 principal;
        uint256 collateral;       // in ETH (wei) — 0 for uncollateralized
        uint256 apy;              // in basis points
        uint256 startTime;
        uint256 dueTime;
        uint256 totalRepaid;
        uint256 creditScoreAtIssuance;
        LoanStatus status;
    }

    struct LenderDeposit {
        uint256 amount;
        uint256 depositTime;
        uint256 earnedInterest;
    }

    uint256 private _loanCounter;

    mapping(uint256 => Loan)             public loans;
    mapping(address => uint256[])        public borrowerLoans;
    mapping(address => uint256)          public activeLoanId;    // borrower → active loan (0 = none)
    mapping(address => LenderDeposit)    public lenderDeposits;
    mapping(address => uint256)          public collateralBalance; // ETH collateral per borrower

    // =========================================================
    // EXTERNAL CONTRACTS
    // =========================================================
    address public creditScorer;
    address public soulToken;
    address public treasury;

    // =========================================================
    // EVENTS
    // =========================================================
    event LoanIssued(uint256 indexed loanId, address indexed borrower, uint256 principal, uint256 apy, uint256 dueTime);
    event LoanRepaid(uint256 indexed loanId, address indexed borrower, uint256 amount, bool fullRepayment);
    event LoanDefaulted(uint256 indexed loanId, address indexed borrower);
    event LoanLiquidated(uint256 indexed loanId, address indexed liquidator, uint256 collateralSeized);
    event Deposited(address indexed lender, uint256 amount);
    event Withdrawn(address indexed lender, uint256 amount, uint256 interest);
    event CollateralDeposited(address indexed borrower, uint256 amount);
    event CollateralReleased(address indexed borrower, uint256 amount);
    event BaseAPYUpdated(uint256 newAPY);
    event ReservesAllocated(uint256 amount);

    // =========================================================
    // CONSTRUCTOR
    // =========================================================
    constructor(address admin, address _lendingAsset, address _treasury) {
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(LIQUIDATOR_ROLE, admin);
        _grantRole(PAUSER_ROLE, admin);
        lendingAsset = IERC20(_lendingAsset);
        treasury     = _treasury;
    }

    // =========================================================
    // LENDER FUNCTIONS
    // =========================================================

    function deposit(uint256 amount) external whenNotPaused nonReentrant {
        require(amount > 0, "DLP: zero deposit");
        lendingAsset.safeTransferFrom(msg.sender, address(this), amount);

        LenderDeposit storage dep = lenderDeposits[msg.sender];
        // Accumulate any pending interest before adding to principal
        dep.earnedInterest += _pendingLenderInterest(msg.sender);
        dep.amount        += amount;
        dep.depositTime    = block.timestamp;

        totalDeposits += amount;
        emit Deposited(msg.sender, amount);
    }

    function withdraw(uint256 amount) external whenNotPaused nonReentrant {
        LenderDeposit storage dep = lenderDeposits[msg.sender];
        uint256 interest = dep.earnedInterest + _pendingLenderInterest(msg.sender);
        require(dep.amount >= amount, "DLP: insufficient balance");
        require(totalDeposits - totalBorrowed >= amount + interest, "DLP: insufficient liquidity");

        dep.amount        -= amount;
        dep.earnedInterest = 0;
        dep.depositTime    = block.timestamp;
        totalDeposits     -= amount;

        lendingAsset.safeTransfer(msg.sender, amount + interest);
        emit Withdrawn(msg.sender, amount, interest);
    }

    // =========================================================
    // BORROWER FUNCTIONS
    // =========================================================

    function depositCollateral() external payable whenNotPaused {
        require(msg.value > 0, "DLP: zero collateral");
        collateralBalance[msg.sender] += msg.value;
        emit CollateralDeposited(msg.sender, msg.value);
    }

    function borrow(uint256 principal, uint256 duration)
        external whenNotPaused nonReentrant returns (uint256)
    {
        require(principal >= minLoanAmount, "DLP: below minimum");
        require(principal <= maxLoanAmount, "DLP: above maximum");
        require(duration >= minLoanDuration && duration <= maxLoanDuration, "DLP: bad duration");
        require(activeLoanId[msg.sender] == 0, "DLP: existing active loan");

        uint256 score = _getCreditScore(msg.sender);
        require(score >= minScore, "DLP: score too low");

        // Check collateral requirement based on score
        uint256 requiredCollateral = _requiredCollateral(score, principal);
        require(collateralBalance[msg.sender] >= requiredCollateral, "DLP: insufficient collateral");

        // Check pool liquidity
        require(totalDeposits - totalBorrowed >= principal, "DLP: insufficient liquidity");

        uint256 apy = _computeAPY(score);

        _loanCounter++;
        uint256 loanId = _loanCounter;

        loans[loanId] = Loan({
            id:                    loanId,
            borrower:              msg.sender,
            principal:             principal,
            collateral:            requiredCollateral,
            apy:                   apy,
            startTime:             block.timestamp,
            dueTime:               block.timestamp + duration,
            totalRepaid:           0,
            creditScoreAtIssuance: score,
            status:                LoanStatus.Active
        });

        borrowerLoans[msg.sender].push(loanId);
        activeLoanId[msg.sender] = loanId;
        totalBorrowed += principal;

        lendingAsset.safeTransfer(msg.sender, principal);
        emit LoanIssued(loanId, msg.sender, principal, apy, block.timestamp + duration);
        return loanId;
    }

    function repay(uint256 loanId, uint256 amount) external whenNotPaused nonReentrant {
        Loan storage loan = loans[loanId];
        require(loan.borrower == msg.sender, "DLP: not borrower");
        require(loan.status == LoanStatus.Active, "DLP: loan not active");

        uint256 totalOwed = _totalOwed(loanId);
        uint256 payment   = amount > totalOwed ? totalOwed : amount;

        lendingAsset.safeTransferFrom(msg.sender, address(this), payment);

        // Reserve allocation
        uint256 interestPaid = payment > loan.principal ? payment - loan.principal : 0;
        uint256 reserveAlloc = (interestPaid * RESERVE_FACTOR) / BASIS_POINTS;
        reserveBalance   += reserveAlloc;

        loan.totalRepaid += payment;
        totalBorrowed    -= (payment > loan.principal ? loan.principal : payment);

        bool fullRepayment = loan.totalRepaid >= totalOwed;
        if (fullRepayment) {
            loan.status = LoanStatus.Repaid;
            activeLoanId[msg.sender] = 0;
            // Release collateral
            uint256 col = loan.collateral;
            if (col > 0) {
                collateralBalance[msg.sender] -= col;
                payable(msg.sender).transfer(col);
                emit CollateralReleased(msg.sender, col);
            }
        }

        emit LoanRepaid(loanId, msg.sender, payment, fullRepayment);
    }

    // =========================================================
    // LIQUIDATION
    // =========================================================

    function liquidate(uint256 loanId)
        external whenNotPaused nonReentrant onlyRole(LIQUIDATOR_ROLE)
    {
        Loan storage loan = loans[loanId];
        require(loan.status == LoanStatus.Active, "DLP: not active");
        require(block.timestamp > loan.dueTime + GRACE_PERIOD, "DLP: in grace period");

        uint256 totalOwed = _totalOwed(loanId);
        uint256 collateral = loan.collateral;

        loan.status = LoanStatus.Liquidated;
        activeLoanId[loan.borrower] = 0;

        // Liquidator receives collateral + bonus
        if (collateral > 0 && collateralBalance[loan.borrower] >= collateral) {
            collateralBalance[loan.borrower] -= collateral;
            uint256 liquidatorBonus = (collateral * LIQUIDATION_BONUS) / BASIS_POINTS;
            payable(msg.sender).transfer(collateral + liquidatorBonus);
        }

        totalBorrowed -= loan.principal;

        emit LoanLiquidated(loanId, msg.sender, collateral);
        emit LoanDefaulted(loanId, loan.borrower);
    }

    // =========================================================
    // VIEW FUNCTIONS
    // =========================================================

    function getLoan(uint256 loanId) external view returns (Loan memory) {
        return loans[loanId];
    }

    function getBorrowerLoans(address borrower) external view returns (uint256[] memory) {
        return borrowerLoans[borrower];
    }

    function getUtilizationRate() external view returns (uint256) {
        if (totalDeposits == 0) return 0;
        return (totalBorrowed * BASIS_POINTS) / totalDeposits;
    }

    function totalOwed(uint256 loanId) external view returns (uint256) {
        return _totalOwed(loanId);
    }

    function getLTV(uint256 score) external pure returns (uint256) {
        if (score < 400) return 0;
        if (score < 500) return 3000;
        if (score < 650) return 6000;
        if (score < 800) return 8000;
        return 11000;  // 110% — undercollateralized
    }

    // =========================================================
    // ADMIN
    // =========================================================
    function setBaseAPY(uint256 _apy) external onlyRole(DEFAULT_ADMIN_ROLE) {
        require(_apy <= 5000, "DLP: APY too high");
        baseAPY = _apy;
        emit BaseAPYUpdated(_apy);
    }

    function setCreditScorer(address scorer) external onlyRole(DEFAULT_ADMIN_ROLE) {
        creditScorer = scorer;
    }

    function setSoulToken(address token) external onlyRole(DEFAULT_ADMIN_ROLE) {
        soulToken = token;
    }

    function allocateReserves() external onlyRole(DEFAULT_ADMIN_ROLE) {
        uint256 amount = reserveBalance;
        reserveBalance = 0;
        lendingAsset.safeTransfer(treasury, amount);
        emit ReservesAllocated(amount);
    }

    function pause()   external onlyRole(PAUSER_ROLE) { _pause(); }
    function unpause() external onlyRole(PAUSER_ROLE) { _unpause(); }

    // =========================================================
    // INTERNAL HELPERS
    // =========================================================

    function _getCreditScore(address wallet) internal view returns (uint256) {
        if (creditScorer == address(0)) return 500;
        (bool ok, bytes memory data) = creditScorer.staticcall(
            abi.encodeWithSignature("getScore(address)", wallet)
        );
        if (!ok || data.length == 0) return 500;
        return abi.decode(data, (uint256));
    }

    function _computeAPY(uint256 score) internal view returns (uint256) {
        uint256 utilizationRate = totalDeposits > 0
            ? (totalBorrowed * BASIS_POINTS) / totalDeposits : 0;

        // Risk premium: inversely proportional to score
        // Score 900 → 0 premium, Score 400 → 3000bp (30%) premium
        uint256 riskPremium = ((900 - score) * 3000) / 500;

        // Utilization premium: 0bp at 0%, 2000bp at 100%
        uint256 utilizationPremium = (utilizationRate * 2000) / BASIS_POINTS;

        return baseAPY + riskPremium + utilizationPremium;
    }

    function _requiredCollateral(uint256 score, uint256 principal) internal pure returns (uint256) {
        // Returns required collateral in ETH (simplified: assumes 1 ETH = 2000 USD)
        // In production, use Chainlink price feed
        if (score >= 800) return 0;                          // Uncollateralized
        if (score >= 650) return (principal * 20) / 100;    // 20% collateral
        if (score >= 500) return (principal * 50) / 100;    // 50% collateral
        return principal;                                     // 100% collateral
    }

    function _totalOwed(uint256 loanId) internal view returns (uint256) {
        Loan storage loan = loans[loanId];
        if (loan.status != LoanStatus.Active) return 0;
        uint256 elapsed  = block.timestamp - loan.startTime;
        uint256 interest = (loan.principal * loan.apy * elapsed) / (BASIS_POINTS * SECONDS_PER_YEAR);
        return loan.principal + interest - loan.totalRepaid;
    }

    function _pendingLenderInterest(address lender) internal view returns (uint256) {
        LenderDeposit storage dep = lenderDeposits[lender];
        if (dep.amount == 0 || totalDeposits == 0) return 0;
        uint256 elapsed = block.timestamp - dep.depositTime;
        uint256 poolAPY = baseAPY + (totalBorrowed > 0 ? 200 : 0); // simplified lender APY
        return (dep.amount * poolAPY * elapsed) / (BASIS_POINTS * SECONDS_PER_YEAR);
    }

    receive() external payable {}
}
