// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/**
 * @title CreditScorer
 * @author CREDITROOT X Protocol
 * @notice Decentralized on-chain credit scoring engine.
 *         Produces a credit score in the range 300–900 for each wallet.
 *         Scores are computed from modular behavioral components:
 *         wallet age, transaction frequency, repayment history,
 *         DeFi participation, attestation count, and AI oracle inputs.
 *
 * @dev Roles:
 *      DEFAULT_ADMIN_ROLE — protocol multisig / DAO
 *      ORACLE_ROLE        — trusted AI/oracle relayers
 *      SCORER_ROLE        — contracts allowed to trigger score updates
 *      PAUSER_ROLE        — emergency pause authority
 */
contract CreditScorer is AccessControl, Pausable, ReentrancyGuard {
    // =========================================================
    // ROLES
    // =========================================================
    bytes32 public constant ORACLE_ROLE  = keccak256("ORACLE_ROLE");
    bytes32 public constant SCORER_ROLE  = keccak256("SCORER_ROLE");
    bytes32 public constant PAUSER_ROLE  = keccak256("PAUSER_ROLE");

    // =========================================================
    // CONSTANTS
    // =========================================================
    uint256 public constant MIN_SCORE = 300;
    uint256 public constant MAX_SCORE = 900;
    uint256 public constant BASE_SCORE = 500;

    /// @notice Maximum number of historical snapshots stored per wallet
    uint256 public constant MAX_HISTORY = 20;

    // =========================================================
    // SCORING WEIGHTS (basis points, total = 10_000)
    // =========================================================
    struct ScoringWeights {
        uint16 walletAge;           // 1500 bp
        uint16 txFrequency;         // 1000 bp
        uint16 repaymentHistory;    // 2500 bp
        uint16 defiParticipation;   // 1500 bp
        uint16 attestationCount;    // 1000 bp
        uint16 aiOracle;            // 1500 bp
        uint16 governanceActivity;  //  500 bp (sums to 9500 — reserve 500 for future)
        uint16 reserved;
    }

    ScoringWeights public weights;

    // =========================================================
    // SCORE DATA
    // =========================================================
    struct ScoreData {
        uint256 score;              // 300–900
        uint256 lastUpdated;        // block.timestamp
        uint256 updateCount;        // total update count
        bool exists;
    }

    struct ScoreComponents {
        uint16 walletAgeScore;
        uint16 txFrequencyScore;
        uint16 repaymentScore;
        uint16 defiScore;
        uint16 attestationScore;
        uint16 aiOracleScore;
        uint16 governanceScore;
        uint256 computedAt;
    }

    struct ScoreSnapshot {
        uint256 score;
        uint256 timestamp;
    }

    mapping(address => ScoreData)       public scores;
    mapping(address => ScoreComponents) public components;
    mapping(address => ScoreSnapshot[]) private _history;

    // =========================================================
    // ATTESTATION REGISTRY reference (set after deployment)
    // =========================================================
    address public attestationRegistry;
    address public lendingPool;
    address public aiOracleRelayer;

    // =========================================================
    // EVENTS
    // =========================================================
    event ScoreUpdated(
        address indexed wallet,
        uint256 oldScore,
        uint256 newScore,
        uint256 timestamp
    );
    event ComponentsUpdated(
        address indexed wallet,
        uint16 walletAge,
        uint16 txFrequency,
        uint16 repayment,
        uint16 defi,
        uint16 attestation,
        uint16 aiOracle,
        uint16 governance
    );
    event WeightsUpdated(ScoringWeights newWeights);
    event OracleScoreIngested(address indexed wallet, uint16 aiScore, address oracle);
    event RegistryUpdated(string registryName, address newAddress);

    // =========================================================
    // CONSTRUCTOR
    // =========================================================
    constructor(address admin) {
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(PAUSER_ROLE, admin);

        // Default weight distribution (total = 9500 bp used)
        weights = ScoringWeights({
            walletAge:          1500,
            txFrequency:        1000,
            repaymentHistory:   2500,
            defiParticipation:  1500,
            attestationCount:   1000,
            aiOracle:           1500,
            governanceActivity:  500,
            reserved:              0
        });
    }

    // =========================================================
    // MODIFIERS
    // =========================================================
    modifier validWallet(address wallet) {
        require(wallet != address(0), "CreditScorer: zero address");
        _;
    }

    modifier scoreInRange(uint256 score) {
        require(score >= MIN_SCORE && score <= MAX_SCORE, "CreditScorer: score out of range");
        _;
    }

    // =========================================================
    // SCORE COMPUTATION
    // =========================================================

    /**
     * @notice Full score update — called by trusted oracle/relayer with all components.
     *         Each component score is 0–100 (representing relative performance).
     *         Final score = BASE + weighted sum normalized to 300–900 range.
     */
    function updateScore(
        address wallet,
        uint16 walletAgeScore,
        uint16 txFrequencyScore,
        uint16 repaymentScore,
        uint16 defiScore,
        uint16 attestationScore,
        uint16 aiOracleScore,
        uint16 governanceScore
    )
        external
        whenNotPaused
        nonReentrant
        onlyRole(ORACLE_ROLE)
        validWallet(wallet)
    {
        // Validate component scores are in 0-100
        require(walletAgeScore    <= 100, "CreditScorer: component > 100");
        require(txFrequencyScore  <= 100, "CreditScorer: component > 100");
        require(repaymentScore    <= 100, "CreditScorer: component > 100");
        require(defiScore         <= 100, "CreditScorer: component > 100");
        require(attestationScore  <= 100, "CreditScorer: component > 100");
        require(aiOracleScore     <= 100, "CreditScorer: component > 100");
        require(governanceScore   <= 100, "CreditScorer: component > 100");

        // Weighted sum (scaled by basis points)
        uint256 weightedSum =
            (uint256(walletAgeScore)   * weights.walletAge) +
            (uint256(txFrequencyScore) * weights.txFrequency) +
            (uint256(repaymentScore)   * weights.repaymentHistory) +
            (uint256(defiScore)        * weights.defiParticipation) +
            (uint256(attestationScore) * weights.attestationCount) +
            (uint256(aiOracleScore)    * weights.aiOracle) +
            (uint256(governanceScore)  * weights.governanceActivity);

        // Max possible weighted sum: 100 * (sum of all weights) = 100 * 9500 = 950_000
        uint256 maxWeightedSum = 100 * (
            uint256(weights.walletAge) +
            uint256(weights.txFrequency) +
            uint256(weights.repaymentHistory) +
            uint256(weights.defiParticipation) +
            uint256(weights.attestationCount) +
            uint256(weights.aiOracle) +
            uint256(weights.governanceActivity)
        );

        // Map to 300–900 range
        uint256 newScore = MIN_SCORE + ((weightedSum * (MAX_SCORE - MIN_SCORE)) / maxWeightedSum);

        // Clamp
        if (newScore < MIN_SCORE) newScore = MIN_SCORE;
        if (newScore > MAX_SCORE) newScore = MAX_SCORE;

        uint256 oldScore = scores[wallet].score;

        // Store components
        components[wallet] = ScoreComponents({
            walletAgeScore:    walletAgeScore,
            txFrequencyScore:  txFrequencyScore,
            repaymentScore:    repaymentScore,
            defiScore:         defiScore,
            attestationScore:  attestationScore,
            aiOracleScore:     aiOracleScore,
            governanceScore:   governanceScore,
            computedAt:        block.timestamp
        });

        // Store score
        scores[wallet] = ScoreData({
            score:       newScore,
            lastUpdated: block.timestamp,
            updateCount: scores[wallet].updateCount + 1,
            exists:      true
        });

        // Append to history (circular buffer)
        ScoreSnapshot[] storage hist = _history[wallet];
        if (hist.length >= MAX_HISTORY) {
            // Shift left
            for (uint256 i = 0; i < hist.length - 1; i++) {
                hist[i] = hist[i + 1];
            }
            hist[hist.length - 1] = ScoreSnapshot(newScore, block.timestamp);
        } else {
            hist.push(ScoreSnapshot(newScore, block.timestamp));
        }

        emit ScoreUpdated(wallet, oldScore, newScore, block.timestamp);
        emit ComponentsUpdated(
            wallet,
            walletAgeScore, txFrequencyScore, repaymentScore,
            defiScore, attestationScore, aiOracleScore, governanceScore
        );
    }

    /**
     * @notice Ingest only the AI oracle sub-score — updates the aiOracleScore component
     *         and recomputes total score. Used for real-time AI updates.
     */
    function ingestAIScore(address wallet, uint16 aiScore)
        external
        whenNotPaused
        onlyRole(ORACLE_ROLE)
        validWallet(wallet)
    {
        require(aiScore <= 100, "CreditScorer: aiScore > 100");
        require(scores[wallet].exists, "CreditScorer: wallet not scored yet");

        ScoreComponents storage comp = components[wallet];
        comp.aiOracleScore = aiScore;

        // Recompute full score using updated AI component
        this.updateScore(
            wallet,
            comp.walletAgeScore,
            comp.txFrequencyScore,
            comp.repaymentScore,
            comp.defiScore,
            comp.attestationScore,
            aiScore,
            comp.governanceScore
        );

        emit OracleScoreIngested(wallet, aiScore, msg.sender);
    }

    /**
     * @notice Boost or penalize repayment component when lending events fire.
     *         Called by DynamicLendingPool via SCORER_ROLE.
     */
    function recordRepaymentEvent(address wallet, bool onTime)
        external
        whenNotPaused
        onlyRole(SCORER_ROLE)
        validWallet(wallet)
    {
        if (!scores[wallet].exists) return;

        ScoreComponents storage comp = components[wallet];
        uint16 current = comp.repaymentScore;

        if (onTime) {
            comp.repaymentScore = uint16(_min(100, uint256(current) + 5));
        } else {
            comp.repaymentScore = uint16(current >= 10 ? uint256(current) - 10 : 0);
        }
    }

    // =========================================================
    // VIEW FUNCTIONS
    // =========================================================

    /// @notice Get the current credit score for a wallet (returns BASE_SCORE if unscored)
    function getScore(address wallet) external view returns (uint256) {
        if (!scores[wallet].exists) return BASE_SCORE;
        return scores[wallet].score;
    }

    /// @notice Get all score components for explainability
    function getComponents(address wallet) external view returns (ScoreComponents memory) {
        return components[wallet];
    }

    /// @notice Get score tier: Poor / Fair / Good / Very Good / Exceptional
    function getScoreTier(address wallet) external view returns (string memory) {
        uint256 score = scores[wallet].exists ? scores[wallet].score : BASE_SCORE;
        if (score < 400) return "Poor";
        if (score < 500) return "Fair";
        if (score < 650) return "Good";
        if (score < 800) return "Very Good";
        return "Exceptional";
    }

    /// @notice Retrieve historical score snapshots
    function getHistory(address wallet) external view returns (ScoreSnapshot[] memory) {
        return _history[wallet];
    }

    /// @notice Check if a wallet meets a minimum score threshold
    function meetsThreshold(address wallet, uint256 minScore) external view returns (bool) {
        if (!scores[wallet].exists) return BASE_SCORE >= minScore;
        return scores[wallet].score >= minScore;
    }

    // =========================================================
    // ADMIN FUNCTIONS
    // =========================================================

    /// @notice Update scoring weights. Total must equal 10_000 bp.
    function updateWeights(ScoringWeights calldata newWeights)
        external
        onlyRole(DEFAULT_ADMIN_ROLE)
    {
        uint256 total = uint256(newWeights.walletAge) +
            uint256(newWeights.txFrequency) +
            uint256(newWeights.repaymentHistory) +
            uint256(newWeights.defiParticipation) +
            uint256(newWeights.attestationCount) +
            uint256(newWeights.aiOracle) +
            uint256(newWeights.governanceActivity) +
            uint256(newWeights.reserved);

        require(total == 10_000, "CreditScorer: weights must sum to 10000");
        weights = newWeights;
        emit WeightsUpdated(newWeights);
    }

    function setAttestationRegistry(address registry) external onlyRole(DEFAULT_ADMIN_ROLE) {
        attestationRegistry = registry;
        emit RegistryUpdated("AttestationRegistry", registry);
    }

    function setLendingPool(address pool) external onlyRole(DEFAULT_ADMIN_ROLE) {
        lendingPool = pool;
        emit RegistryUpdated("LendingPool", pool);
    }

    function pause() external onlyRole(PAUSER_ROLE) { _pause(); }
    function unpause() external onlyRole(PAUSER_ROLE) { _unpause(); }

    // =========================================================
    // INTERNAL HELPERS
    // =========================================================
    function _min(uint256 a, uint256 b) internal pure returns (uint256) {
        return a < b ? a : b;
    }
}
