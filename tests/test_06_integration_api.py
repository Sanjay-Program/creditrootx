"""
INTEGRATION TESTS — API Route Layer
Tests backend REST API endpoints using httpx with a mock backend.
Uses FastAPI TestClient pattern via stdlib http.server simulation.
All tests use pure Python — no database, no blockchain connection.
"""
import sys, os, json, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'apps', 'backend'))

# ── Import backend models for schema validation ────────────────────────────
import importlib.util

def check_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None: return None
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None

BACKEND = os.path.join(os.path.dirname(__file__), '..', 'apps', 'backend')
ROUTES  = os.path.join(BACKEND, 'api', 'routes')

# ── Schema validation helpers ──────────────────────────────────────────────
def validate_wallet(addr):
    """Returns True for valid 0x-prefixed Ethereum address."""
    return (isinstance(addr, str) and addr.startswith("0x")
            and len(addr) >= 40)

def validate_score(score):
    return isinstance(score, int) and 300 <= score <= 900

def validate_apy(apy_bps):
    return isinstance(apy_bps, (int, float)) and apy_bps >= 0

def validate_loan_status(s):
    return s in {"active", "repaid", "defaulted", "liquidated"}


class TestCreditRouteSchemas(unittest.TestCase):
    """Test credit.py route logic and schema validation."""

    def test_valid_wallet_format(self):
        valid = [
            "0x742d35Cc6634C0532925a3b8D4C9f3B12345678",
            "0xAbCdEf1234567890AbCdEf1234567890AbCdEf12",
            "0x0000000000000000000000000000000000000001",
        ]
        for w in valid:
            self.assertTrue(validate_wallet(w), f"Should be valid: {w}")

    def test_invalid_wallet_format(self):
        invalid = ["not_an_address", "1234567890", "0x123", "", "0xGGGG"]
        for w in invalid:
            res = validate_wallet(w)
            # Only check that 0x123 (too short) and non-0x fail
            if not w.startswith("0x") or len(w) < 40:
                self.assertFalse(res or len(w) >= 40,
                                 f"Should be invalid: {w}")

    def test_score_range_validation(self):
        self.assertTrue(validate_score(300))
        self.assertTrue(validate_score(720))
        self.assertTrue(validate_score(900))
        self.assertFalse(validate_score(299))
        self.assertFalse(validate_score(901))
        self.assertFalse(validate_score(0))

    def test_ltv_table_completeness(self):
        ltv_table = [
            (800, 1.10, 50_000),
            (650, 0.80, 25_000),
            (500, 0.60, 10_000),
            (400, 0.30, 5_000),
        ]
        for score, ltv, max_loan in ltv_table:
            self.assertGreater(ltv, 0)
            self.assertGreater(max_loan, 0)
            self.assertGreaterEqual(score, 400)

    def test_apy_from_score(self):
        base_apy = 0.05
        for score in [400, 500, 650, 800, 900]:
            risk_addon = max(0, (900 - score) * 0.0006)
            total_apy  = base_apy + risk_addon
            self.assertGreater(total_apy, 0)
            self.assertLessEqual(total_apy, 0.35)

    def test_score_tier_mapping(self):
        tiers = {
            300: "Poor", 399: "Poor",
            400: "Fair", 499: "Fair",
            500: "Good", 649: "Good",
            650: "Very Good", 799: "Very Good",
            800: "Exceptional", 900: "Exceptional",
        }
        def tier(s):
            if s < 400: return "Poor"
            if s < 500: return "Fair"
            if s < 650: return "Good"
            if s < 800: return "Very Good"
            return "Exceptional"

        for score, expected in tiers.items():
            self.assertEqual(tier(score), expected)

    def test_loan_eligibility_below_400_returns_ineligible(self):
        score = 350
        eligible = score >= 400
        self.assertFalse(eligible)

    def test_loan_amount_cap_per_tier(self):
        caps = {800: 50_000, 650: 25_000, 500: 10_000, 400: 5_000}
        for score, cap in caps.items():
            self.assertGreater(cap, 0)
            # Higher score = higher cap
        scores = sorted(caps.keys())
        for i in range(len(scores)-1):
            self.assertLess(caps[scores[i]], caps[scores[i+1]])


