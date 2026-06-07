// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/**
 * @title AttestationRegistry
 * @notice Community vouching system with reputation-weighted attestations.
 *         Attesters stake CRT to vouch for borrowers.
 *         Malicious attesters are slashed.
 */
contract AttestationRegistry is AccessControl, Pausable, ReentrancyGuard {

    bytes32 public constant SLASHER_ROLE  = keccak256("SLASHER_ROLE");
    bytes32 public constant PAUSER_ROLE   = keccak256("PAUSER_ROLE");

    struct Attestation {
        address attester;
        address subject;
        uint256 weight;         // based on attester reputation score
        uint256 stakedAmount;   // CRT staked
        uint256 timestamp;
        bool    active;
        bool    revoked;
        string  metadataURI;   // IPFS CID with attestation details
    }

    struct AttesterProfile {
        uint256 totalAttestations;
        uint256 activeAttestations;
        uint256 successfulAttestations;
        uint256 slashedAmount;
        uint256 reputationScore;    // 0–100
        bool    banned;
    }

    uint256 private _attestationCounter;
    uint256 public  minStakeAmount = 10 ether;   // in CRT (18 decimals)
    uint256 public  maxAttestationsPerSubject = 10;

    /// attestation ID → Attestation
    mapping(uint256 => Attestation) public attestations;
    /// attester → AttesterProfile
    mapping(address => AttesterProfile) public attesterProfiles;
    /// subject → list of attestation IDs
    mapping(address => uint256[]) public subjectAttestations;
    /// attester → subject → attestation ID (0 = none)
    mapping(address => mapping(address => uint256)) public attesterToSubject;

    address public governanceToken;     // CRT token address
    address public creditScorer;        // CreditScorer for weight lookup

    event AttestationCreated(uint256 indexed id, address indexed attester, address indexed subject, uint256 weight, uint256 staked);
    event AttestationRevoked(uint256 indexed id, address indexed attester, address indexed subject);
    event AttesterSlashed(address indexed attester, uint256 amount, string reason);
    event AttesterBanned(address indexed attester);
    event MinStakeUpdated(uint256 newMin);

    constructor(address admin) {
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(SLASHER_ROLE, admin);
        _grantRole(PAUSER_ROLE, admin);
    }

    /**
     * @notice Create an attestation vouching for a subject.
     * @dev    Attester must approve CRT tokens first. Weight derived from attester reputation.
     */
    function attest(
        address subject,
        uint256 stakedAmount,
        string calldata metadataURI
    )
        external whenNotPaused nonReentrant returns (uint256)
    {
        require(subject != address(0), "zero address");
        require(subject != msg.sender, "self attestation");
        require(stakedAmount >= minStakeAmount, "insufficient stake");
        require(attesterToSubject[msg.sender][subject] == 0, "already attested");
        require(subjectAttestations[subject].length < maxAttestationsPerSubject, "max attestations");
        require(!attesterProfiles[msg.sender].banned, "attester banned");

        // Transfer CRT from attester (requires pre-approval)
        // In production, integrate IERC20 transfer here
        // IERC20(governanceToken).transferFrom(msg.sender, address(this), stakedAmount);

        uint256 weight = _computeWeight(msg.sender, stakedAmount);

        _attestationCounter++;
        uint256 id = _attestationCounter;

        attestations[id] = Attestation({
            attester:    msg.sender,
            subject:     subject,
            weight:      weight,
            stakedAmount:stakedAmount,
            timestamp:   block.timestamp,
            active:      true,
            revoked:     false,
            metadataURI: metadataURI
        });

        subjectAttestations[subject].push(id);
        attesterToSubject[msg.sender][subject] = id;

        AttesterProfile storage profile = attesterProfiles[msg.sender];
        profile.totalAttestations++;
        profile.activeAttestations++;

        emit AttestationCreated(id, msg.sender, subject, weight, stakedAmount);
        return id;
    }

    /// @notice Attester revokes their own attestation and reclaims stake
    function revokeAttestation(uint256 attestationId) external whenNotPaused nonReentrant {
        Attestation storage att = attestations[attestationId];
        require(att.attester == msg.sender, "not attester");
        require(att.active, "not active");

        att.active  = false;
        att.revoked = true;

        attesterProfiles[msg.sender].activeAttestations--;
        attesterToSubject[msg.sender][att.subject] = 0;

        // Return stake
        // IERC20(governanceToken).transfer(msg.sender, att.stakedAmount);

        emit AttestationRevoked(attestationId, msg.sender, att.subject);
    }

    /// @notice Slash attester stake for fraudulent attestation
    function slashAttester(address attester, uint256 slashAmount, string calldata reason)
        external onlyRole(SLASHER_ROLE)
    {
        require(slashAmount > 0, "zero slash");
        AttesterProfile storage profile = attesterProfiles[attester];
        profile.slashedAmount   += slashAmount;
        profile.reputationScore  = profile.reputationScore >= 20
            ? profile.reputationScore - 20 : 0;

        // Send slashed amount to treasury
        // IERC20(governanceToken).transfer(treasury, slashAmount);

        emit AttesterSlashed(attester, slashAmount, reason);

        if (profile.reputationScore == 0) {
            profile.banned = true;
            emit AttesterBanned(attester);
        }
    }

    // =========================================================
    // VIEW FUNCTIONS
    // =========================================================

    function getSubjectAttestations(address subject) external view returns (uint256[] memory) {
        return subjectAttestations[subject];
    }

    function getTotalAttestationWeight(address subject) external view returns (uint256 total) {
        uint256[] memory ids = subjectAttestations[subject];
        for (uint256 i = 0; i < ids.length; i++) {
            Attestation storage att = attestations[ids[i]];
            if (att.active) total += att.weight;
        }
    }

    function getAttestationCount(address subject) external view returns (uint256 count) {
        uint256[] memory ids = subjectAttestations[subject];
        for (uint256 i = 0; i < ids.length; i++) {
            if (attestations[ids[i]].active) count++;
        }
    }

    // =========================================================
    // ADMIN
    // =========================================================
    function setMinStake(uint256 amount) external onlyRole(DEFAULT_ADMIN_ROLE) {
        minStakeAmount = amount;
        emit MinStakeUpdated(amount);
    }

    function setGovernanceToken(address token) external onlyRole(DEFAULT_ADMIN_ROLE) {
        governanceToken = token;
    }

    function setCreditScorer(address scorer) external onlyRole(DEFAULT_ADMIN_ROLE) {
        creditScorer = scorer;
    }

    function pause()   external onlyRole(PAUSER_ROLE) { _pause(); }
    function unpause() external onlyRole(PAUSER_ROLE) { _unpause(); }

    // =========================================================
    // INTERNAL
    // =========================================================
    function _computeWeight(address attester, uint256 staked) internal view returns (uint256) {
        AttesterProfile storage profile = attesterProfiles[attester];
        uint256 repMultiplier = 50 + (profile.reputationScore / 2); // 50–100
        uint256 stakeWeight   = staked / minStakeAmount;             // 1x per min stake
        return (stakeWeight * repMultiplier) / 100;
    }
}
