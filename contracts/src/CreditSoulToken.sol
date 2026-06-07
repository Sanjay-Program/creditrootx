// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import "@openzeppelin/contracts/token/ERC721/extensions/ERC721URIStorage.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/Pausable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/**
 * @title CreditSoulToken
 * @notice ERC-5192 / ERC5192 Soulbound NFT — non-transferable decentralized financial identity.
 *         One token per wallet. Dynamic metadata with credit score, risk tier, attestation count.
 */
contract CreditSoulToken is ERC721URIStorage, AccessControl, Pausable, ReentrancyGuard {

    error SoulboundTransferNotAllowed();

    // ERC-5192 Events
    event Locked(uint256 tokenId);
    event Unlocked(uint256 tokenId);

    bytes32 public constant MINTER_ROLE  = keccak256("MINTER_ROLE");
    bytes32 public constant UPDATER_ROLE = keccak256("UPDATER_ROLE");
    bytes32 public constant PAUSER_ROLE  = keccak256("PAUSER_ROLE");

    struct IdentityData {
        uint256 tokenId;
        uint256 creditScore;
        uint256 mintedAt;
        uint256 lastUpdated;
        uint32  attestationCount;
        uint32  loanCount;
        uint32  repaymentCount;
        string  scoreTier;
        string  riskBand;
        bool    kycVerified;
        bool    didLinked;
    }

    uint256 private _tokenIdCounter;

    mapping(address => uint256)      public walletToToken;
    mapping(uint256 => IdentityData) public identities;
    mapping(address => bool)         public hasIdentity;

    string  public baseMetadataURI;
    address public creditScorer;

    event IdentityMinted(address indexed wallet, uint256 indexed tokenId, uint256 timestamp);
    event IdentityUpdated(address indexed wallet, uint256 indexed tokenId, uint256 newScore, string newTier, uint256 timestamp);
    event KYCStatusUpdated(address indexed wallet, bool verified);
    event DIDLinked(address indexed wallet, string did);

    constructor(address admin, string memory _baseMetadataURI)
        ERC721("CreditSoul Identity", "CSID")
    {
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(MINTER_ROLE, admin);
        _grantRole(PAUSER_ROLE, admin);
        baseMetadataURI = _baseMetadataURI;
    }

    /// @notice ERC-5192: all tokens are permanently locked
    function locked(uint256) external pure returns (bool) { return true; }

    /// @notice Enforce soulbound: block transfers between non-zero addresses
    function _update(address to, uint256 tokenId, address auth)
        internal override returns (address)
    {
        address from = _ownerOf(tokenId);
        require(from == address(0) || to == address(0), "CreditSoulToken: soulbound");
        return super._update(to, tokenId, auth);
    }

    function mintIdentity(address wallet, uint256 initialScore, string calldata metadataURI)
        external whenNotPaused nonReentrant onlyRole(MINTER_ROLE) returns (uint256)
    {
        require(wallet != address(0), "zero address");
        require(!hasIdentity[wallet], "identity exists");

        _tokenIdCounter++;
        uint256 tokenId = _tokenIdCounter;

        _safeMint(wallet, tokenId);
        _setTokenURI(tokenId, metadataURI);

        walletToToken[wallet] = tokenId;
        hasIdentity[wallet]   = true;
        identities[tokenId]   = IdentityData({
            tokenId:          tokenId,
            creditScore:      initialScore,
            mintedAt:         block.timestamp,
            lastUpdated:      block.timestamp,
            attestationCount: 0,
            loanCount:        0,
            repaymentCount:   0,
            scoreTier:        _computeTier(initialScore),
            riskBand:         _computeRiskBand(initialScore),
            kycVerified:      false,
            didLinked:        false
        });

        emit Locked(tokenId);
        emit IdentityMinted(wallet, tokenId, block.timestamp);
        return tokenId;
    }

    function updateReputation(address wallet, uint256 newScore, string calldata newMetadataURI)
        external whenNotPaused onlyRole(UPDATER_ROLE)
    {
        require(hasIdentity[wallet], "no identity");
        uint256 tokenId = walletToToken[wallet];
        IdentityData storage id = identities[tokenId];
        id.creditScore = newScore;
        id.scoreTier   = _computeTier(newScore);
        id.riskBand    = _computeRiskBand(newScore);
        id.lastUpdated = block.timestamp;
        _setTokenURI(tokenId, newMetadataURI);
        emit IdentityUpdated(wallet, tokenId, newScore, id.scoreTier, block.timestamp);
    }

    function incrementAttestation(address wallet) external onlyRole(UPDATER_ROLE) {
        require(hasIdentity[wallet], "no identity");
        identities[walletToToken[wallet]].attestationCount++;
    }

    function recordLoan(address wallet) external onlyRole(UPDATER_ROLE) {
        require(hasIdentity[wallet], "no identity");
        identities[walletToToken[wallet]].loanCount++;
    }

    function recordRepayment(address wallet) external onlyRole(UPDATER_ROLE) {
        require(hasIdentity[wallet], "no identity");
        identities[walletToToken[wallet]].repaymentCount++;
    }

    function setKYCStatus(address wallet, bool verified) external onlyRole(UPDATER_ROLE) {
        require(hasIdentity[wallet], "no identity");
        identities[walletToToken[wallet]].kycVerified = verified;
        emit KYCStatusUpdated(wallet, verified);
    }

    function linkDID(address wallet, string calldata did) external onlyRole(UPDATER_ROLE) {
        require(hasIdentity[wallet], "no identity");
        identities[walletToToken[wallet]].didLinked = true;
        emit DIDLinked(wallet, did);
    }

    function getIdentity(address wallet) external view returns (IdentityData memory) {
        require(hasIdentity[wallet], "no identity");
        return identities[walletToToken[wallet]];
    }

    function totalSupply() external view returns (uint256) { return _tokenIdCounter; }

    function setCreditScorer(address scorer) external onlyRole(DEFAULT_ADMIN_ROLE) {
        creditScorer = scorer;
        _grantRole(MINTER_ROLE, scorer);
        _grantRole(UPDATER_ROLE, scorer);
    }

    function setBaseMetadataURI(string calldata uri) external onlyRole(DEFAULT_ADMIN_ROLE) {
        baseMetadataURI = uri;
    }

    function pause()   external onlyRole(PAUSER_ROLE) { _pause(); }
    function unpause() external onlyRole(PAUSER_ROLE) { _unpause(); }

    function _computeTier(uint256 score) internal pure returns (string memory) {
        if (score < 400) return "Poor";
        if (score < 500) return "Fair";
        if (score < 650) return "Good";
        if (score < 800) return "Very Good";
        return "Exceptional";
    }

    function _computeRiskBand(uint256 score) internal pure returns (string memory) {
        if (score < 400) return "F";
        if (score < 500) return "D";
        if (score < 650) return "C";
        if (score < 750) return "B";
        return "A";
    }

    function supportsInterface(bytes4 interfaceId)
        public view override(ERC721URIStorage, AccessControl) returns (bool)
    {
        return interfaceId == 0xb45a3c0e || super.supportsInterface(interfaceId);
    }
}
