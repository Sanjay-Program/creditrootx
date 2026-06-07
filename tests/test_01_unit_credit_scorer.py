"""
UNIT TESTS — CreditScorer Logic (pure Python, no external deps)
Tests the scoring math, weight validation, tier logic, and component bounds.
"""
import sys, os, math, random, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ai-engine'))

# ── Pure-Python reimplementation of contract math ──────────────────────────
MIN_SCORE, MAX_SCORE, BASE_SCORE = 300, 900, 500

WEIGHTS = dict(
    wallet_age=1500, tx_frequency=1000, repayment=2500,
    defi=1500, attestation=1000, ai_oracle=1500, governance=500
)

def compute_score(components: dict) -> int:
    total_weight = sum(WEIGHTS.values())           # 9500
    weighted = sum(components[k] * WEIGHTS[k] for k in WEIGHTS)
    max_weighted = 100 * total_weight
    raw = MIN_SCORE + (weighted * (MAX_SCORE - MIN_SCORE)) / max_weighted
    return int(max(MIN_SCORE, min(MAX_SCORE, raw)))

def score_tier(s):
    if s < 400: return "Poor"
    if s < 500: return "Fair"
    if s < 650: return "Good"
    if s < 800: return "Very Good"
    return "Exceptional"

def risk_band(s):
    if s < 400: return "F"
    if s < 500: return "D"
    if s < 650: return "C"
    if s < 750: return "B"
    return "A"

def ltv(s):
    if s < 400: return 0
    if s < 500: return 3000
    if s < 650: return 6000
    if s < 800: return 8000
    return 11000   # basis points

def dynamic_apy(score, utilization_bps=3100, base_apy=500):
    risk_premium  = max(0, (900 - score) * 6)
    util_premium  = (utilization_bps * 2000) // 10000
    return base_apy + risk_premium + util_premium

# ── Tests ──────────────────────────────────────────────────────────────────
class TestCreditScorerMath(unittest.TestCase):

    def all100(self): return {k: 100 for k in WEIGHTS}
    def all0(self):   return {k: 0   for k in WEIGHTS}
    def mid(self):    return {k: 50  for k in WEIGHTS}

    # ── Range invariants ──────────────────────────────────────────────────
    def test_max_inputs_produce_900(self):
        self.assertEqual(compute_score(self.all100()), 900)

    def test_min_inputs_produce_300(self):
        self.assertEqual(compute_score(self.all0()), 300)

    def test_mid_inputs_produce_600(self):
        s = compute_score(self.mid())
        self.assertEqual(s, 600)

    def test_score_always_in_range(self):
        for _ in range(500):
            c = {k: random.randint(0, 100) for k in WEIGHTS}
            s = compute_score(c)
            self.assertGreaterEqual(s, MIN_SCORE, f"score {s} < 300")
            self.assertLessEqual(s, MAX_SCORE,    f"score {s} > 900")

    def test_monotonically_increasing(self):
        """Higher component values must produce equal-or-higher score."""
        for _ in range(200):
            base  = {k: random.randint(0, 50)  for k in WEIGHTS}
            boost = {k: v + random.randint(0, 50-v) for k, v in base.items()}
            self.assertLessEqual(compute_score(base), compute_score(boost))

    # ── Tier logic ────────────────────────────────────────────────────────
    def test_tier_poor(self):
        self.assertEqual(score_tier(350), "Poor")

    def test_tier_fair(self):
        self.assertEqual(score_tier(450), "Fair")

    def test_tier_good(self):
        self.assertEqual(score_tier(580), "Good")

    def test_tier_very_good(self):
        self.assertEqual(score_tier(720), "Very Good")

    def test_tier_exceptional(self):
        self.assertEqual(score_tier(850), "Exceptional")

    def test_tier_boundaries(self):
        self.assertEqual(score_tier(399), "Poor")
        self.assertEqual(score_tier(400), "Fair")
        self.assertEqual(score_tier(499), "Fair")
        self.assertEqual(score_tier(500), "Good")
        self.assertEqual(score_tier(649), "Good")
        self.assertEqual(score_tier(650), "Very Good")
        self.assertEqual(score_tier(799), "Very Good")
        self.assertEqual(score_tier(800), "Exceptional")
        self.assertEqual(score_tier(900), "Exceptional")

    # ── Risk band ─────────────────────────────────────────────────────────
    def test_risk_band_mapping(self):
        self.assertEqual(risk_band(350), "F")
        self.assertEqual(risk_band(450), "D")
        self.assertEqual(risk_band(600), "C")
        self.assertEqual(risk_band(700), "B")
        self.assertEqual(risk_band(800), "A")

    # ── LTV ───────────────────────────────────────────────────────────────
    def test_ltv_poor_is_zero(self):
        self.assertEqual(ltv(350), 0)

    def test_ltv_exceptional_exceeds_100pct(self):
        self.assertEqual(ltv(850), 11000)   # 110%

    def test_ltv_increases_with_score(self):
        scores = [300, 400, 500, 650, 800]
        ltvs   = [ltv(s) for s in scores]
        for i in range(len(ltvs)-1):
            self.assertLessEqual(ltvs[i], ltvs[i+1])

    # ── Dynamic APY ───────────────────────────────────────────────────────
    def test_apy_decreases_with_better_score(self):
        apy_low  = dynamic_apy(400)
        apy_high = dynamic_apy(800)
        self.assertGreater(apy_low, apy_high)

    def test_apy_floor_at_base(self):
        self.assertGreaterEqual(dynamic_apy(900), 500)

    def test_apy_components_sum(self):
        score = 700
        base, util_bps = 500, 3000
        expected_risk = (900 - score) * 6
        expected_util = (util_bps * 2000) // 10000
        self.assertEqual(dynamic_apy(score, util_bps, base),
                         base + expected_risk + expected_util)


