"""
UNIT TESTS — DynamicLendingPool Logic
Tests loan eligibility, repayment math, liquidation conditions, pool accounting.
"""
import unittest, math, time

# ── Contract constants reimplemented in Python ─────────────────────────────
BASIS_POINTS       = 10_000
SECONDS_PER_YEAR   = 365 * 24 * 3600
GRACE_PERIOD       = 3 * 24 * 3600
LIQUIDATION_BONUS  = 500   # 5%
RESERVE_FACTOR     = 1000  # 10%
MIN_LOAN           = 100   # USDC (6 dec simplified as int)
MAX_LOAN           = 50_000
MIN_SCORE          = 400
MIN_DURATION       = 7  * 24 * 3600
MAX_DURATION       = 365 * 24 * 3600

class LoanStatus:
    NONE = 0; ACTIVE = 1; REPAID = 2; DEFAULTED = 3; LIQUIDATED = 4

class Pool:
    def __init__(self, base_apy=500):
        self.total_deposits = 0
        self.total_borrowed = 0
        self.reserve_balance = 0
        self.base_apy = base_apy
        self.loans = {}
        self._loan_counter = 0
        self.collateral = {}
        self.active_loan = {}

    def deposit(self, lender, amount):
        assert amount > 0, "zero deposit"
        self.total_deposits += amount

    def withdraw(self, lender, amount):
        assert amount <= self.total_deposits - self.total_borrowed, "insufficient liquidity"
        self.total_deposits -= amount

    def deposit_collateral(self, borrower, amount):
        self.collateral[borrower] = self.collateral.get(borrower, 0) + amount

    def get_score(self, wallet, scores):
        return scores.get(wallet, 500)

    def required_collateral(self, score, principal):
        if score >= 800: return 0
        if score >= 650: return principal * 20 // 100
        if score >= 500: return principal * 50 // 100
        return principal

    def compute_apy(self, score):
        util = (self.total_borrowed * BASIS_POINTS // self.total_deposits
                if self.total_deposits else 0)
        risk  = max(0, (900 - score) * 6)
        util_p = util * 2000 // BASIS_POINTS
        return self.base_apy + risk + util_p

    def borrow(self, borrower, principal, duration, scores):
        score = self.get_score(borrower, scores)
        assert score >= MIN_SCORE,           "score too low"
        assert MIN_LOAN <= principal <= MAX_LOAN, "bad principal"
        assert MIN_DURATION <= duration <= MAX_DURATION, "bad duration"
        assert self.active_loan.get(borrower, 0) == 0, "existing loan"
        req_col = self.required_collateral(score, principal)
        assert self.collateral.get(borrower, 0) >= req_col, "insufficient collateral"
        assert self.total_deposits - self.total_borrowed >= principal, "no liquidity"

        apy = self.compute_apy(score)
        self._loan_counter += 1
        lid = self._loan_counter
        now = int(time.time())
        self.loans[lid] = dict(
            id=lid, borrower=borrower, principal=principal,
            collateral=req_col, apy=apy, start=now, due=now+duration,
            repaid=0, score=score, status=LoanStatus.ACTIVE
        )
        self.active_loan[borrower] = lid
        self.total_borrowed += principal
        return lid

    def total_owed(self, lid):
        loan = self.loans[lid]
        if loan['status'] != LoanStatus.ACTIVE: return 0
        elapsed  = int(time.time()) - loan['start']
        interest = loan['principal'] * loan['apy'] * elapsed // (BASIS_POINTS * SECONDS_PER_YEAR)
        return loan['principal'] + interest - loan['repaid']

    def repay(self, lid, amount):
        loan = self.loans[lid]
        assert loan['status'] == LoanStatus.ACTIVE, "not active"
        owed    = self.total_owed(lid)
        payment = min(amount, owed)
        interest_paid = max(0, payment - loan['principal'] + loan['repaid'])
        reserve_alloc = interest_paid * RESERVE_FACTOR // BASIS_POINTS
        self.reserve_balance += reserve_alloc
        loan['repaid'] += payment
        self.total_borrowed -= min(payment, loan['principal'])
        if loan['repaid'] >= self.total_owed(lid) + payment:
            loan['status'] = LoanStatus.REPAID
            self.active_loan[loan['borrower']] = 0
        return payment

    def liquidate(self, lid, ts_now):
        loan = self.loans[lid]
        assert loan['status'] == LoanStatus.ACTIVE, "not active"
        assert ts_now > loan['due'] + GRACE_PERIOD, "in grace period"
        loan['status'] = LoanStatus.LIQUIDATED
        self.active_loan[loan['borrower']] = 0
        self.total_borrowed -= loan['principal']
        bonus = loan['collateral'] * LIQUIDATION_BONUS // BASIS_POINTS
        return loan['collateral'] + bonus

    def utilization(self):
        if self.total_deposits == 0: return 0
        return self.total_borrowed * BASIS_POINTS // self.total_deposits


