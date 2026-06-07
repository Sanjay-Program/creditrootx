"""
UNIT TESTS — AI Credit Scoring Engine (pure Python, no numpy/xgboost)
Tests feature extraction, fallback scorer, fraud detection, SHAP approximation.
"""
import sys, os, unittest, math, random

# Add ai-engine to path
AI_PATH = os.path.join(os.path.dirname(__file__), '..', 'ai-engine')
sys.path.insert(0, AI_PATH)

# ── Import the scoring engine (uses only stdlib internally) ───────────────
from models.credit_scorer import (
    FEATURE_NAMES, WalletFeatures, CreditScorerModel,
    FraudDetector, SHAPExplainer, CreditScoringPipeline,
    generate_synthetic_wallets
)


class TestFeatureDefinitions(unittest.TestCase):

    def test_feature_count_at_least_35(self):
        self.assertGreaterEqual(len(FEATURE_NAMES), 35)

    def test_no_duplicate_features(self):
        self.assertEqual(len(FEATURE_NAMES), len(set(FEATURE_NAMES)))

    def test_key_features_present(self):
        required = [
            "wallet_age_days", "on_chain_repayment_rate",
            "defi_protocol_count", "mixer_interaction_flag",
            "tx_burst_score", "attestation_quality_score",
        ]
        for feat in required:
            self.assertIn(feat, FEATURE_NAMES, f"Missing feature: {feat}")

    def test_wallet_features_to_array(self):
        wf = WalletFeatures(wallet_address="0xABCD", features={"wallet_age_days": 365})
        arr = wf.to_array()
        self.assertEqual(len(arr), len(FEATURE_NAMES))

    def test_missing_features_default_zero(self):
        wf = WalletFeatures(wallet_address="0xABCD", features={})
        arr = wf.to_array()
        self.assertTrue(all(v == 0.0 for v in arr))


class TestFallbackScorer(unittest.TestCase):
    """Tests the rule-based fallback scorer (active when XGBoost not trained)."""

    def make(self, **kwargs):
        return WalletFeatures(wallet_address="0xTEST", features=kwargs)

    def test_excellent_borrower_scores_high(self):
        wf = self.make(
            wallet_age_days=1000,
            on_chain_repayment_rate=1.0,
            defi_protocol_count=10,
            governance_participation_rate=0.8,
            attestation_quality_score=90,
            mixer_interaction_flag=0,
            tx_burst_score=0.1,
        )
        model = CreditScorerModel()
        score = model.predict_component(wf)
        self.assertGreater(score, 70, f"Excellent borrower should score > 70, got {score}")

    def test_fraudulent_borrower_scores_low(self):
        wf = self.make(
            wallet_age_days=5,
            on_chain_repayment_rate=0.1,
            defi_protocol_count=0,
            mixer_interaction_flag=1,
            tx_burst_score=0.95,
        )
        model = CreditScorerModel()
        score = model.predict_component(wf)
        self.assertLess(score, 30, f"Fraudulent borrower should score < 30, got {score}")

    def test_score_bounded_0_to_100(self):
        model = CreditScorerModel()
        for _ in range(200):
            features = {f: random.uniform(0, 100) for f in FEATURE_NAMES}
            # Normalize to expected ranges
            features['on_chain_repayment_rate'] = random.random()
            features['mixer_interaction_flag']  = random.randint(0, 1)
            features['tx_burst_score']          = random.random()
            wf = WalletFeatures("0x", features)
            s = model.predict_component(wf)
            self.assertGreaterEqual(s, 0,   f"Score {s} < 0")
            self.assertLessEqual(s, 100,    f"Score {s} > 100")

    def test_mixer_flag_penalizes_score(self):
        model = CreditScorerModel()
        base = self.make(wallet_age_days=500, on_chain_repayment_rate=0.9,
                         mixer_interaction_flag=0)
        fraud = self.make(wallet_age_days=500, on_chain_repayment_rate=0.9,
                          mixer_interaction_flag=1)
        self.assertGreater(model.predict_component(base),
                           model.predict_component(fraud))

    def test_tx_burst_penalizes_score(self):
        model = CreditScorerModel()
        clean = self.make(tx_burst_score=0.1, on_chain_repayment_rate=0.8)
        burst = self.make(tx_burst_score=0.9, on_chain_repayment_rate=0.8)
        self.assertGreater(model.predict_component(clean),
                           model.predict_component(burst))


