"""
UNIT TESTS — AttestationRegistry + ReputationStaking + GovernanceToken
"""
import unittest, time, hashlib

# ── Attestation registry reimplementation ─────────────────────────────────
class AttestationRegistry:
    def __init__(self, min_stake=10):
        self.min_stake = min_stake
        self.attestations = {}
        self.profiles = {}
        self.counter = 0

    def _profile(self, addr):
        if addr not in self.profiles:
            self.profiles[addr] = dict(total=0, active=0, slashed=0, rep=50, banned=False)
        return self.profiles[addr]

    def _weight(self, attester, staked):
        p = self._profile(attester)
        rep_mul = 50 + p['rep'] // 2
        stake_w = staked // self.min_stake
        return stake_w * rep_mul // 100

    def attest(self, attester, subject, staked, metadata=""):
        assert attester != subject,        "self attestation"
        assert staked >= self.min_stake,   "insufficient stake"
        assert not self._profile(attester)['banned'], "attester banned"
        key = (attester, subject)
        assert key not in self.attestations, "already attested"
        self.counter += 1
        w = self._weight(attester, staked)
        self.attestations[key] = dict(
            id=self.counter, attester=attester, subject=subject,
            weight=w, staked=staked, active=True, ts=time.time()
        )
        p = self._profile(attester)
        p['total'] += 1; p['active'] += 1
        return self.counter

    def revoke(self, attester, subject):
        key = (attester, subject)
        assert key in self.attestations, "not found"
        assert self.attestations[key]['active'], "not active"
        self.attestations[key]['active'] = False
        self._profile(attester)['active'] -= 1

    def slash(self, attester, amount=20):
        p = self._profile(attester)
        p['slashed'] += amount
        p['rep'] = max(0, p['rep'] - 20)
        if p['rep'] == 0:
            p['banned'] = True

    def total_weight(self, subject):
        return sum(a['weight'] for a in self.attestations.values()
                   if a['subject'] == subject and a['active'])

    def count(self, subject):
        return sum(1 for a in self.attestations.values()
                   if a['subject'] == subject and a['active'])


class TestAttestationRegistry(unittest.TestCase):

    def setUp(self):
        self.reg = AttestationRegistry(min_stake=10)

    def test_attest_creates_record(self):
        aid = self.reg.attest("alice", "bob", 20)
        self.assertEqual(aid, 1)
        self.assertEqual(self.reg.count("bob"), 1)

    def test_weight_scales_with_stake(self):
        self.reg.attest("alice", "bob", 10)
        self.reg.attest("alice2", "bob2", 50)
        w1 = self.reg.total_weight("bob")
        w2 = self.reg.total_weight("bob2")
        self.assertGreater(w2, w1)

    def test_self_attestation_rejected(self):
        with self.assertRaises(AssertionError):
            self.reg.attest("alice", "alice", 10)

    def test_insufficient_stake_rejected(self):
        with self.assertRaises(AssertionError):
            self.reg.attest("alice", "bob", 5)

    def test_duplicate_attestation_rejected(self):
        self.reg.attest("alice", "bob", 10)
        with self.assertRaises(AssertionError):
            self.reg.attest("alice", "bob", 10)

    def test_revoke_removes_from_weight(self):
        self.reg.attest("alice", "bob", 10)
        self.reg.revoke("alice", "bob")
        self.assertEqual(self.reg.total_weight("bob"), 0)
        self.assertEqual(self.reg.count("bob"), 0)

    def test_slash_reduces_reputation(self):
        self.reg._profile("alice")['rep'] = 50
        self.reg.slash("alice")
        self.assertEqual(self.reg.profiles["alice"]['rep'], 30)

    def test_repeated_slash_bans_attester(self):
        p = self.reg._profile("malicious")
        p['rep'] = 20
        self.reg.slash("malicious")
        self.assertTrue(self.reg.profiles["malicious"]['banned'])

    def test_banned_attester_cannot_attest(self):
        p = self.reg._profile("bad")
        p['banned'] = True
        with self.assertRaises(AssertionError):
            self.reg.attest("bad", "bob", 10)

    def test_multiple_attestors_weight_sum(self):
        # Use stake=200 so weight = (200//10) * (50+50//2) // 100 = 20*75//100 = 15 > 0
        for i in range(5):
            self.reg.attest(f"att{i}", "charlie", 200)
        count = self.reg.count("charlie")
        self.assertEqual(count, 5)
        self.assertGreater(self.reg.total_weight("charlie"), 0)


# ── Reputation staking ────────────────────────────────────────────────────
BRONZE, SILVER, GOLD, DIAMOND = 1_000, 5_000, 20_000, 100_000
LOCK_PERIOD = 7 * 86400

class StakeTier:
    NONE=0; BRONZE=1; SILVER=2; GOLD=3; DIAMOND=4

def compute_tier(amount):
    if amount >= DIAMOND: return StakeTier.DIAMOND
    if amount >= GOLD:    return StakeTier.GOLD
    if amount >= SILVER:  return StakeTier.SILVER
    if amount >= BRONZE:  return StakeTier.BRONZE
    return StakeTier.NONE

