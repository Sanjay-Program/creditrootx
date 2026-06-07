// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "forge-std/Test.sol";
import "../../src/CreditScorer.sol";
import "../../src/DynamicLendingPool.sol";

/**
 * @title FuzzLendingPool
 * @notice Foundry fuzz tests for DynamicLendingPool.
 *         Tests invariants that must hold for any input.
 */
contract FuzzLendingPool is Test {
    CreditScorer scorer;
    DynamicLendingPool pool;

    address admin    = address(0x1);
    address oracle   = address(0x2);
    address treasury = address(0x3);

    bytes32 constant ORACLE_ROLE = keccak256("ORACLE_ROLE");

    function setUp() public {
        vm.startPrank(admin);
        scorer = new CreditScorer(admin);
        scorer.grantRole(ORACLE_ROLE, oracle);
        vm.stopPrank();
    }

    /**
     * @dev Invariant: Score must always be in [300, 900] range.
     */
    function testFuzz_ScoreAlwaysInRange(
        uint8 a, uint8 b, uint8 c, uint8 d, uint8 e, uint8 f, uint8 g
    ) public {
        // Clamp to 0-100
        uint16 wa = uint16(a % 101);
        uint16 wb = uint16(b % 101);
        uint16 wc = uint16(c % 101);
        uint16 wd = uint16(d % 101);
        uint16 we = uint16(e % 101);
        uint16 wf = uint16(f % 101);
        uint16 wg = uint16(g % 101);

        vm.prank(oracle);
        scorer.updateScore(address(0xDEAD), wa, wb, wc, wd, we, wf, wg);

        uint256 score = scorer.getScore(address(0xDEAD));
        assertGe(score, 300, "Score below 300");
        assertLe(score, 900, "Score above 900");
    }

    /**
     * @dev Invariant: Higher components always produce >= score.
     */
    function testFuzz_MonotonicallyIncreasing(
        uint8 base, uint8 boost
    ) public {
        uint16 b = uint16(base % 51);   // 0–50
        uint16 t = uint16(b + (boost % 51)); // 0–100

        vm.prank(oracle);
        scorer.updateScore(address(0xA), b, b, b, b, b, b, b);
        uint256 low = scorer.getScore(address(0xA));

        vm.prank(oracle);
        scorer.updateScore(address(0xB), t, t, t, t, t, t, t);
        uint256 high = scorer.getScore(address(0xB));

        assertLe(low, high, "Higher inputs produced lower score");
    }

    /**
     * @dev Invariant: Score at max inputs should always be 900.
     */
    function test_MaxInputsProduceMaxScore() public {
        vm.prank(oracle);
        scorer.updateScore(address(0xC), 100, 100, 100, 100, 100, 100, 100);
        uint256 score = scorer.getScore(address(0xC));
        assertEq(score, 900, "Max inputs should produce 900");
    }

    /**
     * @dev Invariant: Score at min inputs should produce 300.
     */
    function test_MinInputsProduceMinScore() public {
        vm.prank(oracle);
        scorer.updateScore(address(0xD), 0, 0, 0, 0, 0, 0, 0);
        uint256 score = scorer.getScore(address(0xD));
        assertEq(score, 300, "Min inputs should produce 300");
    }

    /**
     * @dev Fuzz: Score history grows monotonically (no deletion).
     */
    function testFuzz_HistoryGrows(uint8 iterations) public {
        uint8 n = uint8(iterations % 20) + 1;
        for (uint8 i = 0; i < n; i++) {
            vm.prank(oracle);
            scorer.updateScore(address(0xE), i % 101, 50, 50, 50, 50, 50, 50);
        }
        CreditScorer.ScoreSnapshot[] memory history = scorer.getHistory(address(0xE));
        assertEq(history.length, n > 20 ? 20 : n, "History length mismatch");
    }
}
