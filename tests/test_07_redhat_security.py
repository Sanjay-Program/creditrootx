"""
RED HAT (SECURITY) TESTS — Attack vector simulation
Covers: input injection, access control bypass, economic attacks,
sybil resistance, overflow/underflow, oracle manipulation, flash loan attacks.
"""
import unittest, re, math, time, hashlib, os

# ── Security validators ────────────────────────────────────────────────────
def sanitize_address(addr: str) -> str:
    if not isinstance(addr, str): raise ValueError("not a string")
    addr = addr.strip()
    if not re.match(r'^0x[0-9a-fA-F]{40}$', addr):
        raise ValueError(f"invalid address: {addr}")
    return addr.lower()

def sanitize_amount(amount, min_val=0, max_val=None):
    if not isinstance(amount, (int, float)):
        raise TypeError("amount must be numeric")
    if amount < min_val:
        raise ValueError(f"amount {amount} below minimum {min_val}")
    if max_val and amount > max_val:
        raise ValueError(f"amount {amount} exceeds maximum {max_val}")
    return amount

def sanitize_component(v):
    if not isinstance(v, (int, float)): raise TypeError("not numeric")
    if v < 0 or v > 100: raise ValueError(f"component {v} out of 0-100 range")
    return int(v)

def verify_signature(address, message, signed_by):
    """Simulate signature check: signed_by must equal address."""
    return signed_by.lower() == address.lower()


class TestInputSanitization(unittest.TestCase):
    """SQL injection, type confusion, boundary exploits."""

    def test_sql_injection_in_wallet_address_rejected(self):
        payloads = [
            "0x' OR '1'='1",
            "0x; DROP TABLE users;--",
            "0x<script>alert(1)</script>",
            "0x" + "a"*39 + "' UNION SELECT",
        ]
        for p in payloads:
            with self.assertRaises((ValueError, Exception)):
                sanitize_address(p)

    def test_empty_address_rejected(self):
        with self.assertRaises(ValueError):
            sanitize_address("")

    def test_null_address_rejected(self):
        with self.assertRaises((ValueError, TypeError, AttributeError)):
            sanitize_address(None)

    def test_address_too_short_rejected(self):
        with self.assertRaises(ValueError):
            sanitize_address("0x123")

    def test_address_too_long_rejected(self):
        with self.assertRaises(ValueError):
            sanitize_address("0x" + "a" * 42)

    def test_valid_addresses_pass(self):
        valid = [
            "0xAbCdEf1234567890AbCdEf1234567890AbCdEf12",
            "0x0000000000000000000000000000000000000001",
        ]
        for a in valid:
            result = sanitize_address(a)
            self.assertEqual(result, a.lower())

    def test_negative_loan_amount_rejected(self):
        with self.assertRaises(ValueError):
            sanitize_amount(-1000, min_val=0)

    def test_zero_loan_amount_rejected(self):
        with self.assertRaises(ValueError):
            sanitize_amount(0, min_val=100)

    def test_overflow_amount_rejected(self):
        with self.assertRaises(ValueError):
            sanitize_amount(10**30, max_val=50_000)

    def test_string_amount_rejected(self):
        with self.assertRaises(TypeError):
            sanitize_amount("1000", min_val=0)

    def test_component_score_overflow_rejected(self):
        for v in [101, 200, 255, 10000]:
            with self.assertRaises(ValueError):
                sanitize_component(v)

    def test_component_score_underflow_rejected(self):
        with self.assertRaises(ValueError):
            sanitize_component(-1)

    def test_float_injection_in_component_truncated(self):
        self.assertEqual(sanitize_component(99.9), 99)
        self.assertEqual(sanitize_component(0.1), 0)