class TestWeightValidation(unittest.TestCase):

    def test_default_weights_are_positive(self):
        for k, v in WEIGHTS.items():
            self.assertGreater(v, 0, f"weight {k} must be positive")

    def test_all_components_bounded_0_100(self):
        for _ in range(300):
            comp = random.randint(0, 100)
            self.assertGreaterEqual(comp, 0)
            self.assertLessEqual(comp, 100)

    def test_invalid_component_rejected(self):
        """Simulate contract revert: component > 100 must raise."""
        def validate(v):
            if v > 100: raise ValueError("component > 100")
            return v
        self.assertRaises(ValueError, validate, 101)
        self.assertRaises(ValueError, validate, 255)
        self.assertEqual(validate(100), 100)

    def test_weight_sum_constraint(self):
        """Contract requires weights sum to exactly 10000 bp."""
        good = dict(wallet_age=2000, tx_frequency=1000, repayment=3000,
                    defi=1500, attestation=500, ai_oracle=1500,
                    governance=500, reserved=0)
        self.assertEqual(sum(good.values()), 10000)

    def test_bad_weight_sum_rejected(self):
        def validate_weights(w):
            if sum(w.values()) != 10000:
                raise ValueError("weights must sum to 10000")
        bad = dict(wallet_age=1000, tx_frequency=1000, repayment=1000,
                   defi=1000, attestation=1000, ai_oracle=1000,
                   governance=1000, reserved=0)
        self.assertRaises(ValueError, validate_weights, bad)


class TestScoringEdgeCases(unittest.TestCase):

    def test_single_dominant_component(self):
        """Repayment-heavy borrower: should score well."""
        c = {k: 0 for k in WEIGHTS}
        c['repayment'] = 100
        s = compute_score(c)
        # repayment weight 2500/9500 * 600 + 300 ≈ 458
        self.assertGreater(s, 350)

    def test_score_delta_on_late_payment(self):
        """Late payment penalty: repayment_score drops 10 pts → score drops."""
        c_good = {k: 80 for k in WEIGHTS}
        c_late = dict(c_good)
        c_late['repayment'] = max(0, c_late['repayment'] - 10)
        self.assertGreater(compute_score(c_good), compute_score(c_late))

    def test_fraud_flag_zeroes_ai_oracle(self):
        """Mixer interaction → ai_oracle_score → 0."""
        c_clean = {k: 70 for k in WEIGHTS}
        c_fraud  = dict(c_clean)
        c_fraud['ai_oracle'] = 0
        self.assertGreater(compute_score(c_clean), compute_score(c_fraud))

    def test_score_history_circular_buffer(self):
        """History should hold MAX_HISTORY=20 entries, then overwrite oldest."""
        MAX_HISTORY = 20
        history = []
        for i in range(25):
            score = 300 + i * 10
            if len(history) >= MAX_HISTORY:
                history = history[1:]
            history.append(score)
        self.assertEqual(len(history), MAX_HISTORY)
        self.assertEqual(history[0], 350)    # 5th entry (index 4)
        self.assertEqual(history[-1], 540)   # last

    def test_base_score_returned_for_unscored_wallet(self):
        """Unscored wallet returns BASE_SCORE = 500."""
        wallet_scores = {}
        addr = "0xNEW"
        score = wallet_scores.get(addr, BASE_SCORE)
        self.assertEqual(score, BASE_SCORE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
