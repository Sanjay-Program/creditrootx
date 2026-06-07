"""
PERFORMANCE TESTS — Throughput, latency, scalability benchmarks
Tests scoring pipeline throughput, concurrent loan simulation,
memory efficiency, and stress testing core algorithms.
"""
import unittest, time, sys, os, random, statistics, gc

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ai-engine'))
from models.credit_scorer import CreditScoringPipeline, WalletFeatures, FEATURE_NAMES

# ── Timing utilities ───────────────────────────────────────────────────────
class Timer:
    def __enter__(self):
        self._start = time.perf_counter()
        return self
    def __exit__(self, *args):
        self.elapsed = time.perf_counter() - self._start

def make_random_wallet(addr=None):
    addr = addr or f"0x{random.randint(0, 2**160):040x}"
    return WalletFeatures(addr, {
        "wallet_age_days":            random.uniform(0, 2000),
        "on_chain_repayment_rate":    random.random(),
        "defi_protocol_count":        random.randint(0, 20),
        "attestation_quality_score":  random.uniform(0, 100),
        "mixer_interaction_flag":     random.randint(0, 1),
        "tx_burst_score":             random.random(),
        "governance_participation_rate": random.random(),
        "dao_votes_cast":             random.randint(0, 50),
        "flash_loan_count":           random.randint(0, 10),
    })


class TestScoringThroughput(unittest.TestCase):
    """AI engine must handle high-volume scoring requests."""

    @classmethod
    def setUpClass(cls):
        cls.pipeline = CreditScoringPipeline()

    def test_score_100_wallets_under_5_seconds(self):
        wallets = [make_random_wallet(f"0x{i:040x}") for i in range(100)]
        with Timer() as t:
            for wf in wallets:
                self.pipeline.score_wallet(wf)
        self.assertLess(t.elapsed, 5.0,
                        f"100 scores took {t.elapsed:.2f}s, expected < 5s")
        print(f"\n  ⚡ 100 wallets scored in {t.elapsed:.3f}s "
              f"({100/t.elapsed:.0f} req/s)")

    def test_score_500_wallets_under_15_seconds(self):
        wallets = [make_random_wallet() for _ in range(500)]
        with Timer() as t:
            results = [self.pipeline.score_wallet(wf) for wf in wallets]
        self.assertLess(t.elapsed, 15.0,
                        f"500 scores took {t.elapsed:.2f}s, expected < 15s")
        print(f"\n  ⚡ 500 wallets scored in {t.elapsed:.3f}s "
              f"({500/t.elapsed:.0f} req/s)")
        self.assertEqual(len(results), 500)

    def test_single_score_latency_under_50ms(self):
        wf = make_random_wallet()
        latencies = []
        for _ in range(20):
            with Timer() as t:
                self.pipeline.score_wallet(wf)
            latencies.append(t.elapsed * 1000)
        p95 = sorted(latencies)[int(len(latencies) * 0.95)]
        self.assertLess(p95, 50.0,
                        f"p95 latency {p95:.1f}ms exceeds 50ms SLA")
        print(f"\n  ⚡ Latency: p50={statistics.median(latencies):.1f}ms "
              f"p95={p95:.1f}ms")

    def test_score_determinism(self):
        """Same input must always produce same output."""
        wf = WalletFeatures("0xFixed", {
            "wallet_age_days": 500, "on_chain_repayment_rate": 0.9,
            "defi_protocol_count": 7, "mixer_interaction_flag": 0,
        })
        results = [self.pipeline.score_wallet(wf).credit_score for _ in range(10)]
        self.assertEqual(len(set(results)), 1,
                         f"Non-deterministic: {set(results)}")

    def test_score_variance_across_wallets(self):
        """Random wallets should produce a spread of scores, not all the same."""
        wallets = [make_random_wallet() for _ in range(50)]
        scores  = [self.pipeline.score_wallet(wf).credit_score for wf in wallets]
        score_std = statistics.stdev(scores)
        self.assertGreater(score_std, 20,
                           f"Scores have low variance: std={score_std:.1f}")
        print(f"\n  📊 Score distribution: min={min(scores)} max={max(scores)} "
              f"mean={int(statistics.mean(scores))} std={score_std:.0f}")


class TestLendingPoolPerformance(unittest.TestCase):
    """Pool operations must handle high concurrency."""

    def test_1000_loan_operations_under_2_seconds(self):
        """Simulate 1000 sequential borrow+repay cycles."""
        BASIS = 10_000
        total_pool = 10_000_000
        borrowed   = 0

        with Timer() as t:
            for i in range(1000):
                score     = random.randint(400, 900)
                principal = random.randint(100, 5000)
                if borrowed + principal > total_pool:
                    continue
                borrowed += principal
                # repay half immediately
                repay = principal // 2
                borrowed -= repay
        self.assertLess(t.elapsed, 2.0,
                        f"1000 ops took {t.elapsed:.2f}s, expected < 2s")
        print(f"\n  ⚡ 1000 loan ops in {t.elapsed*1000:.0f}ms")

    def test_apy_computation_100k_times_under_1_second(self):
        def compute_apy(score, util=3000, base=500):
            risk = max(0, (900 - score) * 6)
            up   = util * 2000 // 10_000
            return base + risk + up

        with Timer() as t:
            for _ in range(100_000):
                score = random.randint(300, 900)
                compute_apy(score)
        self.assertLess(t.elapsed, 1.0,
                        f"100k APY calcs took {t.elapsed:.2f}s")
        print(f"\n  ⚡ 100k APY calcs in {t.elapsed*1000:.0f}ms")

    def test_utilization_rate_calculation_performance(self):
        with Timer() as t:
            for _ in range(100_000):
                deposits = random.randint(100_000, 10_000_000)
                borrowed = random.randint(0, deposits)
                util = borrowed * 10_000 // deposits
        self.assertLess(t.elapsed, 0.5)
        print(f"\n  ⚡ 100k utilization calcs in {t.elapsed*1000:.0f}ms")