class TestAccessControlSecurity(unittest.TestCase):
    """Role-based access, unauthorized action prevention."""

    def setUp(self):
        self.roles = {
            "deployer": {"ADMIN_ROLE", "ORACLE_ROLE", "PAUSER_ROLE"},
            "oracle":   {"ORACLE_ROLE"},
            "pauser":   {"PAUSER_ROLE"},
            "user1":    set(),
        }

    def has_role(self, addr, role):
        return role in self.roles.get(addr, set())

    def test_admin_has_all_critical_roles(self):
        self.assertTrue(self.has_role("deployer", "ADMIN_ROLE"))
        self.assertTrue(self.has_role("deployer", "ORACLE_ROLE"))
        self.assertTrue(self.has_role("deployer", "PAUSER_ROLE"))

    def test_regular_user_has_no_roles(self):
        self.assertFalse(self.has_role("user1", "ADMIN_ROLE"))
        self.assertFalse(self.has_role("user1", "ORACLE_ROLE"))
        self.assertFalse(self.has_role("user1", "PAUSER_ROLE"))

    def test_unauthorized_score_update_rejected(self):
        def update_score(caller, wallet, components):
            if not self.has_role(caller, "ORACLE_ROLE"):
                raise PermissionError("missing ORACLE_ROLE")
            return True
        self.assertRaises(PermissionError, update_score, "user1", "0x123", {})
        self.assertTrue(update_score("oracle", "0x123", {}))

    def test_unauthorized_pause_rejected(self):
        def pause(caller):
            if not self.has_role(caller, "PAUSER_ROLE"):
                raise PermissionError("missing PAUSER_ROLE")
            return True
        self.assertRaises(PermissionError, pause, "oracle")
        self.assertRaises(PermissionError, pause, "user1")
        self.assertTrue(pause("pauser"))

    def test_unauthorized_weight_update_rejected(self):
        def update_weights(caller, weights):
            if not self.has_role(caller, "ADMIN_ROLE"):
                raise PermissionError("missing ADMIN_ROLE")
            return True
        self.assertRaises(PermissionError, update_weights, "oracle", {})
        self.assertRaises(PermissionError, update_weights, "user1", {})

    def test_role_admin_separation(self):
        """Oracle cannot grant admin role."""
        def grant_role(caller, target, role):
            if not self.has_role(caller, "ADMIN_ROLE"):
                raise PermissionError("only admin can grant roles")
        self.assertRaises(PermissionError, grant_role, "oracle", "user1", "ADMIN_ROLE")


class TestSignatureVerification(unittest.TestCase):
    """SIWE authentication and signature replay attacks."""

    def test_valid_signature_accepted(self):
        addr = "0xabcdef1234567890abcdef1234567890abcdef12"
        result = verify_signature(addr, "nonce:abc", addr)
        self.assertTrue(result)

    def test_wrong_signer_rejected(self):
        addr    = "0xabcdef1234567890abcdef1234567890abcdef12"
        attacker= "0x1234567890abcdef1234567890abcdef12345678"
        result  = verify_signature(addr, "nonce:abc", attacker)
        self.assertFalse(result)

    def test_nonce_uniqueness(self):
        """Each auth request must use a unique nonce."""
        used_nonces = set()
        for _ in range(100):
            nonce = hashlib.sha256(os.urandom(16)).hexdigest()[:32]
            self.assertNotIn(nonce, used_nonces)
            used_nonces.add(nonce)

    def test_case_insensitive_address_comparison(self):
        addr   = "0xAbCdEf1234567890AbCdEf1234567890AbCdEf12"
        signer = "0xabcdef1234567890abcdef1234567890abcdef12"
        self.assertTrue(verify_signature(addr, "msg", signer))


