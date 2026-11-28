/**
 * End-to-end Sepolia demonstration.
 *
 * Plays all three roles with three *distinct* externally owned accounts:
 *   - the funded deployer key from .env acts as the lender,
 *   - two ephemeral wallets are generated at runtime and funded from the
 *     deployer so that the borrower and referee are genuinely separate
 *     accounts. Ephemeral keys never touch the repository.
 *
 * Three loans are exercised:
 *   Loan 1  confirmed return  -> full refund to the borrower
 *   Loan 2  open dispute      -> referee ruling, both parties withdraw
 *   Loan 3  never funded      -> timeout expiry with zero credit
 *
 * Every transaction hash, block number and gas figure is written to
 * deployment/sepolia-demo-log.json and deployment/sepolia-demo-log.md.
 *
 * Usage:
 *   npx hardhat run scripts/demo.js --network sepolia
 */
const fs = require("fs");
const path = require("path");
const hre = require("hardhat");

const DEPLOYMENT_FILE = path.join(__dirname, "..", "deployment", "deployment-info.json");
const LOG_JSON = path.join(__dirname, "..", "deployment", "sepolia-demo-log.json");
const LOG_MD = path.join(__dirname, "..", "deployment", "sepolia-demo-log.md");

const DEPOSIT = hre.ethers.parseEther(process.env.DEMO_DEPOSIT_ETH || "0.001");
// Seconds the unfunded offer waits before it can be expired (default 7 minutes).
const EXPIRY_DELAY = BigInt(process.env.DEMO_EXPIRY_SECONDS || 420);
const BPS = 10_000n;

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function main() {
  const { ethers, network } = hre;
  const provider = ethers.provider;

  const [lender] = await ethers.getSigners();
  if (!lender) throw new Error("Set SEPOLIA_PRIVATE_KEY in .env first.");

  const info = JSON.parse(fs.readFileSync(DEPLOYMENT_FILE, "utf8"));
  if (info.network !== network.name) {
    throw new Error(`deployment-info.json is for ${info.network}, not ${network.name}`);
  }

  const code = await provider.getCode(info.address);
  if (code === "0x") {
    throw new Error(
      `No contract deployed at ${info.address} on ${network.name}. Run scripts/deploy.js on the same network first.`,
    );
  }

  const escrow = await ethers.getContractAt("EquipmentDepositEscrow", info.address, lender);

  console.log("Escrow    :", info.address);
  console.log("Lender    :", lender.address);
  console.log("Balance   :", ethers.formatEther(await provider.getBalance(lender.address)), "ETH");

  // --- three distinct EOA roles -------------------------------------------
  const borrower = ethers.Wallet.createRandom().connect(provider);
  const referee = ethers.Wallet.createRandom().connect(provider);
  console.log("Borrower  :", borrower.address, "(ephemeral)");
  console.log("Referee   :", referee.address, "(ephemeral)");

  const steps = [];
  const latestTimestamp = async () => BigInt((await provider.getBlock("latest")).timestamp);

  /** Sends a transaction, waits for the receipt and records the evidence. */
  async function step(label, txPromise, extra = {}) {
    const tx = await txPromise;
    const receipt = await tx.wait();
    const record = {
      label,
      from: tx.from,
      to: tx.to,
      transactionHash: receipt.hash,
      blockNumber: receipt.blockNumber,
      gasUsed: receipt.gasUsed.toString(),
      ...extra,
    };
    steps.push(record);
    console.log(`  ${label.padEnd(46)} ${receipt.hash}  block ${receipt.blockNumber}`);
    return record;
  }

  const feeData = await provider.getFeeData();
  const gasPrice = feeData.maxFeePerGas ?? feeData.gasPrice ?? ethers.parseUnits("2", "gwei");

  console.log("\nFunding the two secondary accounts …");
  await step("fund borrower account", lender.sendTransaction({ to: borrower.address, value: ethers.parseEther("0.01") }));
  await step("fund referee account", lender.sendTransaction({ to: referee.address, value: ethers.parseEther("0.005") }));

  const itemId = (label) => ethers.id(label);

  // ---------------------------------------------------------------- loan 1
  console.log("\nLoan 1 — confirmed return");
  const now1 = await latestTimestamp();
  const d1 = {
    fundBy: now1 + 900n,
    reportBy: now1 + 900n + 3600n,
    challengeBy: now1 + 900n + 7200n,
    ruleBy: now1 + 900n + 10_800n,
  };

  let rec = await step(
    "loan 1: lender creates offer",
    escrow.connect(lender).createOffer(
      itemId("CSIT5760-CAMERA-A7III-001"),
      borrower.address,
      referee.address,
      DEPOSIT,
      d1.fundBy,
      d1.reportBy,
      d1.challengeBy,
      d1.ruleBy,
      6_000,
    ),
  );
  const loan1 = await loanIdFrom(escrow, rec.transactionHash);
  await step("loan 1: referee accepts role", escrow.connect(referee).acceptRefereeRole(loan1), { loanId: loan1.toString() });
  await step("loan 1: borrower funds deposit", escrow.connect(borrower).fundLoan(loan1, { value: DEPOSIT }), { loanId: loan1.toString() });
  await step("loan 1: borrower reports return", escrow.connect(borrower).reportReturn(loan1), { loanId: loan1.toString() });
  await step("loan 1: lender confirms return", escrow.connect(lender).confirmReturn(loan1), { loanId: loan1.toString() });
  await step("loan 1: borrower withdraws refund", escrow.connect(borrower).withdraw(loan1), { loanId: loan1.toString() });

  // ---------------------------------------------------------------- loan 2
  console.log("\nLoan 2 — dispute and referee ruling");
  const now2 = await latestTimestamp();
  const d2 = {
    fundBy: now2 + 900n,
    reportBy: now2 + 900n + 3600n,
    challengeBy: now2 + 900n + 7200n,
    ruleBy: now2 + 900n + 10_800n,
  };

  rec = await step(
    "loan 2: lender creates offer",
    escrow.connect(lender).createOffer(
      itemId("CSIT5760-AUDIO-MIXER-014"),
      borrower.address,
      referee.address,
      DEPOSIT,
      d2.fundBy,
      d2.reportBy,
      d2.challengeBy,
      d2.ruleBy,
      6_000,
    ),
  );
  const loan2 = await loanIdFrom(escrow, rec.transactionHash);
  await step("loan 2: referee accepts role", escrow.connect(referee).acceptRefereeRole(loan2), { loanId: loan2.toString() });
  await step("loan 2: borrower funds deposit", escrow.connect(borrower).fundLoan(loan2, { value: DEPOSIT }), { loanId: loan2.toString() });
  await step("loan 2: borrower reports return", escrow.connect(borrower).reportReturn(loan2), { loanId: loan2.toString() });
  await step("loan 2: lender opens dispute", escrow.connect(lender).openDispute(loan2), { loanId: loan2.toString() });
  await step("loan 2: referee rules 65/35 to borrower", escrow.connect(referee).ruleDispute(loan2, 6_500), { loanId: loan2.toString() });
  await step("loan 2: borrower withdraws ruling share", escrow.connect(borrower).withdraw(loan2), { loanId: loan2.toString() });
  await step("loan 2: lender withdraws ruling share", escrow.connect(lender).withdraw(loan2), { loanId: loan2.toString() });

  // ---------------------------------------------------------------- loan 3
  console.log("\nLoan 3 — unfunded offer expires by timeout");
  const now3 = await latestTimestamp();
  const expiry = now3 + EXPIRY_DELAY;
  rec = await step(
    "loan 3: lender creates offer (never funded)",
    escrow.connect(lender).createOffer(
      itemId("CSIT5760-PROJECTOR-007"),
      borrower.address,
      referee.address,
      DEPOSIT,
      expiry,
      expiry + 3600n,
      expiry + 7200n,
      expiry + 10_800n,
      5_000,
    ),
  );
  const loan3 = await loanIdFrom(escrow, rec.transactionHash);

  const latest = BigInt(await provider.getBlock("latest").then((b) => b.timestamp));
  const waitMs = Number(expiry - latest + 30n) * 1000;
  if (waitMs > 0) {
    console.log(`\nWaiting ${Math.round(waitMs / 1000)}s for fundBy of loan 3 …`);
    await sleep(waitMs);
  }

  // Anyone can settle; the referee (an unrelated party to the funding) does it.
  await step("loan 3: anyone finalizes the funding timeout", escrow.connect(referee).finalizeTimeout(loan3), {
    loanId: loan3.toString(),
  });

  const finalState = {
    loan1: await snapshot(escrow, loan1, [lender.address, borrower.address]),
    loan2: await snapshot(escrow, loan2, [lender.address, borrower.address]),
    loan3: await snapshot(escrow, loan3, [lender.address, borrower.address]),
    escrowBalance: (await provider.getBalance(info.address)).toString(),
    totalEscrowed: (await escrow.totalEscrowed()).toString(),
  };

  const log = {
    network: network.name,
    chainId: info.chainId,
    contract: info.address,
    etherscanUrl: info.etherscanUrl,
    roles: {
      lender: lender.address,
      borrower: borrower.address,
      referee: referee.address,
      note: "borrower and referee are ephemeral keys generated for this demonstration",
    },
    depositWei: DEPOSIT.toString(),
    gasPriceUsedGwei: ethers.formatUnits(gasPrice, "gwei"),
    steps,
    finalState,
    recordedAt: new Date().toISOString(),
  };

  fs.writeFileSync(LOG_JSON, JSON.stringify(log, null, 2) + "\n");
  fs.writeFileSync(LOG_MD, renderMarkdown(log));
  console.log("\nWrote deployment/sepolia-demo-log.json and deployment/sepolia-demo-log.md");
  console.log("Final state:", JSON.stringify(finalState, null, 2));

  // Best-effort sweep of leftover Sepolia ETH from ephemeral wallets back to lender
  for (const [label, wallet] of [["borrower", borrower], ["referee", referee]]) {
    try {
      const bal = await provider.getBalance(wallet.address);
      const fee = await provider.getFeeData();
      const maxFee = fee.maxFeePerGas ?? fee.gasPrice ?? ethers.parseUnits("2", "gwei");
      const reserve = 21_000n * maxFee * 2n;
      if (bal > reserve) {
        const sweepTx = await wallet.sendTransaction({ to: lender.address, value: bal - reserve });
        await sweepTx.wait();
        console.log(`Swept leftover ETH from ephemeral ${label} back to lender.`);
      }
    } catch {
      /* non-fatal cleanup */
    }
  }
}