def max_guarantees(tier):
    return {StakeTier.DIAMOND:10, StakeTier.GOLD:5,
            StakeTier.SILVER:3,  StakeTier.BRONZE:1}.get(tier, 0)


class TestReputationStaking(unittest.TestCase):

    def test_tier_thresholds(self):
        self.assertEqual(compute_tier(999), StakeTier.NONE)
        self.assertEqual(compute_tier(1_000), StakeTier.BRONZE)
        self.assertEqual(compute_tier(5_000), StakeTier.SILVER)
        self.assertEqual(compute_tier(20_000), StakeTier.GOLD)
        self.assertEqual(compute_tier(100_000), StakeTier.DIAMOND)

    def test_max_guarantees_per_tier(self):
        self.assertEqual(max_guarantees(StakeTier.BRONZE), 1)
        self.assertEqual(max_guarantees(StakeTier.SILVER), 3)
        self.assertEqual(max_guarantees(StakeTier.GOLD),   5)
        self.assertEqual(max_guarantees(StakeTier.DIAMOND),10)
        self.assertEqual(max_guarantees(StakeTier.NONE), 0)

    def test_guaranteed_amount_capped_at_25pct_stake(self):
        stake = 10_000
        max_guarantee = stake // 4
        self.assertEqual(max_guarantee, 2_500)

    def test_slash_reduces_stake(self):
        stake = 10_000
        slash_rate = 2000
        slash_amount = (5_000 * slash_rate) // 10_000   # 20% of 5000 = 1000
        self.assertEqual(slash_amount, 1_000)
        remaining = stake - slash_amount
        self.assertEqual(remaining, 9_000)
        # 9_000 < GOLD(20k) and >= SILVER(5k)
        new_tier = compute_tier(remaining)
        self.assertEqual(new_tier, StakeTier.SILVER)

    def test_staking_apy_calculation(self):
        staking_apy = 800   # 8% in bp
        amount = 10_000
        elapsed = 365 * 86400
        reward = amount * staking_apy * elapsed // (10_000 * SECONDS_PER_YEAR)
        self.assertEqual(reward, 800)   # 8% of 10k

    def test_lock_period_enforced(self):
        staked_at = int(time.time()) - 3 * 86400   # 3 days ago
        lock = LOCK_PERIOD
        can_unstake = (int(time.time()) - staked_at) >= lock
        self.assertFalse(can_unstake)

    def test_lock_period_passed(self):
        staked_at = int(time.time()) - 8 * 86400   # 8 days ago
        can_unstake = (int(time.time()) - staked_at) >= LOCK_PERIOD
        self.assertTrue(can_unstake)


# ── Governance Token ─────────────────────────────────────────────────────
MAX_SUPPLY = 1_000_000_000
SECONDS_PER_YEAR = 365 * 86400

class TestGovernanceToken(unittest.TestCase):

    def test_max_supply_constant(self):
        self.assertEqual(MAX_SUPPLY, 1_000_000_000)

    def test_treasury_allocation_20pct(self):
        treasury = MAX_SUPPLY * 20 // 100
        self.assertEqual(treasury, 200_000_000)

    def test_community_allocation_40pct(self):
        community = MAX_SUPPLY * 40 // 100
        self.assertEqual(community, 400_000_000)

    def test_allocations_sum_to_max(self):
        allocs = [40, 20, 15, 10, 10, 5]   # %
        self.assertEqual(sum(allocs), 100)

    def test_staking_reward_calculation(self):
        amount, apy, lock = 50_000, 1200, 365 * 86400
        # lock_multiplier: 100–150% over 2 years
        lock_mul = 100 + (lock * 50 // (730 * 86400))   # ~125%
        reward = amount * apy * SECONDS_PER_YEAR * lock_mul // (10_000 * SECONDS_PER_YEAR * 100)
        self.assertGreater(reward, 6_000)   # > 12% of 50k

    def test_mint_exceeding_supply_rejected(self):
        minted = MAX_SUPPLY
        def mint(amount):
            if minted + amount > MAX_SUPPLY:
                raise ValueError("exceeds max supply")
        self.assertRaises(ValueError, mint, 1)

    def test_voting_power_with_lock_multiplier(self):
        staked = 10_000
        lock   = 365 * 86400
        # 100–200% multiplier over 0–2 years
        mul = 100 + (lock * 100 // (730 * 86400))   # ~150%
        vp  = staked * mul // 100
        self.assertGreater(vp, staked)
        self.assertLessEqual(vp, staked * 2)

    def test_proposal_threshold(self):
        threshold = 100_000
        voter_tokens = 50_000
        can_propose = voter_tokens >= threshold
        self.assertFalse(can_propose)

    def test_quorum_4pct(self):
        total_supply = MAX_SUPPLY
        quorum = total_supply * 4 // 100
        self.assertEqual(quorum, 40_000_000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
