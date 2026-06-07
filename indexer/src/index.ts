/**
 * CREDITROOT X — Blockchain Event Indexer
 * Listens to on-chain events and persists them to PostgreSQL.
 * Uses viem for RPC connections and event watching.
 */
import { createPublicClient, http, webSocket, parseAbiItem, type Log } from "viem";
import { sepolia } from "viem/chains";
import * as dotenv from "dotenv";
import { Pool } from "pg";

dotenv.config();

// =========================================================
// DATABASE CONNECTION
// =========================================================
const db = new Pool({
  connectionString: process.env.DATABASE_URL || "postgresql://creditrootx:password@localhost:5432/creditrootx",
  max: 10,
});

// =========================================================
// VIEM CLIENT
// =========================================================
const client = createPublicClient({
  chain:     sepolia,
  transport: http(process.env.ETHEREUM_RPC_URL || "https://eth-sepolia.g.alchemy.com/v2/YOUR_KEY"),
});

// =========================================================
// CONTRACT ADDRESSES (from deployment)
// =========================================================
const CONTRACTS = {
  creditScorer:       (process.env.CREDIT_SCORER_ADDRESS    || "0x0000000000000000000000000000000000000001") as `0x${string}`,
  soulToken:          (process.env.SOUL_TOKEN_ADDRESS        || "0x0000000000000000000000000000000000000002") as `0x${string}`,
  lendingPool:        (process.env.LENDING_POOL_ADDRESS      || "0x0000000000000000000000000000000000000003") as `0x${string}`,
  attestationRegistry:(process.env.ATTESTATION_ADDRESS      || "0x0000000000000000000000000000000000000004") as `0x${string}`,
  governanceToken:    (process.env.GOVERNANCE_TOKEN_ADDRESS  || "0x0000000000000000000000000000000000000005") as `0x${string}`,
};

// =========================================================
// EVENT ABIS
// =========================================================
const EVENTS = {
  ScoreUpdated: parseAbiItem(
    "event ScoreUpdated(address indexed wallet, uint256 oldScore, uint256 newScore, uint256 timestamp)"
  ),
  IdentityMinted: parseAbiItem(
    "event IdentityMinted(address indexed wallet, uint256 indexed tokenId, uint256 timestamp)"
  ),
  LoanIssued: parseAbiItem(
    "event LoanIssued(uint256 indexed loanId, address indexed borrower, uint256 principal, uint256 apy, uint256 dueTime)"
  ),
  LoanRepaid: parseAbiItem(
    "event LoanRepaid(uint256 indexed loanId, address indexed borrower, uint256 amount, bool fullRepayment)"
  ),
  LoanDefaulted: parseAbiItem(
    "event LoanDefaulted(uint256 indexed loanId, address indexed borrower)"
  ),
  LoanLiquidated: parseAbiItem(
    "event LoanLiquidated(uint256 indexed loanId, address indexed liquidator, uint256 collateralSeized)"
  ),
  AttestationCreated: parseAbiItem(
    "event AttestationCreated(uint256 indexed id, address indexed attester, address indexed subject, uint256 weight, uint256 staked)"
  ),
  AttestationRevoked: parseAbiItem(
    "event AttestationRevoked(uint256 indexed id, address indexed attester, address indexed subject)"
  ),
};

// =========================================================
// EVENT HANDLERS
// =========================================================
async function handleScoreUpdated(log: Log) {
  const { wallet, oldScore, newScore } = log.args as any;
  console.log(`📊 ScoreUpdated: ${wallet} → ${oldScore} → ${newScore}`);

  await db.query(
    `INSERT INTO score_history (wallet_address, score, score_delta, trigger, tx_hash, block_number, recorded_at)
     VALUES ($1, $2, $3, $4, $5, $6, NOW())
     ON CONFLICT DO NOTHING`,
    [wallet, newScore.toString(), (Number(newScore) - Number(oldScore)).toString(), "oracle_update", log.transactionHash, log.blockNumber?.toString()]
  );

  await db.query(
    `UPDATE credit_profiles SET current_score = $1, last_scored_at = NOW(), updated_at = NOW()
     WHERE wallet_address = LOWER($2)`,
    [newScore.toString(), wallet]
  );
}

async function handleIdentityMinted(log: Log) {
  const { wallet, tokenId } = log.args as any;
  console.log(`🪪 IdentityMinted: ${wallet} tokenId=${tokenId}`);

  await db.query(
    `UPDATE credit_profiles SET soul_token_id = $1, updated_at = NOW()
     WHERE wallet_address = LOWER($2)`,
    [tokenId.toString(), wallet]
  );
}

async function handleLoanIssued(log: Log) {
  const { loanId, borrower, principal, apy, dueTime } = log.args as any;
  console.log(`💰 LoanIssued: ${borrower} borrowed ${principal} (loanId=${loanId})`);

  await db.query(
    `INSERT INTO loans (on_chain_loan_id, borrower_address, principal, apy, status, credit_score_at_issuance, start_time, due_time, asset_symbol, tx_hash_issued, block_number_issued)
     VALUES ($1, $2, $3, $4, 'active', 0, NOW(), to_timestamp($5), 'USDC', $6, $7)
     ON CONFLICT (on_chain_loan_id) DO NOTHING`,
    [loanId.toString(), borrower.toLowerCase(), principal.toString(), apy.toString(), Number(dueTime), log.transactionHash, log.blockNumber?.toString()]
  );
}

