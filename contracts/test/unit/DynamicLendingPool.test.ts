import { expect } from "chai";
import { ethers } from "hardhat";
import { DynamicLendingPool, CreditScorer } from "../typechain-types";
import { SignerWithAddress } from "@nomicfoundation/hardhat-ethers/signers";

describe("DynamicLendingPool", () => {
  let pool: DynamicLendingPool;
  let scorer: CreditScorer;
  let mockUSDC: any;
  let admin: SignerWithAddress;
  let oracle: SignerWithAddress;
  let borrower: SignerWithAddress;
  let lender: SignerWithAddress;
  let liquidator: SignerWithAddress;

  const ORACLE_ROLE      = ethers.id("ORACLE_ROLE");
  const LIQUIDATOR_ROLE  = ethers.id("LIQUIDATOR_ROLE");
  const SCORER_ROLE      = ethers.id("SCORER_ROLE");
  const LOAN_AMOUNT      = ethers.parseUnits("1000", 6); // 1000 USDC
  const DEPOSIT_AMOUNT   = ethers.parseUnits("100000", 6);

  beforeEach(async () => {
    [admin, oracle, borrower, lender, liquidator] = await ethers.getSigners();

    // Deploy mock ERC20 for USDC
    const MockERC20 = await ethers.getContractFactory("MockERC20");
    mockUSDC = await MockERC20.deploy("USD Coin", "USDC", 6);
    await mockUSDC.waitForDeployment();

    // Mint tokens
    await mockUSDC.mint(lender.address, DEPOSIT_AMOUNT);
    await mockUSDC.mint(borrower.address, LOAN_AMOUNT * 2n);

    // Deploy scorer
    const CreditScorerFactory = await ethers.getContractFactory("CreditScorer");
    scorer = await CreditScorerFactory.deploy(admin.address);
    await scorer.grantRole(ORACLE_ROLE, oracle.address);

    // Set borrower to max score (Exceptional tier — no collateral needed)
    await scorer.connect(oracle).updateScore(
      borrower.address, 100, 100, 100, 100, 100, 100, 100
    );

    // Deploy pool
    const Pool = await ethers.getContractFactory("DynamicLendingPool");
    pool = await Pool.deploy(admin.address, await mockUSDC.getAddress(), admin.address);
    await pool.waitForDeployment();
    await pool.setCreditScorer(await scorer.getAddress());
    await pool.grantRole(LIQUIDATOR_ROLE, liquidator.address);

    // Lender deposits
    await mockUSDC.connect(lender).approve(await pool.getAddress(), DEPOSIT_AMOUNT);
    await pool.connect(lender).deposit(DEPOSIT_AMOUNT);
  });

  describe("Deposits", () => {
    it("should accept lender deposits", async () => {
      expect(await pool.totalDeposits()).to.equal(DEPOSIT_AMOUNT);
    });

    it("should revert zero deposit", async () => {
      await expect(pool.connect(lender).deposit(0n))
        .to.be.revertedWith("DLP: zero deposit");
    });
  });

  describe("Borrowing", () => {
    it("should issue loan to qualified borrower", async () => {
      await expect(
        pool.connect(borrower).borrow(LOAN_AMOUNT, 30 * 24 * 3600)
      ).to.emit(pool, "LoanIssued");

      expect(await pool.totalBorrowed()).to.equal(LOAN_AMOUNT);
    });

    it("should revert if borrower score below minimum", async () => {
      // Low score borrower
      const [,,,, lowScorer] = await ethers.getSigners();
      await scorer.connect(oracle).updateScore(lowScorer.address, 0, 0, 0, 0, 0, 0, 0);

      await expect(
        pool.connect(lowScorer).borrow(LOAN_AMOUNT, 30 * 24 * 3600)
      ).to.be.revertedWith("DLP: score too low");
    });

    it("should revert if borrower has existing active loan", async () => {
      await pool.connect(borrower).borrow(LOAN_AMOUNT, 30 * 24 * 3600);
      await expect(
        pool.connect(borrower).borrow(LOAN_AMOUNT, 30 * 24 * 3600)
      ).to.be.revertedWith("DLP: existing active loan");
    });

    it("should revert for amounts below minimum", async () => {
      await expect(
        pool.connect(borrower).borrow(ethers.parseUnits("10", 6), 30 * 24 * 3600)
      ).to.be.revertedWith("DLP: below minimum");
    });
  });

  describe("Repayment", () => {
    it("should accept full repayment and close loan", async () => {
      const tx = await pool.connect(borrower).borrow(LOAN_AMOUNT, 30 * 24 * 3600);
      const receipt = await tx.wait();

      const loanId = 1n;
      const owed = await pool.totalOwed(loanId);

      await mockUSDC.connect(borrower).approve(await pool.getAddress(), owed);
      await expect(pool.connect(borrower).repay(loanId, owed))
        .to.emit(pool, "LoanRepaid")
        .withArgs(loanId, borrower.address, owed, true);

      const loan = await pool.getLoan(loanId);
      expect(loan.status).to.equal(2n); // LoanStatus.Repaid
    });

    it("should accept partial repayment", async () => {
      await pool.connect(borrower).borrow(LOAN_AMOUNT, 30 * 24 * 3600);
      const partial = LOAN_AMOUNT / 2n;

      await mockUSDC.connect(borrower).approve(await pool.getAddress(), partial);
      await expect(pool.connect(borrower).repay(1n, partial))
        .to.emit(pool, "LoanRepaid")
        .withArgs(1n, borrower.address, partial, false);
    });
  });

  describe("Dynamic APY", () => {
    it("should compute lower APY for higher score", async () => {
      const loan1 = await pool.connect(borrower).borrow(LOAN_AMOUNT, 30 * 24 * 3600);
      const l1 = await pool.getLoan(1n);
      expect(l1.apy).to.be.gt(0n);
      expect(l1.apy).to.be.lte(1000n); // Low risk for high score
    });
  });

  describe("Utilization Rate", () => {
    it("should track utilization correctly", async () => {
      await pool.connect(borrower).borrow(LOAN_AMOUNT, 30 * 24 * 3600);
      const util = await pool.getUtilizationRate();
      expect(util).to.equal((LOAN_AMOUNT * 10000n) / DEPOSIT_AMOUNT);
    });
  });
});
