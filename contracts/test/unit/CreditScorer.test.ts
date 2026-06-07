import { expect } from "chai";
import { ethers } from "hardhat";
import { CreditScorer, CreditSoulToken } from "../typechain-types";
import { SignerWithAddress } from "@nomicfoundation/hardhat-ethers/signers";

describe("CreditScorer", () => {
  let scorer: CreditScorer;
  let soulToken: CreditSoulToken;
  let admin: SignerWithAddress;
  let oracle: SignerWithAddress;
  let user1: SignerWithAddress;
  let user2: SignerWithAddress;

  const ORACLE_ROLE  = ethers.id("ORACLE_ROLE");
  const SCORER_ROLE  = ethers.id("SCORER_ROLE");

  beforeEach(async () => {
    [admin, oracle, user1, user2] = await ethers.getSigners();

    const CreditScorer = await ethers.getContractFactory("CreditScorer");
    scorer = await CreditScorer.deploy(admin.address);
    await scorer.waitForDeployment();

    await scorer.grantRole(ORACLE_ROLE, oracle.address);
  });

  // =========================================================
  // SCORE COMPUTATION
  // =========================================================
  describe("Score Computation", () => {
    it("should return BASE_SCORE for unscored wallet", async () => {
      const score = await scorer.getScore(user1.address);
      expect(score).to.equal(500n);
    });

    it("should compute score in range 300–900", async () => {
      await scorer.connect(oracle).updateScore(
        user1.address,
        80, 70, 90, 60, 50, 85, 40
      );
      const score = await scorer.getScore(user1.address);
      expect(score).to.be.gte(300n);
      expect(score).to.be.lte(900n);
    });

    it("should produce higher score with better inputs", async () => {
      await scorer.connect(oracle).updateScore(user1.address, 100, 100, 100, 100, 100, 100, 100);
      await scorer.connect(oracle).updateScore(user2.address, 0, 0, 0, 0, 0, 0, 0);

      const highScore = await scorer.getScore(user1.address);
      const lowScore  = await scorer.getScore(user2.address);
      expect(highScore).to.be.gt(lowScore);
    });

    it("should return Exceptional tier for score ≥ 800", async () => {
      await scorer.connect(oracle).updateScore(user1.address, 100, 100, 100, 100, 100, 100, 100);
      const tier = await scorer.getScoreTier(user1.address);
      expect(tier).to.equal("Exceptional");
    });

    it("should return Poor tier for minimum score", async () => {
      await scorer.connect(oracle).updateScore(user1.address, 0, 0, 0, 0, 0, 0, 0);
      const tier = await scorer.getScoreTier(user1.address);
      expect(tier).to.equal("Poor");
    });
  });

  // =========================================================
  // ACCESS CONTROL
  // =========================================================
  describe("Access Control", () => {
    it("should revert if non-oracle calls updateScore", async () => {
      await expect(
        scorer.connect(user1).updateScore(user2.address, 50, 50, 50, 50, 50, 50, 50)
      ).to.be.revertedWithCustomError(scorer, "AccessControlUnauthorizedAccount");
    });

    it("should revert if component > 100", async () => {
      await expect(
        scorer.connect(oracle).updateScore(user1.address, 101, 50, 50, 50, 50, 50, 50)
      ).to.be.revertedWith("CreditScorer: component > 100");
    });
  });

  // =========================================================
  // WEIGHTS
  // =========================================================
  describe("Weight Management", () => {
    it("should update weights when total = 10000", async () => {
      await scorer.connect(admin).updateWeights({
        walletAge:          2000,
        txFrequency:        1000,
        repaymentHistory:   3000,
        defiParticipation:  1500,
        attestationCount:    500,
        aiOracle:           1500,
        governanceActivity:  500,
        reserved:              0
      });
      const w = await scorer.weights();
      expect(w.walletAge).to.equal(2000n);
    });

    it("should revert if weights don't sum to 10000", async () => {
      await expect(
        scorer.connect(admin).updateWeights({
          walletAge: 1000, txFrequency: 1000, repaymentHistory: 1000,
          defiParticipation: 1000, attestationCount: 1000, aiOracle: 1000,
          governanceActivity: 1000, reserved: 0
        })
      ).to.be.revertedWith("CreditScorer: weights must sum to 10000");
    });
  });

  // =========================================================
  // SCORE HISTORY
  // =========================================================
  describe("Score History", () => {
    it("should store score history", async () => {
      await scorer.connect(oracle).updateScore(user1.address, 50, 50, 50, 50, 50, 50, 50);
      await scorer.connect(oracle).updateScore(user1.address, 80, 80, 80, 80, 80, 80, 80);

      const history = await scorer.getHistory(user1.address);
      expect(history.length).to.equal(2);
      expect(history[0].score).to.be.lt(history[1].score);
    });
  });

  // =========================================================
  // PAUSABILITY
  // =========================================================
  describe("Pausability", () => {
    it("should pause and prevent score updates", async () => {
      await scorer.connect(admin).pause();
      await expect(
        scorer.connect(oracle).updateScore(user1.address, 50, 50, 50, 50, 50, 50, 50)
      ).to.be.revertedWithCustomError(scorer, "EnforcedPause");
    });

    it("should unpause and allow score updates", async () => {
      await scorer.connect(admin).pause();
      await scorer.connect(admin).unpause();
      await expect(
        scorer.connect(oracle).updateScore(user1.address, 50, 50, 50, 50, 50, 50, 50)
      ).to.not.be.reverted;
    });
  });

  // =========================================================
  // THRESHOLD CHECK
  // =========================================================
  describe("Threshold", () => {
    it("should correctly check threshold", async () => {
      await scorer.connect(oracle).updateScore(user1.address, 80, 80, 80, 80, 80, 80, 80);
      const score = await scorer.getScore(user1.address);
      expect(await scorer.meetsThreshold(user1.address, score)).to.be.true;
      expect(await scorer.meetsThreshold(user1.address, 901n)).to.be.false;
    });
  });
});