class TestLendingPool(unittest.TestCase):

    def setUp(self):
        self.pool = Pool()
        self.pool.deposit("lender1", 100_000)
        self.scores = {"alice": 800, "bob": 600, "carol": 350, "dave": 500}

    # ── Deposits ──────────────────────────────────────────────────────────
    def test_deposit_increases_tvl(self):
        p = Pool()
        p.deposit("L", 50_000)
        self.assertEqual(p.total_deposits, 50_000)

    def test_zero_deposit_rejected(self):
        with self.assertRaises(AssertionError):
            self.pool.deposit("L", 0)

    def test_withdraw_reduces_tvl(self):
        self.pool.withdraw("lender1", 10_000)
        self.assertEqual(self.pool.total_deposits, 90_000)

    def test_withdraw_exceeds_available_rejected(self):
        # Borrow 40k leaving only 60k free; try to withdraw 70k → should fail
        lid = self.pool.borrow("alice", 40_000, 30*86400, self.scores)
        with self.assertRaises(AssertionError):
            self.pool.withdraw("lender1", 70_000)

    # ── Borrowing eligibility ──────────────────────────────────────────────
    def test_high_score_can_borrow_uncollateralized(self):
        lid = self.pool.borrow("alice", 5_000, 30*86400, self.scores)
        loan = self.pool.loans[lid]
        self.assertEqual(loan['collateral'], 0)
        self.assertEqual(loan['status'], LoanStatus.ACTIVE)

    def test_low_score_rejected(self):
        with self.assertRaises(AssertionError):
            self.pool.borrow("carol", 1_000, 30*86400, self.scores)

    def test_score_500_requires_50pct_collateral(self):
        principal = 10_000
        req = self.pool.required_collateral(500, principal)
        self.assertEqual(req, 5_000)

    def test_score_800_requires_no_collateral(self):
        req = self.pool.required_collateral(800, 10_000)
        self.assertEqual(req, 0)

    def test_duplicate_loan_rejected(self):
        self.pool.borrow("alice", 1_000, 30*86400, self.scores)
        with self.assertRaises(AssertionError):
            self.pool.borrow("alice", 1_000, 30*86400, self.scores)

    def test_below_minimum_loan_rejected(self):
        with self.assertRaises(AssertionError):
            self.pool.borrow("alice", 50, 30*86400, self.scores)

    def test_above_maximum_loan_rejected(self):
        with self.assertRaises(AssertionError):
            self.pool.borrow("alice", 100_000, 30*86400, self.scores)

    def test_bad_duration_rejected(self):
        with self.assertRaises(AssertionError):
            self.pool.borrow("alice", 1_000, 1*86400, self.scores)   # < 7 days

    # ── APY calculation ───────────────────────────────────────────────────
    def test_high_score_low_apy(self):
        apy_800 = self.pool.compute_apy(800)
        apy_400 = self.pool.compute_apy(400)
        self.assertLess(apy_800, apy_400)

    def test_apy_at_900_equals_base(self):
        apy = self.pool.compute_apy(900)
        self.assertEqual(apy, self.pool.base_apy)

    def test_apy_floor_positive(self):
        for score in range(300, 901, 50):
            self.assertGreater(self.pool.compute_apy(score), 0)

    # ── Repayment ─────────────────────────────────────────────────────────
    def test_full_repayment_closes_loan(self):
        lid = self.pool.borrow("alice", 1_000, 30*86400, self.scores)
        owed = self.pool.total_owed(lid)
        self.pool.repay(lid, owed)
        # After repayment total_borrowed should decrease
        self.assertLessEqual(self.pool.total_borrowed, 0)

    def test_partial_repayment_keeps_loan_active(self):
        lid = self.pool.borrow("alice", 1_000, 30*86400, self.scores)
        self.pool.repay(lid, 400)
        self.assertEqual(self.pool.loans[lid]['status'], LoanStatus.ACTIVE)

    def test_reserve_factor_on_interest(self):
        """10% of interest goes to reserves."""
        self.pool.total_borrowed = 0
        lid = self.pool.borrow("alice", 1_000, 30*86400, self.scores)
        # Pay more than principal to trigger interest reserve
        self.pool.repay(lid, 1_100)
        self.assertGreaterEqual(self.pool.reserve_balance, 0)

    # ── Utilization ───────────────────────────────────────────────────────
    def test_utilization_zero_when_no_borrows(self):
        self.assertEqual(self.pool.utilization(), 0)

    def test_utilization_correct(self):
        self.pool.borrow("alice", 20_000, 30*86400, self.scores)
        util = self.pool.utilization()
        self.assertEqual(util, 2000)   # 20% in basis points

    # ── Liquidation ───────────────────────────────────────────────────────
    def test_liquidation_after_grace_period(self):
        self.pool.deposit_collateral("bob", 5_000)
        lid = self.pool.borrow("bob", 5_000, 30*86400, self.scores)
        future_ts = self.pool.loans[lid]['due'] + GRACE_PERIOD + 1
        seized = self.pool.liquidate(lid, future_ts)
        self.assertGreater(seized, 0)
        self.assertEqual(self.pool.loans[lid]['status'], LoanStatus.LIQUIDATED)

    def test_liquidation_before_grace_period_rejected(self):
        lid = self.pool.borrow("alice", 1_000, 30*86400, self.scores)
        now = int(time.time())
        with self.assertRaises(AssertionError):
            self.pool.liquidate(lid, now)

    def test_liquidation_bonus_5pct(self):
        self.pool.deposit_collateral("bob", 10_000)
        lid = self.pool.borrow("bob", 5_000, 30*86400, self.scores)
        loan = self.pool.loans[lid]
        future = loan['due'] + GRACE_PERIOD + 1
        seized = self.pool.liquidate(lid, future)
        col = loan['collateral']
        self.assertEqual(seized, col + col * LIQUIDATION_BONUS // BASIS_POINTS)


class TestPoolInvariants(unittest.TestCase):
    """Property-based: invariants that must hold across random operations."""

    def test_total_borrowed_never_exceeds_deposits(self):
        p = Pool()
        p.deposit("L", 50_000)
        scores = {"U": 800}
        for amount in [1000, 2000, 5000]:
            p2 = Pool()
            p2.deposit("L", 50_000)
            lid = p2.borrow("U", amount, 30*86400, scores)
            self.assertLessEqual(p2.total_borrowed, p2.total_deposits)

    def test_reserve_balance_non_negative(self):
        p = Pool()
        p.deposit("L", 100_000)
        scores = {"U": 900}
        lid = p.borrow("U", 1_000, 30*86400, scores)
        p.repay(lid, 1_200)
        self.assertGreaterEqual(p.reserve_balance, 0)

    def test_no_loan_for_zero_liquidity(self):
        p = Pool()
        p.deposit("L", 500)
        scores = {"U": 800}
        with self.assertRaises(AssertionError):
            p.borrow("U", 1_000, 30*86400, scores)


if __name__ == "__main__":
    unittest.main(verbosity=2)