class TestFraudDetector(unittest.TestCase):

    def make(self, **kwargs):
        return WalletFeatures(wallet_address="0xTEST", features=kwargs)

    def test_mixer_interaction_high_fraud(self):
        det = FraudDetector()
        wf  = self.make(mixer_interaction_flag=1)
        fp  = det.predict_fraud(wf)
        self.assertGreater(fp, 0.4)

    def test_clean_wallet_low_fraud(self):
        det = FraudDetector()
        wf  = self.make(mixer_interaction_flag=0, tx_burst_score=0.1,
                        wallet_age_days=500)
        fp  = det.predict_fraud(wf)
        self.assertLess(fp, 0.2)

    def test_fraud_probability_bounded(self):
        det = FraudDetector()
        for _ in range(100):
            wf = self.make(
                mixer_interaction_flag=random.randint(0,1),
                tx_burst_score=random.random(),
                wallet_age_days=random.randint(1,1000),
                large_outflow_events=random.randint(0,10),
                flash_loan_count=random.randint(0,15),
            )
            fp = det.predict_fraud(wf)
            self.assertGreaterEqual(fp, 0.0)
            self.assertLessEqual(fp, 1.0)

    def test_new_wallet_has_elevated_sybil_risk(self):
        det = FraudDetector()
        new_wf = self.make(wallet_age_days=3)
        old_wf = self.make(wallet_age_days=500)
        sp_new = det.predict_sybil(new_wf)
        sp_old = det.predict_sybil(old_wf)
        self.assertGreater(sp_new, sp_old)

    def test_sybil_probability_bounded(self):
        det = FraudDetector()
        for _ in range(100):
            wf = self.make(
                rapid_wallet_changes=random.randint(0,5),
                unique_tx_counterparties=random.randint(0,50),
                social_graph_connections=random.randint(0,20),
                wallet_age_days=random.randint(1,730),
            )
            sp = det.predict_sybil(wf)
            self.assertGreaterEqual(sp, 0.0)
            self.assertLessEqual(sp, 1.0)


class TestSHAPExplainer(unittest.TestCase):

    def make(self, **kwargs):
        return WalletFeatures(wallet_address="0xTEST", features=kwargs)

    def test_shap_returns_all_features(self):
        model   = CreditScorerModel()
        exp     = SHAPExplainer(model)
        wf      = self.make(on_chain_repayment_rate=0.9, wallet_age_days=500)
        shap_v  = exp.explain(wf)
        self.assertEqual(set(shap_v.keys()), set(FEATURE_NAMES))

    def test_positive_signals_have_positive_direction(self):
        model   = CreditScorerModel()
        exp     = SHAPExplainer(model)
        wf      = self.make(on_chain_repayment_rate=0.95, wallet_age_days=800,
                            mixer_interaction_flag=0)
        shap_v  = exp.explain(wf)
        pos, neg = exp.format_explanations(shap_v)
        for s in pos:
            self.assertEqual(s['direction'], 'positive')

    def test_negative_signals_have_negative_direction(self):
        model   = CreditScorerModel()
        exp     = SHAPExplainer(model)
        wf      = self.make(mixer_interaction_flag=1, tx_burst_score=0.9)
        shap_v  = exp.explain(wf)
        pos, neg = exp.format_explanations(shap_v)
        for s in neg:
            self.assertEqual(s['direction'], 'negative')

    def test_at_most_5_signals_each_direction(self):
        model   = CreditScorerModel()
        exp     = SHAPExplainer(model)
        wf      = self.make(on_chain_repayment_rate=0.8)
        shap_v  = exp.explain(wf)
        pos, neg = exp.format_explanations(shap_v)
        self.assertLessEqual(len(pos), 5)
        self.assertLessEqual(len(neg), 5)