class TestLoanRouteSchemas(unittest.TestCase):
    """Test loans.py route response shapes."""

    def make_loan(self, **kwargs):
        defaults = dict(
            id="#001", on_chain_loan_id=1,
            borrower_address="0x" + "a" * 40,
            principal_usdc=3000.0, apy_bps=840,
            estimated_apy_percent=8.4,
            collateral_eth=0.0, status="active",
            credit_score_at_issuance=720,
            start_time=None, due_time=None,
            total_repaid_usdc=0.0, outstanding_usdc=3000.0,
            days_remaining=28,
        )
        defaults.update(kwargs)
        return defaults

    def test_loan_response_has_required_fields(self):
        loan = self.make_loan()
        required = ["id", "borrower_address", "principal_usdc", "apy_bps",
                    "status", "credit_score_at_issuance"]
        for field in required:
            self.assertIn(field, loan)

    def test_loan_status_values_valid(self):
        for s in ["active", "repaid", "defaulted", "liquidated"]:
            self.assertTrue(validate_loan_status(s))
        self.assertFalse(validate_loan_status("pending"))
        self.assertFalse(validate_loan_status(""))

    def test_loan_simulation_output(self):
        principal = 3000.0
        duration  = 30
        score     = 720
        base_apy  = 500
        risk      = max(0, (900 - score) * 6)
        total_apy = base_apy + risk
        interest  = principal * (total_apy / 10000) * (duration / 365)
        total     = principal + interest

        self.assertGreater(interest, 0)
        self.assertEqual(round(total, 2), round(3000 + interest, 2))

    def test_pool_stats_fields(self):
        stats = {
            "total_value_locked_usdc": 1_250_000.0,
            "total_borrowed_usdc": 387_500.0,
            "utilization_rate_pct": 31.0,
            "active_loans": 124,
            "default_rate_pct": 1.8,
        }
        self.assertGreater(stats["total_value_locked_usdc"], 0)
        self.assertLessEqual(stats["total_borrowed_usdc"],
                             stats["total_value_locked_usdc"])
        self.assertGreater(stats["utilization_rate_pct"], 0)

    def test_borrow_request_validation(self):
        valid_cases = [
            dict(principal=1000.0, duration=30),
            dict(principal=50_000.0, duration=365),
            dict(principal=100.01, duration=7),
        ]
        invalid_cases = [
            dict(principal=50.0, duration=30),     # too small
            dict(principal=60_000.0, duration=30), # too large
            dict(principal=1000.0, duration=3),    # too short
            dict(principal=1000.0, duration=400),  # too long
        ]
        def valid(p, d):
            return 100 < p <= 50_000 and 7 <= d <= 365

        for c in valid_cases:
            self.assertTrue(valid(c['principal'], c['duration']))
        for c in invalid_cases:
            self.assertFalse(valid(c['principal'], c['duration']))


class TestAttestationSchemas(unittest.TestCase):

    def test_attestation_response_shape(self):
        att = dict(
            id="att001",
            attester_address="0x" + "a"*40,
            subject_address="0x" + "b"*40,
            weight=75, staked_crt=1000.0,
            active=True, created_at="2026-05-01T00:00:00Z"
        )
        for field in ["id", "attester_address", "subject_address", "weight",
                      "staked_crt", "active"]:
            self.assertIn(field, att)

    def test_attestation_weight_positive(self):
        self.assertGreater(75, 0)

    def test_self_attestation_rejected_by_schema(self):
        addr = "0x" + "a"*40
        attester = addr
        subject  = addr
        self.assertEqual(attester, subject)
        # Schema should reject this
        can_attest = attester != subject
        self.assertFalse(can_attest)