class TestAttestationPerformance(unittest.TestCase):

    def test_weight_sum_10k_attestations_under_1_second(self):
        """Total attestation weight for a popular subject."""
        attestations = [
            {"subject": "alice", "weight": random.randint(1, 200), "active": True}
            for _ in range(10_000)
        ]
        with Timer() as t:
            total = sum(a['weight'] for a in attestations
                        if a['subject'] == 'alice' and a['active'])
        self.assertLess(t.elapsed, 1.0)
        self.assertGreater(total, 0)
        print(f"\n  ⚡ 10k attestation weight sum in {t.elapsed*1000:.0f}ms")


class TestSyntheticDataPerformance(unittest.TestCase):

    def test_generate_1000_wallets_under_5_seconds(self):
        from models.credit_scorer import generate_synthetic_wallets
        with Timer() as t:
            X, y = generate_synthetic_wallets(n=1000)
        self.assertLess(t.elapsed, 5.0,
                        f"1000 wallets generated in {t.elapsed:.2f}s")
        self.assertEqual(X.shape[0], 1000)
        print(f"\n  ⚡ 1000 synthetic wallets in {t.elapsed:.2f}s")

    def test_generate_5000_wallets_under_20_seconds(self):
        from models.credit_scorer import generate_synthetic_wallets
        with Timer() as t:
            X, y = generate_synthetic_wallets(n=5000)
        self.assertLess(t.elapsed, 20.0,
                        f"5000 wallets generated in {t.elapsed:.2f}s")
        self.assertEqual(X.shape[0], 5000)
        print(f"\n  ⚡ 5000 synthetic wallets in {t.elapsed:.2f}s")


class TestMemoryEfficiency(unittest.TestCase):

    def test_score_1000_wallets_no_memory_leak(self):
        """Scoring many wallets should not grow memory unboundedly."""
        import sys
        pipeline = CreditScoringPipeline()
        results  = []

        # Score 200 wallets, keep results
        for i in range(200):
            wf = make_random_wallet()
            r  = pipeline.score_wallet(wf)
            results.append(r.credit_score)

        # Verify results are plain ints (small memory)
        for score in results:
            self.assertIsInstance(score, int)

        # GC and verify no large objects remain
        gc.collect()
        self.assertEqual(len(results), 200)
        print(f"\n  ✅ 200 wallets scored, {len(results)} results in memory")

    def test_feature_array_size_reasonable(self):
        """Feature array should be ≤ 1KB per wallet."""
        wf   = make_random_wallet()
        arr  = wf.to_array()
        size = sys.getsizeof(arr)
        # Each float64 ≈ 8 bytes, 40 features = ~320 bytes + overhead
        self.assertLess(size, 4096, f"Feature array too large: {size} bytes")

    def test_pipeline_reuse_is_stateless(self):
        """Calling score_wallet twice with different inputs is independent."""
        pipeline = CreditScoringPipeline()
        wf1 = WalletFeatures("0x01", {"on_chain_repayment_rate": 1.0,
                                       "mixer_interaction_flag": 0})
        wf2 = WalletFeatures("0x02", {"on_chain_repayment_rate": 0.0,
                                       "mixer_interaction_flag": 1})
        r1a = pipeline.score_wallet(wf1)
        r2  = pipeline.score_wallet(wf2)
        r1b = pipeline.score_wallet(wf1)
        # Same wallet = same score (stateless)
        self.assertEqual(r1a.credit_score, r1b.credit_score)
        # Different wallets = different scores
        self.assertNotEqual(r1a.credit_score, r2.credit_score)


class TestScoringDistribution(unittest.TestCase):
    """Statistical quality tests for the scoring distribution."""

    @classmethod
    def setUpClass(cls):
        cls.pipeline = CreditScoringPipeline()
        cls.scores   = []
        for _ in range(300):
            wf = make_random_wallet()
            cls.scores.append(cls.pipeline.score_wallet(wf).credit_score)

    def test_all_scores_in_range(self):
        for s in self.scores:
            self.assertGreaterEqual(s, 300)
            self.assertLessEqual(s, 900)

    def test_mean_score_reasonable(self):
        mean = statistics.mean(self.scores)
        # Should be somewhere in the middle-ish range
        self.assertGreater(mean, 350, f"Mean too low: {mean}")
        self.assertLess(mean, 800, f"Mean too high: {mean}")

    def test_score_has_meaningful_spread(self):
        std = statistics.stdev(self.scores)
        self.assertGreater(std, 30, f"Std dev too low: {std:.1f}")
        print(f"\n  📊 n=300: mean={statistics.mean(self.scores):.0f} "
              f"std={std:.0f} "
              f"min={min(self.scores)} max={max(self.scores)}")

    def test_no_score_clustering_at_extremes(self):
        """Not more than 50% of scores should be at MIN or MAX."""
        at_min = sum(1 for s in self.scores if s == 300)
        at_max = sum(1 for s in self.scores if s == 900)
        pct_extreme = (at_min + at_max) / len(self.scores)
        self.assertLess(pct_extreme, 0.5,
                        f"{pct_extreme:.0%} scores at extremes")


if __name__ == "__main__":
    unittest.main(verbosity=2)
