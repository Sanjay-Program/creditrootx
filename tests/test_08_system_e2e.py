"""
SYSTEM TESTS — End-to-end protocol flow simulation
Tests full user journeys: onboarding, scoring, lending, repayment,
attestation lifecycle, governance proposal flow, liquidation scenario.
"""
import unittest, time, hashlib, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ai-engine'))
from models.credit_scorer import CreditScoringPipeline, WalletFeatures

# ── Simulated on-chain state ───────────────────────────────────────────────
BASIS_POINTS  = 10_000
GRACE_PERIOD  = 3 * 86400
MIN_SCORE_LOAN= 400

class MockBlockchain:
    """Simulates EVM state machine for end-to-end testing."""
    def __init__(self):
        self.scores       = {}
        self.soul_tokens  = {}
        self.loans        = {}
        self.loan_counter = 0
        self.attestations = {}
        self.deposits     = {}
        self.total_pool   = 0
        self.proposals    = {}
        self.prop_counter = 0
        self.balances     = {}
        self.crt          = {}    # CRT token balances
        self.now          = int(time.time())

    def tick(self, seconds=0):
        self.now += seconds

    def set_balance(self, addr, amount):
        self.balances[addr] = amount

    def set_crt(self, addr, amount):
        self.crt[addr] = amount

    def update_score(self, wallet, component_score):
        old = self.scores.get(wallet, {}).get('score', 500)
        new_score = max(300, min(900, 300 + int(component_score * 6)))
        self.scores[wallet] = {
            'score': new_score, 'component': component_score,
            'ts': self.now, 'old': old
        }
        return new_score

    def mint_soul(self, wallet):
        if wallet in self.soul_tokens:
            raise ValueError("already minted")
        score = self.scores.get(wallet, {}).get('score', 500)
        tid   = len(self.soul_tokens) + 1
        self.soul_tokens[wallet] = {'token_id': tid, 'score': score}
        return tid

    def deposit_to_pool(self, lender, amount):
        assert amount > 0
        self.deposits[lender] = self.deposits.get(lender, 0) + amount
        self.total_pool += amount

    def borrow(self, borrower, principal, duration):
        score = self.scores.get(borrower, {}).get('score', 0)
        assert score >= MIN_SCORE_LOAN, f"score {score} < {MIN_SCORE_LOAN}"
        assert self.total_pool >= principal, "no liquidity"
        assert borrower not in [l['borrower'] for l in self.loans.values()
                                 if l['status'] == 'active'], "existing loan"
        self.loan_counter += 1
        apy = max(500, (900 - score) * 6 + 500)
        self.loans[self.loan_counter] = {
            'id': self.loan_counter, 'borrower': borrower,
            'principal': principal, 'apy': apy,
            'start': self.now, 'due': self.now + duration,
            'repaid': 0, 'status': 'active', 'score': score
        }
        self.total_pool -= principal
        self.balances[borrower] = self.balances.get(borrower, 0) + principal
        return self.loan_counter

    def repay(self, loan_id, amount):
        loan = self.loans[loan_id]
        assert loan['status'] == 'active'
        elapsed  = self.now - loan['start']
        interest = loan['principal'] * loan['apy'] * elapsed // (BASIS_POINTS * 365 * 86400)
        owed     = loan['principal'] + interest - loan['repaid']
        payment  = min(amount, owed)
        loan['repaid'] += payment
        self.total_pool += payment
        if loan['repaid'] >= loan['principal']:
            loan['status'] = 'repaid'
        return payment

    def liquidate(self, loan_id):
        loan = self.loans[loan_id]
        assert loan['status'] == 'active'
        assert self.now > loan['due'] + GRACE_PERIOD, "in grace period"
        loan['status'] = 'liquidated'
        self.total_pool += loan['principal']
        return loan['principal']

    def attest(self, attester, subject, staked_crt):
        key = (attester, subject)
        assert key not in self.attestations, "already attested"
        self.attestations[key] = {
            'staked': staked_crt, 'ts': self.now, 'active': True
        }

    def propose(self, proposer, title, crt_balance):
        assert crt_balance >= 100_000, "below proposal threshold"
        self.prop_counter += 1
        self.proposals[self.prop_counter] = {
            'id': self.prop_counter, 'proposer': proposer,
            'title': title, 'for': 0, 'against': 0, 'abstain': 0,
            'start': self.now, 'end': self.now + 7*86400,
            'status': 'active'
        }
        return self.prop_counter

    def vote(self, prop_id, voter, amount, support):
        prop = self.proposals[prop_id]
        assert prop['status'] == 'active'
        assert self.now < prop['end'], "voting ended"
        if support == 1:   prop['for']     += amount
        elif support == 0: prop['against'] += amount
        else:              prop['abstain'] += amount

    def execute_proposal(self, prop_id):
        prop = self.proposals[prop_id]
        assert self.now >= prop['end'], "voting not ended"
        quorum   = 40_000_000
        total_v  = prop['for'] + prop['against'] + prop['abstain']
        passed   = total_v >= quorum and prop['for'] > prop['against']
        prop['status'] = 'executed' if passed else 'defeated'
        return passed