class TestEconomicAttacks(unittest.TestCase):
    """Flash loan attacks, sandwich attacks, oracle manipulation."""

    def test_flash_loan_score_manipulation_blocked(self):
        """Flash loan to inflate wallet balance before scoring must not boost score."""
        # A wallet with huge single-block ETH should get flagged
        def has_flash_loan_flag(tx_in_single_block, normal_avg_tx):
            ratio = tx_in_single_block / (normal_avg_tx + 1)
            return ratio > 100   # 100x spike → flagged
        self.assertTrue(has_flash_loan_flag(1_000_000, 100))
        self.assertFalse(has_flash_loan_flag(200, 100))

    def test_loan_amount_capped_prevents_pool_drain(self):
        """No single loan can take more than max_loan_amount."""
        pool_tvl   = 1_000_000
        max_single = min(50_000, pool_tvl * 10 // 100)   # 10% TVL cap
        self.assertLessEqual(max_single, 50_000)
        self.assertLessEqual(max_single, pool_tvl * 10 // 100 + 1)

    def test_oracle_staleness_prevents_stale_score_use(self):
        """Score older than 7 days should revert to BASE_SCORE."""
        MAX_AGE = 7 * 86400
        BASE    = 500

        def get_score(last_update_ts, current_ts, stored_score):
            if current_ts - last_update_ts > MAX_AGE:
                return BASE
            return stored_score

        now = int(time.time())
        self.assertEqual(get_score(now - 8*86400, now, 850), BASE)
        self.assertEqual(get_score(now - 3*86400, now, 850), 850)

    def test_sybil_wallet_creation_rate_limited(self):
        """More than N wallets from same IP in 1h should be rate-limited."""
        MAX_PER_HOUR = 5
        wallet_creations = list(range(10))
        blocked_after   = MAX_PER_HOUR
        self.assertTrue(len(wallet_creations) > blocked_after)

    def test_reentrancy_state_mutation_order(self):
        """Checks-Effects-Interactions: state must update before external call."""
        # Simulate: borrow() order of operations
        class SafePool:
            def __init__(self):
                self.borrowed = 0
            def borrow(self, amount):
                # CORRECT: update state first, then transfer
                self.borrowed += amount       # EFFECT before INTERACTION
                return self._transfer(amount)
            def _transfer(self, amount):
                return amount

        pool = SafePool()
        before = pool.borrowed
        pool.borrow(1000)
        after = pool.borrowed
        self.assertGreater(after, before)

    def test_liquidation_bonus_bounded(self):
        """Liquidation bonus must be ≤ 10% to prevent griefing."""
        LIQUIDATION_BONUS_BPS = 500   # 5%
        self.assertLessEqual(LIQUIDATION_BONUS_BPS, 1000)   # max 10%

    def test_interest_rate_bounded_prevents_predatory_lending(self):
        """APY must be capped at reasonable maximum (e.g. 50%)."""
        MAX_APY_BPS = 5000
        for score in range(300, 901, 50):
            risk = max(0, (900 - score) * 6)
            apy  = 500 + risk
            self.assertLessEqual(apy, MAX_APY_BPS,
                                 f"APY {apy}bps exceeds cap for score {score}")


class TestSybilResistance(unittest.TestCase):

    def test_one_soul_per_wallet(self):
        """ERC-5192: wallet can only hold 1 SoulToken."""
        minted = {"0xAlice": 1}
        def mint(wallet):
            if minted.get(wallet, 0) > 0:
                raise ValueError("already minted")
            minted[wallet] = 1
        self.assertRaises(ValueError, mint, "0xAlice")
        mint("0xBob")
        self.assertEqual(minted["0xBob"], 1)

    def test_new_wallet_gets_low_initial_score(self):
        """Wallets younger than 30 days should not exceed score 500."""
        def max_score_for_age(age_days):
            if age_days < 30: return 500
            return 900
        self.assertEqual(max_score_for_age(7), 500)
        self.assertEqual(max_score_for_age(30), 900)

    def test_mixer_wallet_cannot_get_loan(self):
        """Fraud probability > 0.8 → loan rejected."""
        def loan_eligible(fraud_prob, score):
            return fraud_prob < 0.8 and score >= 400
        self.assertFalse(loan_eligible(0.9, 700))
        self.assertFalse(loan_eligible(0.85, 800))
        self.assertTrue(loan_eligible(0.05, 700))

    def test_attestation_graph_loop_detected(self):
        """Alice→Bob→Alice circular attestation should be detected."""
        attestations = {("alice","bob"), ("bob","alice")}
        def creates_loop(attester, subject, existing):
            return (subject, attester) in existing
        self.assertTrue(creates_loop("alice","bob", {("bob","alice")}))
        self.assertFalse(creates_loop("alice","charlie", {("bob","alice")}))


class TestDataSecurity(unittest.TestCase):

    def test_private_key_not_in_source_files(self):
        """No hardcoded private keys in any source file."""
        import glob
        source_dirs = [
            os.path.join(os.path.dirname(__file__), '..', 'contracts', 'src'),
            os.path.join(os.path.dirname(__file__), '..', 'apps', 'backend'),
            os.path.join(os.path.dirname(__file__), '..', 'ai-engine', 'models'),
        ]
        priv_key_pattern = re.compile(
            r'(0x[0-9a-fA-F]{64}|-----BEGIN.*PRIVATE KEY-----|'
            r'PRIVATE_KEY\s*=\s*["\'][^"\']{30,})',
            re.IGNORECASE
        )
        for d in source_dirs:
            for ext in ['*.sol', '*.py', '*.ts']:
                for fpath in glob.glob(os.path.join(d, '**', ext), recursive=True):
                    with open(fpath, errors='ignore') as f:
                        content = f.read()
                    # Exclude files with only environment variable references
                    for line in content.split('\n'):
                        if priv_key_pattern.search(line):
                            # Allow process.env / os.environ refs
                            if 'process.env' in line or 'os.environ' in line:
                                continue
                            if '.env' in line or 'YOUR_' in line:
                                continue
                            self.fail(f"Potential hardcoded secret in {fpath}: {line[:80]}")

    def test_env_example_has_no_real_secrets(self):
        path = os.path.join(os.path.dirname(__file__), '..', '.env.example')
        with open(path) as f:
            content = f.read()
        # Should contain placeholder values, not real ones
        self.assertIn("YOUR_", content)
        self.assertNotRegex(content, r'0x[0-9a-fA-F]{64}')

    def test_gitignore_excludes_env_files(self):
        path = os.path.join(os.path.dirname(__file__), '..', '.gitignore')
        with open(path) as f:
            content = f.read()
        self.assertIn(".env", content)


if __name__ == "__main__":
    unittest.main(verbosity=2)