async function handleLoanRepaid(log: Log) {
  const { loanId, borrower, amount, fullRepayment } = log.args as any;
  console.log(`✅ LoanRepaid: loanId=${loanId} amount=${amount} full=${fullRepayment}`);

  if (fullRepayment) {
    await db.query(
      `UPDATE loans SET status = 'repaid', repaid_at = NOW(), total_repaid = $1, tx_hash_repaid = $2, updated_at = NOW()
       WHERE on_chain_loan_id = $3`,
      [amount.toString(), log.transactionHash, loanId.toString()]
    );
  } else {
    await db.query(
      `UPDATE loans SET total_repaid = total_repaid + $1, updated_at = NOW()
       WHERE on_chain_loan_id = $2`,
      [amount.toString(), loanId.toString()]
    );
  }

  // Insert repayment record
  await db.query(
    `INSERT INTO repayments (loan_id, amount, on_time, tx_hash, paid_at)
     SELECT id, $1, true, $2, NOW() FROM loans WHERE on_chain_loan_id = $3`,
    [amount.toString(), log.transactionHash, loanId.toString()]
  );
}

async function handleLoanLiquidated(log: Log) {
  const { loanId, liquidator, collateralSeized } = log.args as any;
  console.log(`🚨 LoanLiquidated: loanId=${loanId} liquidator=${liquidator}`);

  await db.query(
    `UPDATE loans SET status = 'liquidated', liquidated_at = NOW(), updated_at = NOW()
     WHERE on_chain_loan_id = $1`,
    [loanId.toString()]
  );
}

async function handleAttestationCreated(log: Log) {
  const { id, attester, subject, weight, staked } = log.args as any;
  console.log(`🤝 AttestationCreated: ${attester} → ${subject} (weight=${weight})`);

  await db.query(
    `INSERT INTO attestations (on_chain_id, attester_address, subject_address, weight, staked_amount, active, tx_hash, created_at)
     VALUES ($1, LOWER($2), LOWER($3), $4, $5, true, $6, NOW())
     ON CONFLICT (on_chain_id) DO NOTHING`,
    [id.toString(), attester, subject, weight.toString(), staked.toString(), log.transactionHash]
  );
}

// =========================================================
// START INDEXER
// =========================================================
async function startIndexer() {
  console.log("🔍 CREDITROOT X Blockchain Indexer starting...");

  const blockNumber = await client.getBlockNumber();
  console.log(`  Current block: ${blockNumber}`);
  console.log(`  Network: ${sepolia.name} (chainId: ${sepolia.id})`);

  // Watch CreditScorer events
  client.watchEvent({
    address: CONTRACTS.creditScorer,
    event:   EVENTS.ScoreUpdated,
    onLogs:  (logs) => logs.forEach(handleScoreUpdated),
    onError: (err) => console.error("ScoreUpdated watch error:", err),
    poll:    true,
    pollingInterval: 4000,
  });

  // Watch SoulToken events
  client.watchEvent({
    address: CONTRACTS.soulToken,
    event:   EVENTS.IdentityMinted,
    onLogs:  (logs) => logs.forEach(handleIdentityMinted),
    onError: (err) => console.error("IdentityMinted watch error:", err),
    poll:    true,
    pollingInterval: 4000,
  });

  // Watch LendingPool events
  client.watchEvent({
    address: CONTRACTS.lendingPool,
    event:   EVENTS.LoanIssued,
    onLogs:  (logs) => logs.forEach(handleLoanIssued),
    onError: (err) => console.error("LoanIssued watch error:", err),
    poll:    true,
    pollingInterval: 4000,
  });

  client.watchEvent({
    address: CONTRACTS.lendingPool,
    event:   EVENTS.LoanRepaid,
    onLogs:  (logs) => logs.forEach(handleLoanRepaid),
    onError: (err) => console.error("LoanRepaid watch error:", err),
    poll:    true,
    pollingInterval: 4000,
  });

  client.watchEvent({
    address: CONTRACTS.lendingPool,
    event:   EVENTS.LoanLiquidated,
    onLogs:  (logs) => logs.forEach(handleLoanLiquidated),
    onError: (err) => console.error("LoanLiquidated watch error:", err),
    poll:    true,
    pollingInterval: 4000,
  });

  // Watch Attestation events
  client.watchEvent({
    address: CONTRACTS.attestationRegistry,
    event:   EVENTS.AttestationCreated,
    onLogs:  (logs) => logs.forEach(handleAttestationCreated),
    onError: (err) => console.error("AttestationCreated watch error:", err),
    poll:    true,
    pollingInterval: 4000,
  });

  console.log("✅ All event watchers active. Indexer running...\n");
}

startIndexer().catch(console.error);

// Graceful shutdown
process.on("SIGINT", async () => {
  console.log("\n🛑 Shutting down indexer...");
  await db.end();
  process.exit(0);
});