class TestFullScoringPipeline(unittest.TestCase):

    def setUp(self):
        self.pipeline = CreditScoringPipeline()

    def make(self, **kwargs):
        return WalletFeatures(wallet_address="0xTEST", features=kwargs)

    def test_credit_score_in_range(self):
        wf = self.make(wallet_age_days=400, on_chain_repayment_rate=0.85)
        r  = self.pipeline.score_wallet(wf)
        self.assertGreaterEqual(r.credit_score, 300)
        self.assertLessEqual(r.credit_score, 900)

    def test_component_score_in_range(self):
        wf = self.make(on_chain_repayment_rate=0.9)
        r  = self.pipeline.score_wallet(wf)
        self.assertGreaterEqual(r.component_score, 0)
        self.assertLessEqual(r.component_score, 100)

    def test_trust_score_in_range(self):
        wf = self.make(on_chain_repayment_rate=0.8)
        r  = self.pipeline.score_wallet(wf)
        self.assertGreaterEqual(r.trust_score, 0.0)
        self.assertLessEqual(r.trust_score, 1.0)

    def test_fraud_probability_in_range(self):
        wf = self.make(mixer_interaction_flag=1)
        r  = self.pipeline.score_wallet(wf)
        self.assertGreaterEqual(r.fraud_probability, 0.0)
        self.assertLessEqual(r.fraud_probability, 1.0)

    def test_excellent_wallet_gets_high_score(self):
        wf = self.make(
            wallet_age_days=900,
            on_chain_repayment_rate=1.0,
            defi_protocol_count=12,
            attestation_quality_score=90,
            mixer_interaction_flag=0,
            tx_burst_score=0.05,
            governance_participation_rate=0.8,
        )
        r = self.pipeline.score_wallet(wf)
        self.assertGreater(r.credit_score, 650)

    def test_fraudulent_wallet_gets_very_high_risk(self):
        wf = self.make(mixer_interaction_flag=1, tx_burst_score=0.95,
                       wallet_age_days=2, flash_loan_count=15)
        r  = self.pipeline.score_wallet(wf)
        self.assertGreater(r.fraud_probability, 0.4)

    def test_explanation_non_empty(self):
        wf = self.make(on_chain_repayment_rate=0.8, wallet_age_days=400)
        r  = self.pipeline.score_wallet(wf)
        self.assertIsInstance(r.explanation, str)
        self.assertGreater(len(r.explanation), 10)

    def test_risk_tier_is_valid(self):
        valid_tiers = {"Very Low", "Low", "Medium", "High", "Very High"}
        for _ in range(20):
            wf = self.make(
                mixer_interaction_flag=random.randint(0,1),
                on_chain_repayment_rate=random.random(),
            )
            r = self.pipeline.score_wallet(wf)
            self.assertIn(r.risk_tier, valid_tiers)

    def test_wallet_address_preserved(self):
        addr = "0xDeAdBeEf1234567890"
        wf   = self.make(wallet_age_days=100)
        wf.wallet_address = addr
        r = self.pipeline.score_wallet(wf)
        self.assertEqual(r.wallet_address, addr)


class TestSyntheticDataGenerator(unittest.TestCase):

    def test_generates_correct_shape(self):
        X, y = generate_synthetic_wallets(n=50)
        self.assertEqual(X.shape[0], 50)
        self.assertEqual(X.shape[1], len(FEATURE_NAMES))
        self.assertEqual(y.shape[0], 50)

    def test_labels_in_range(self):
        _, y = generate_synthetic_wallets(n=100)
        for label in y:
            self.assertGreaterEqual(label, 0.0)
            self.assertLessEqual(label, 100.0)

    def test_data_has_variance(self):
        """Dataset should not be all-zeros or constant."""
        X, y = generate_synthetic_wallets(n=100)
        # Check at least one column has variance
        col_stds = [
            math.sqrt(sum((X[i][j] - sum(X[r][j] for r in range(len(X)))/len(X))**2
                         for i in range(len(X))) / len(X))
            for j in range(min(5, X.shape[1]))
        ]
        self.assertTrue(any(s > 0 for s in col_stds))

    def test_archetype_distribution(self):
        """Fraud wallets should have high tx_burst, low repayment."""
        X, y = generate_synthetic_wallets(n=500)
        # Low label (<10) wallets should have low repayment rate
        repay_idx = FEATURE_NAMES.index("on_chain_repayment_rate")
        fraud_rows = [X[i] for i in range(len(y)) if y[i] < 10]
        if fraud_rows:
            avg_repay = sum(r[repay_idx] for r in fraud_rows) / len(fraud_rows)
            self.assertLess(avg_repay, 0.5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
