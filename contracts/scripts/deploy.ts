import { ethers } from "hardhat";
import { parseEther, ZeroAddress } from "ethers";

/**
 * CREDITROOT X — Full Protocol Deployment Script
 *
 * Deployment Order:
 * 1. GovernanceToken (CRT)
 * 2. TreasuryVault
 * 3. TimelockController
 * 4. DAOGovernor
 * 5. CreditScorer
 * 6. CreditSoulToken
 * 7. AttestationRegistry
 * 8. DynamicLendingPool
 * 9. ReputationStaking
 *
 * Then: wire roles between contracts
 */
async function main() {
  const [deployer] = await ethers.getSigners();
  const network = await ethers.provider.getNetwork();

  console.log("=".repeat(60));
  console.log("  CREDITROOT X — Protocol Deployment");
  console.log("=".repeat(60));
  console.log(`Network:   ${network.name} (chainId: ${network.chainId})`);
  console.log(`Deployer:  ${deployer.address}`);
  console.log(`Balance:   ${ethers.formatEther(await ethers.provider.getBalance(deployer.address))} ETH`);
  console.log("=".repeat(60));

  // --------------------------------------------------------
  // 1. TREASURY VAULT
  // --------------------------------------------------------
  console.log("\n[1/9] Deploying TreasuryVault...");
  const TreasuryVault = await ethers.getContractFactory("TreasuryVault");
  const treasury = await TreasuryVault.deploy(deployer.address, [deployer.address]);
  await treasury.waitForDeployment();
  console.log(`  ✅ TreasuryVault: ${await treasury.getAddress()}`);

  // --------------------------------------------------------
  // 2. GOVERNANCE TOKEN (CRT)
  // --------------------------------------------------------
  console.log("\n[2/9] Deploying GovernanceToken (CRT)...");
  const GovernanceToken = await ethers.getContractFactory("GovernanceToken");
  const crt = await GovernanceToken.deploy(deployer.address, await treasury.getAddress());
  await crt.waitForDeployment();
  console.log(`  ✅ GovernanceToken (CRT): ${await crt.getAddress()}`);

  // --------------------------------------------------------
  // 3. TIMELOCK CONTROLLER (2-day delay)
  // --------------------------------------------------------
  console.log("\n[3/9] Deploying TimelockController...");
  const TimelockController = await ethers.getContractFactory("TimelockController");
  const timelock = await TimelockController.deploy(
    2 * 24 * 3600,           // 2-day min delay
    [deployer.address],       // proposers (will be replaced by governor)
    [ZeroAddress],            // executors: anyone
    deployer.address          // admin
  );
  await timelock.waitForDeployment();
  console.log(`  ✅ TimelockController: ${await timelock.getAddress()}`);

  // --------------------------------------------------------
  // 4. DAO GOVERNOR
  // --------------------------------------------------------
  console.log("\n[4/9] Deploying DAOGovernor...");
  const DAOGovernor = await ethers.getContractFactory("DAOGovernor");
  const governor = await DAOGovernor.deploy(await crt.getAddress(), await timelock.getAddress());
  await governor.waitForDeployment();
  console.log(`  ✅ DAOGovernor: ${await governor.getAddress()}`);

  // Grant PROPOSER_ROLE to governor, revoke from deployer
  const PROPOSER_ROLE = await timelock.PROPOSER_ROLE();
  const EXECUTOR_ROLE  = await timelock.EXECUTOR_ROLE();
  const CANCELLER_ROLE = await timelock.CANCELLER_ROLE();
  const TIMELOCK_ADMIN = await timelock.DEFAULT_ADMIN_ROLE();

  await timelock.grantRole(PROPOSER_ROLE, await governor.getAddress());
  await timelock.grantRole(CANCELLER_ROLE, await governor.getAddress());
  await timelock.revokeRole(TIMELOCK_ADMIN, deployer.address);
  console.log("  ✅ Timelock roles configured");

  // --------------------------------------------------------
  // 5. CREDIT SCORER
  // --------------------------------------------------------
  console.log("\n[5/9] Deploying CreditScorer...");
  const CreditScorer = await ethers.getContractFactory("CreditScorer");
  const scorer = await CreditScorer.deploy(deployer.address);
  await scorer.waitForDeployment();
  console.log(`  ✅ CreditScorer: ${await scorer.getAddress()}`);

  // --------------------------------------------------------
  // 6. CREDIT SOUL TOKEN
  // --------------------------------------------------------
  console.log("\n[6/9] Deploying CreditSoulToken...");
  const CreditSoulToken = await ethers.getContractFactory("CreditSoulToken");
  const soulToken = await CreditSoulToken.deploy(
    deployer.address,
    "ipfs://QmCreditRootXMetadata/"
  );
  await soulToken.waitForDeployment();
  console.log(`  ✅ CreditSoulToken: ${await soulToken.getAddress()}`);

  // --------------------------------------------------------
  // 7. ATTESTATION REGISTRY
  // --------------------------------------------------------
  console.log("\n[7/9] Deploying AttestationRegistry...");
  const AttestationRegistry = await ethers.getContractFactory("AttestationRegistry");
  const attestation = await AttestationRegistry.deploy(deployer.address);
  await attestation.waitForDeployment();
  console.log(`  ✅ AttestationRegistry: ${await attestation.getAddress()}`);

  // --------------------------------------------------------
  // 8. DYNAMIC LENDING POOL
  // --------------------------------------------------------
  // Note: For local testing, use a mock USDC; on testnet use real USDC address
  const USDC_SEPOLIA = process.env.USDC_ADDRESS || "0x1c7D4B196Cb0C7B01d743Fbc6116a902379C7238";
  console.log("\n[8/9] Deploying DynamicLendingPool...");
  const DynamicLendingPool = await ethers.getContractFactory("DynamicLendingPool");
  const lendingPool = await DynamicLendingPool.deploy(
    deployer.address,
    USDC_SEPOLIA,
    await treasury.getAddress()
  );
  await lendingPool.waitForDeployment();
  console.log(`  ✅ DynamicLendingPool: ${await lendingPool.getAddress()}`);

  // --------------------------------------------------------
  // 9. REPUTATION STAKING
  // --------------------------------------------------------
  console.log("\n[9/9] Deploying ReputationStaking...");
  const ReputationStaking = await ethers.getContractFactory("ReputationStaking");
  const staking = await ReputationStaking.deploy(deployer.address, await crt.getAddress());
  await staking.waitForDeployment();
  console.log(`  ✅ ReputationStaking: ${await staking.getAddress()}`);

  // --------------------------------------------------------
  // WIRE ROLES BETWEEN CONTRACTS
  // --------------------------------------------------------
  console.log("\n[Wiring] Configuring cross-contract roles...");

  const ORACLE_ROLE   = ethers.id("ORACLE_ROLE");
  const SCORER_ROLE   = ethers.id("SCORER_ROLE");
  const MINTER_ROLE   = ethers.id("MINTER_ROLE");
  const UPDATER_ROLE  = ethers.id("UPDATER_ROLE");
  const SLASHER_ROLE  = ethers.id("SLASHER_ROLE");

  // CreditScorer → CreditSoulToken (mint + update on score change)
  await soulToken.setCreditScorer(await scorer.getAddress());

  // LendingPool → CreditScorer (record repayment events)
  await scorer.grantRole(SCORER_ROLE, await lendingPool.getAddress());
  await scorer.grantRole(ORACLE_ROLE, deployer.address); // deployer as initial oracle relayer

  // Wire lending pool to scorer and soul token
  await lendingPool.setCreditScorer(await scorer.getAddress());
  await lendingPool.setSoulToken(await soulToken.getAddress());

  // Wire attestation to CRT token
  await attestation.setGovernanceToken(await crt.getAddress());
  await attestation.setCreditScorer(await scorer.getAddress());

  // Lend pool → staking (slasher on default)
  await staking.grantRole(SLASHER_ROLE, await lendingPool.getAddress());

  // Grant CRT mint to staking (rewards)
  await crt.grantRole(MINTER_ROLE, await staking.getAddress());

  console.log("  ✅ All roles wired");

  // --------------------------------------------------------
  // PRINT DEPLOYMENT SUMMARY
  // --------------------------------------------------------
  const deploymentData = {
    network:    network.name,
    chainId:    network.chainId.toString(),
    deployer:   deployer.address,
    contracts: {
      TreasuryVault:        await treasury.getAddress(),
      GovernanceToken:      await crt.getAddress(),
      TimelockController:   await timelock.getAddress(),
      DAOGovernor:          await governor.getAddress(),
      CreditScorer:         await scorer.getAddress(),
      CreditSoulToken:      await soulToken.getAddress(),
      AttestationRegistry:  await attestation.getAddress(),
      DynamicLendingPool:   await lendingPool.getAddress(),
      ReputationStaking:    await staking.getAddress(),
    }
  };

  console.log("\n" + "=".repeat(60));
  console.log("  DEPLOYMENT COMPLETE");
  console.log("=".repeat(60));
  console.log(JSON.stringify(deploymentData, null, 2));

  // Write to file for frontend consumption
  const fs = await import("fs");
  fs.writeFileSync(
    `../scripts/deployments/${network.chainId}.json`,
    JSON.stringify(deploymentData, null, 2)
  );
  console.log(`\n  📁 Addresses saved to scripts/deployments/${network.chainId}.json`);
}

main()
  .then(() => process.exit(0))
  .catch((err) => {
    console.error("Deployment failed:", err);
    process.exit(1);
  });