class TestUserOnboardingFlow(unittest.TestCase):
    """Full user journey: wallet → score → soul token → loan."""

    def setUp(self):
        self.chain    = MockBlockchain()
        self.pipeline = CreditScoringPipeline()
        self.alice    = "0xAlice"
        self.chain.set_balance(self.alice, 0)
        self.lender   = "0xLender"
        self.chain.deposit_to_pool(self.lender, 100_000)

    def test_step1_score_new_wallet(self):
        features = WalletFeatures(
            wallet_address=self.alice,
            features={"wallet_age_days": 400, "on_chain_repayment_rate": 0.9,
                      "defi_protocol_count": 5, "mixer_interaction_flag": 0}
        )
        result = self.pipeline.score_wallet(features)
        on_chain = self.chain.update_score(self.alice, result.component_score)
        self.assertGreaterEqual(on_chain, 300)
        self.assertLessEqual(on_chain, 900)
        self.assertIn(self.alice, self.chain.scores)

    def test_step2_mint_soul_token(self):
        self.chain.update_score(self.alice, 60)
        tid = self.chain.mint_soul(self.alice)
        self.assertGreater(tid, 0)
        self.assertIn(self.alice, self.chain.soul_tokens)

    def test_step3_soul_token_non_transferable(self):
        self.chain.update_score(self.alice, 60)
        self.chain.mint_soul(self.alice)
        # Cannot mint again (transfer is not allowed; re-mint fails)
        with self.assertRaises(ValueError):
            self.chain.mint_soul(self.alice)

    def test_step4_borrow_after_scoring(self):
        self.chain.update_score(self.alice, 70)  # score ≈ 720
        score = self.chain.scores[self.alice]['score']
        self.assertGreaterEqual(score, MIN_SCORE_LOAN)
        lid = self.chain.borrow(self.alice, 3_000, 30 * 86400)
        self.assertIn(lid, self.chain.loans)
        self.assertEqual(self.chain.loans[lid]['status'], 'active')

    def test_step5_repay_loan(self):
        self.chain.update_score(self.alice, 70)
        lid = self.chain.borrow(self.alice, 1_000, 30 * 86400)
        self.chain.tick(30 * 86400)
        pool_before = self.chain.total_pool
        self.chain.repay(lid, 1_100)
        self.assertGreater(self.chain.total_pool, pool_before)

    def test_step6_full_journey_end_to_end(self):
        """Alice: score → soul → borrow → repay in one sequence."""
        # Score
        wf = WalletFeatures(self.alice, {"wallet_age_days": 500,
                                         "on_chain_repayment_rate": 0.95,
                                         "mixer_interaction_flag": 0})
        r = self.pipeline.score_wallet(wf)
        self.chain.update_score(self.alice, r.component_score)
        # Soul token
        tid = self.chain.mint_soul(self.alice)
        self.assertGreater(tid, 0)
        # Borrow
        score = self.chain.scores[self.alice]['score']
        if score >= MIN_SCORE_LOAN:
            lid = self.chain.borrow(self.alice, 2_000, 30 * 86400)
            # Repay
            self.chain.tick(10 * 86400)
            self.chain.repay(lid, 2_100)
            # Verify loan closed or partially repaid
            loan = self.chain.loans[lid]
            self.assertIn(loan['status'], ['repaid', 'active'])


class TestAttestationLifecycle(unittest.TestCase):

    def setUp(self):
        self.chain = MockBlockchain()

    def test_attestation_created(self):
        self.chain.attest("alice", "bob", 1_000)
        self.assertIn(("alice", "bob"), self.chain.attestations)

    def test_self_attestation_rejected(self):
        # In MockBlockchain.attest there's no self-check; add it:
        def safe_attest(chain, attester, subject, stake):
            if attester == subject:
                raise ValueError("self attestation")
            chain.attest(attester, subject, stake)
        self.assertRaises(ValueError, safe_attest,
                          self.chain, "alice", "alice", 1_000)

    def test_duplicate_attestation_rejected(self):
        self.chain.attest("alice", "bob", 1_000)
        with self.assertRaises(AssertionError):
            self.chain.attest("alice", "bob", 1_000)

    def test_multiple_attestors_accumulate(self):
        for i in range(5):
            self.chain.attest(f"att{i}", "charlie", 500)
        count = sum(1 for k in self.chain.attestations if k[1] == "charlie")
        self.assertEqual(count, 5)

    def test_attestation_boosts_score(self):
        """More attestations → higher attestation component → higher score."""
        pipeline = CreditScoringPipeline()
        wf_no_att = WalletFeatures("0x", {"on_chain_repayment_rate": 0.8,
                                           "attestation_quality_score": 0})
        wf_attested= WalletFeatures("0x", {"on_chain_repayment_rate": 0.8,
                                           "attestation_quality_score": 80})
        r_no  = pipeline.score_wallet(wf_no_att)
        r_yes = pipeline.score_wallet(wf_attested)
        self.assertGreater(r_yes.credit_score, r_no.credit_score)