/** Reads the loan id out of the LoanCreated event of a known transaction. */
async function loanIdFrom(escrow, txHash) {
  const receipt = await hre.ethers.provider.getTransactionReceipt(txHash);
  for (const log of receipt.logs) {
    try {
      const parsed = escrow.interface.parseLog(log);
      if (parsed?.name === "LoanCreated") return parsed.args.loanId;
    } catch {
      /* not one of our events */
    }
  }
  throw new Error(`LoanCreated not found in ${txHash}`);
}

async function snapshot(escrow, loanId, accounts) {
  const loan = await escrow.getLoan(loanId);
  const credits = {};
  for (const account of accounts) {
    credits[account] = (await escrow.creditOf(loanId, account)).toString();
  }
  return {
    loanId: loanId.toString(),
    status: Number(loan.status),
    deposit: loan.deposit.toString(),
    credits,
  };
}

function renderMarkdown(log) {
  const rows = log.steps
    .map(
      (s, i) =>
        `| ${i + 1} | ${s.label} | \`${s.transactionHash}\` | ${s.blockNumber} | ${s.gasUsed} |`,
    )
    .join("\n");

  return `# Sepolia demonstration log

- Network: ${log.network} (chain id ${log.chainId})
- Contract: \`${log.contract}\`
- Etherscan: ${log.etherscanUrl}
- Lender: \`${log.roles.lender}\`
- Borrower: \`${log.roles.borrower}\` (ephemeral)
- Referee: \`${log.roles.referee}\` (ephemeral)
- Deposit per loan: ${hre.ethers.formatEther(log.depositWei)} ETH

| # | Step | Transaction hash | Block | Gas used |
|---|------|------------------|-------|----------|
${rows}

## Final on-chain state

\`\`\`json
${JSON.stringify(log.finalState, null, 2)}
\`\`\`
`;
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