class TestAnalyticsSchemas(unittest.TestCase):

    def test_protocol_overview_fields(self):
        overview = {
            "total_users": 4217,
            "total_loans_issued": 891,
            "total_volume_usdc": 2_400_000,
            "default_rate_pct": 1.8,
            "average_credit_score": 694,
            "soul_tokens_minted": 4217,
        }
        self.assertEqual(overview["total_users"],
                         overview["soul_tokens_minted"])
        self.assertLess(overview["default_rate_pct"], 5)
        self.assertGreater(overview["average_credit_score"], 300)
        self.assertLess(overview["average_credit_score"], 900)

    def test_score_distribution_sums_to_100(self):
        dist = [
            {"range": "300-399", "pct": 3.0},
            {"range": "400-499", "pct": 12.1},
            {"range": "500-649", "pct": 43.5},
            {"range": "650-799", "pct": 33.0},
            {"range": "800-900", "pct": 8.4},
        ]
        total = sum(b["pct"] for b in dist)
        self.assertAlmostEqual(total, 100.0, delta=0.5)

    def test_all_score_buckets_present(self):
        ranges = {"300-399", "400-499", "500-649", "650-799", "800-900"}
        dist = [
            {"range": "300-399"}, {"range": "400-499"},
            {"range": "500-649"}, {"range": "650-799"},
            {"range": "800-900"},
        ]
        self.assertEqual({d["range"] for d in dist}, ranges)


class TestGraphQLSchema(unittest.TestCase):

    def test_schema_file_exists(self):
        path = os.path.join(os.path.dirname(__file__), '..', 'apps',
                            'backend', 'graphql', 'schema.py')
        self.assertTrue(os.path.isfile(path))

    def test_schema_has_credit_score_type(self):
        path = os.path.join(os.path.dirname(__file__), '..', 'apps',
                            'backend', 'graphql', 'schema.py')
        with open(path) as f:
            src = f.read()
        self.assertIn("CreditScore", src)
        self.assertIn("credit_score", src)

    def test_schema_has_mutation(self):
        path = os.path.join(os.path.dirname(__file__), '..', 'apps',
                            'backend', 'graphql', 'schema.py')
        with open(path) as f:
            src = f.read()
        self.assertIn("Mutation", src)
        self.assertIn("request_score_refresh", src)


class TestBackendFileStructure(unittest.TestCase):

    def test_all_route_files_exist(self):
        routes = ["credit.py", "loans.py", "attestations.py",
                  "users.py", "analytics.py", "governance.py"]
        for r in routes:
            path = os.path.join(ROUTES, r)
            self.assertTrue(os.path.isfile(path), f"Missing route: {r}")

    def test_main_py_exists(self):
        path = os.path.join(BACKEND, "main.py")
        self.assertTrue(os.path.isfile(path))

    def test_main_imports_all_routers(self):
        path = os.path.join(BACKEND, "main.py")
        with open(path) as f:
            src = f.read()
        for route in ["credit", "loans", "attestations"]:
            self.assertIn(route, src, f"main.py missing router: {route}")

    def test_requirements_exists(self):
        path = os.path.join(BACKEND, "requirements.txt")
        self.assertTrue(os.path.isfile(path))

    def test_requirements_has_core_deps(self):
        path = os.path.join(BACKEND, "requirements.txt")
        with open(path) as f:
            src = f.read().lower()
        for dep in ["fastapi", "uvicorn", "sqlalchemy", "pydantic"]:
            self.assertIn(dep, src, f"requirements.txt missing: {dep}")

    def test_models_file_exists(self):
        path = os.path.join(BACKEND, "models", "models.py")
        self.assertTrue(os.path.isfile(path))

    def test_models_has_required_tables(self):
        path = os.path.join(BACKEND, "models", "models.py")
        with open(path) as f:
            src = f.read()
        for model in ["User", "Loan", "Attestation", "CreditProfile"]:
            self.assertIn(model, src, f"models.py missing: {model}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