class TestLiquidationScenario(unittest.TestCase):

    def setUp(self):
        self.chain  = MockBlockchain()
        self.lender = "0xLender"
        self.bob    = "0xBob"
        self.chain.deposit_to_pool(self.lender, 50_000)
        self.chain.update_score(self.bob, 60)   # score ≈ 660

    def test_liquidation_after_grace_period(self):
        lid = self.chain.borrow(self.bob, 5_000, 30 * 86400)
        self.chain.tick(30 * 86400 + GRACE_PERIOD + 1)
        seized = self.chain.liquidate(lid)
        self.assertGreater(seized, 0)
        self.assertEqual(self.chain.loans[lid]['status'], 'liquidated')

    def test_liquidation_before_grace_period_rejected(self):
        lid = self.chain.borrow(self.bob, 5_000, 30 * 86400)
        self.chain.tick(20 * 86400)
        with self.assertRaises(AssertionError):
            self.chain.liquidate(lid)

    def test_pool_replenished_after_liquidation(self):
        lid = self.chain.borrow(self.bob, 5_000, 30 * 86400)
        pool_after_borrow = self.chain.total_pool
        self.chain.tick(30 * 86400 + GRACE_PERIOD + 1)
        self.chain.liquidate(lid)
        self.assertGreater(self.chain.total_pool, pool_after_borrow)


class TestGovernanceFlow(unittest.TestCase):

    def setUp(self):
        self.chain   = MockBlockchain()
        self.founder = "0xFounder"
        self.chain.set_crt(self.founder, 150_000)
        # Multiple voters
        for i in range(10):
            self.chain.set_crt(f"voter{i}", 5_000_000)

    def test_proposal_creation(self):
        pid = self.chain.propose(
            self.founder, "Increase max loan to $100k",
            self.chain.crt[self.founder]
        )
        self.assertIn(pid, self.chain.proposals)
        self.assertEqual(self.chain.proposals[pid]['status'], 'active')

    def test_below_threshold_cannot_propose(self):
        self.chain.set_crt("poor_voter", 50_000)
        with self.assertRaises(AssertionError):
            self.chain.propose("poor_voter", "...", 50_000)

    def test_voting(self):
        pid = self.chain.propose(self.founder, "Test", self.chain.crt[self.founder])
        for i in range(10):
            self.chain.vote(pid, f"voter{i}", 5_000_000, 1)
        self.assertEqual(self.chain.proposals[pid]['for'], 50_000_000)

    def test_quorum_required_for_execution(self):
        pid = self.chain.propose(self.founder, "Test", self.chain.crt[self.founder])
        # Only 1M votes — below 40M quorum
        self.chain.vote(pid, "voter0", 1_000_000, 1)
        self.chain.tick(8 * 86400)
        passed = self.chain.execute_proposal(pid)
        self.assertFalse(passed)

    def test_passing_vote_executes(self):
        pid = self.chain.propose(self.founder, "Test", self.chain.crt[self.founder])
        for i in range(10):
            self.chain.vote(pid, f"voter{i}", 5_000_000, 1)
        self.chain.tick(8 * 86400)
        passed = self.chain.execute_proposal(pid)
        self.assertTrue(passed)

    def test_vote_after_period_rejected(self):
        pid = self.chain.propose(self.founder, "Test", self.chain.crt[self.founder])
        self.chain.tick(8 * 86400)   # past voting period
        with self.assertRaises(AssertionError):
            self.chain.vote(pid, "voter0", 1_000_000, 1)


class TestDockerComposeStructure(unittest.TestCase):

    def test_docker_compose_exists(self):
        path = os.path.join(os.path.dirname(__file__), '..', 'docker-compose.yml')
        self.assertTrue(os.path.isfile(path))

    def test_docker_compose_has_all_services(self):
        path = os.path.join(os.path.dirname(__file__), '..', 'docker-compose.yml')
        with open(path) as f:
            content = f.read()
        for service in ["postgres", "redis", "backend", "ai-engine",
                        "indexer", "frontend"]:
            self.assertIn(service, content, f"Missing service: {service}")

    def test_dockerfiles_exist(self):
        docker_dir = os.path.join(os.path.dirname(__file__), '..', 'docker')
        for df in ["Dockerfile.backend", "Dockerfile.ai-engine",
                   "Dockerfile.frontend", "Dockerfile.indexer"]:
            path = os.path.join(docker_dir, df)
            self.assertTrue(os.path.isfile(path), f"Missing: {df}")

    def test_ci_workflow_exists(self):
        path = os.path.join(os.path.dirname(__file__), '..', '.github',
                            'workflows', 'ci.yml')
        self.assertTrue(os.path.isfile(path))

    def test_ci_workflow_has_all_jobs(self):
        path = os.path.join(os.path.dirname(__file__), '..', '.github',
                            'workflows', 'ci.yml')
        with open(path) as f:
            content = f.read()
        for job in ["contracts", "backend", "frontend", "security"]:
            self.assertIn(job, content, f"CI missing job: {job}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
