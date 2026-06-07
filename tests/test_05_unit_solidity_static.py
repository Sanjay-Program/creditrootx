"""
UNIT TESTS — Solidity contract source code static analysis
Tests: correct imports, modifier usage, event emissions, access control patterns,
reentrancy guards, pausable pattern, require/revert patterns.
"""
import unittest, re, os

CONTRACTS_DIR = os.path.join(os.path.dirname(__file__), '..', 'contracts', 'src')

def read(filename):
    path = os.path.join(CONTRACTS_DIR, filename)
    with open(path) as f:
        return f.read()

CONTRACTS = [
    "CreditScorer.sol", "CreditSoulToken.sol", "AttestationRegistry.sol",
    "DynamicLendingPool.sol", "ReputationStaking.sol",
    "GovernanceToken.sol", "DAOGovernor.sol", "TreasuryVault.sol",
]


class TestSolidityStructure(unittest.TestCase):

    def test_all_contract_files_exist(self):
        for c in CONTRACTS:
            path = os.path.join(CONTRACTS_DIR, c)
            self.assertTrue(os.path.isfile(path), f"Missing: {c}")

    def test_all_use_spdx_license(self):
        for c in CONTRACTS:
            src = read(c)
            self.assertIn("SPDX-License-Identifier", src, f"{c} missing SPDX")

    def test_all_pin_solidity_version(self):
        for c in CONTRACTS:
            src = read(c)
            self.assertRegex(src, r'pragma solidity \^?0\.8\.',
                             f"{c} missing/wrong pragma")

    def test_critical_contracts_have_reentrancy_guard(self):
        critical = ["DynamicLendingPool.sol", "ReputationStaking.sol",
                    "TreasuryVault.sol"]
        for c in critical:
            src = read(c)
            self.assertIn("ReentrancyGuard", src, f"{c} missing ReentrancyGuard")

    def test_critical_contracts_are_pausable(self):
        pausable = ["DynamicLendingPool.sol", "AttestationRegistry.sol",
                    "CreditScorer.sol"]
        for c in pausable:
            src = read(c)
            self.assertIn("Pausable", src, f"{c} missing Pausable")

    def test_all_have_access_control(self):
        for c in CONTRACTS:
            src = read(c)
            has_ac = ("AccessControl" in src or "Ownable" in src
                      or "onlyOwner" in src or "onlyRole" in src)
            self.assertTrue(has_ac, f"{c} missing access control")

    def test_credit_scorer_has_score_updated_event(self):
        src = read("CreditScorer.sol")
        self.assertIn("ScoreUpdated", src)
        self.assertIn("event ScoreUpdated", src)

    def test_lending_pool_has_loan_events(self):
        src = read("DynamicLendingPool.sol")
        for ev in ["LoanIssued", "LoanRepaid"]:
            self.assertIn(f"event {ev}", src, f"Missing event: {ev}")

    def test_soul_token_implements_erc5192(self):
        src = read("CreditSoulToken.sol")
        self.assertIn("ERC5192", src)
        self.assertIn("locked(", src)

    def test_soul_token_blocks_transfer(self):
        src = read("CreditSoulToken.sol")
        has_block = ("SoulboundTransferNotAllowed" in src or
                     "revert" in src.lower() and "transfer" in src.lower() or
                     "transfer" in src and "revert" in src)
        self.assertTrue(has_block, "CreditSoulToken must block transfers")

    def test_dao_governor_has_timelock(self):
        src = read("DAOGovernor.sol")
        self.assertIn("TimelockController", src)

    def test_treasury_vault_has_withdrawal_events(self):
        src = read("TreasuryVault.sol")
        self.assertIn("event", src)

    def test_no_tx_origin_usage(self):
        """tx.origin is dangerous — should not be used for auth."""
        for c in CONTRACTS:
            src = read(c)
            # Allow tx.origin only in comments
            lines = [l for l in src.split('\n')
                     if 'tx.origin' in l and not l.strip().startswith('//')]
            self.assertEqual(len(lines), 0,
                             f"{c} uses tx.origin in non-comment: {lines}")

    def test_no_floating_pragma(self):
        """Pragma must not be floating (>=0.8.0)."""
        for c in CONTRACTS:
            src = read(c)
            self.assertNotRegex(src, r'pragma solidity >=',
                                f"{c} has floating pragma")

    def test_lending_pool_has_nonreentrant_on_borrow(self):
        src = read("DynamicLendingPool.sol")
        # Find borrow function and check it has nonReentrant
        borrow_match = re.search(
            r'function borrow[^{]*\{', src, re.DOTALL)
        if borrow_match:
            func_sig = borrow_match.group()
            self.assertIn("nonReentrant", func_sig,
                          "borrow() must use nonReentrant")

    def test_governance_token_uses_erc20_votes(self):
        src = read("GovernanceToken.sol")
        self.assertIn("ERC20Votes", src)

    def test_attestation_registry_has_slash_function(self):
        src = read("AttestationRegistry.sol")
        self.assertIn("slash", src.lower())

    def test_credit_scorer_has_oracle_role(self):
        src = read("CreditScorer.sol")
        has_oracle = ("ORACLE_ROLE" in src or "ORACLE" in src or
                      "oracleRole" in src)
        self.assertTrue(has_oracle, "CreditScorer must have oracle role")

    def test_no_selfdestruct(self):
        """selfdestruct is deprecated and dangerous."""
        for c in CONTRACTS:
            src = read(c)
            lines = [l for l in src.split('\n')
                     if 'selfdestruct' in l and not l.strip().startswith('//')]
            self.assertEqual(len(lines), 0, f"{c} uses selfdestruct: {lines}")

    def test_score_range_constants(self):
        src = read("CreditScorer.sol")
        self.assertIn("300", src)   # MIN_SCORE
        self.assertIn("900", src)   # MAX_SCORE


class TestDeployScript(unittest.TestCase):

    def test_deploy_script_exists(self):
        path = os.path.join(os.path.dirname(__file__), '..', 'contracts',
                            'scripts', 'deploy.ts')
        self.assertTrue(os.path.isfile(path))

    def test_deploy_script_deploys_all_contracts(self):
        path = os.path.join(os.path.dirname(__file__), '..', 'contracts',
                            'scripts', 'deploy.ts')
        with open(path) as f:
            src = f.read()
        expected = ["CreditScorer", "CreditSoulToken", "DynamicLendingPool",
                    "GovernanceToken", "TreasuryVault"]
        for name in expected:
            self.assertIn(name, src, f"deploy.ts missing: {name}")

    def test_hardhat_config_has_networks(self):
        path = os.path.join(os.path.dirname(__file__), '..', 'contracts',
                            'hardhat.config.ts')
        with open(path) as f:
            src = f.read()
        for network in ["sepolia", "amoy"]:
            self.assertIn(network, src, f"hardhat.config missing network: {network}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
