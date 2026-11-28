const { ethers } = require("hardhat");
const { time } = require("@nomicfoundation/hardhat-network-helpers");

const HOUR = 60 * 60;
const DAY = 24 * HOUR;

const BPS_DENOMINATOR = 10_000n;
const MIN_PHASE_INTERVAL = BigInt(HOUR);

const Status = {
  None: 0n,
  Offered: 1n,
  Funded: 2n,
  ReturnReported: 3n,
  Disputed: 4n,
  Settled: 5n,
  Expired: 6n,
};

const itemId = (label) => ethers.id(label); // keccak256 of a UTF-8 string -> bytes32

const ONE_ETH = ethers.parseEther("1");

/** @returns {{fundBy:number, reportBy:number, challengeBy:number, ruleBy:number}} */
async function futureDeadlines(offset = HOUR) {
  const now = await time.latest();
  const fundBy = now + offset;
  const reportBy = fundBy + DAY;
  const challengeBy = reportBy + DAY;
  const ruleBy = challengeBy + DAY;
  return { fundBy, reportBy, challengeBy, ruleBy };
}

async function deployEscrowFixture() {
  const [deployer, lender, borrower, referee, outsider, other] = await ethers.getSigners();
  const Escrow = await ethers.getContractFactory("EquipmentDepositEscrow");
  const escrow = await Escrow.deploy();
  await escrow.waitForDeployment();
  return { escrow, deployer, lender, borrower, referee, outsider, other };
}

/** Builds a terms object with sensible defaults and optional overrides. */
async function buildTerms(overrides = {}) {
  const { borrower, referee } = overrides;
  const deadlines = await futureDeadlines(overrides.offset ?? HOUR);
  return {
    itemId: overrides.itemId ?? itemId("CAMERA-A7III-001"),
    borrower: borrower.address ?? borrower,
    referee: referee.address ?? referee,
    deposit: overrides.deposit ?? ONE_ETH,
    fundBy: overrides.fundBy ?? deadlines.fundBy,
    reportBy: overrides.reportBy ?? deadlines.reportBy,
    challengeBy: overrides.challengeBy ?? deadlines.challengeBy,
    ruleBy: overrides.ruleBy ?? deadlines.ruleBy,
    fallbackBps: overrides.fallbackBps ?? 6000,
  };
}

/**
 * Creates a loan as `lender` and returns its id together with the stored record.
 * @returns {Promise<{loanId: bigint, loan: any}>}
 */
async function createLoan(escrow, lender, terms) {
  const tx = await escrow
    .connect(lender)
    .createOffer(
      terms.itemId,
      terms.borrower,
      terms.referee,
      terms.deposit,
      terms.fundBy,
      terms.reportBy,
      terms.challengeBy,
      terms.ruleBy,
      terms.fallbackBps,
    );
  await tx.wait();
  const loanId = (await escrow.nextLoanId()) - 1n;
  const loan = await escrow.getLoan(loanId);
  return { loanId, loan };
}

/** Puts a loan into the Funded state (referee consent + borrower deposit). */
async function fundedLoan(escrow, roles, overrides = {}) {
  const terms = await buildTerms({
    borrower: roles.borrower,
    referee: roles.referee,
    ...overrides,
  });
  const { loanId, loan } = await createLoan(escrow, roles.lender, terms);
  await escrow.connect(roles.referee).acceptRefereeRole(loanId);
  await escrow.connect(roles.borrower).fundLoan(loanId, { value: terms.deposit });
  return { loanId, loan, terms };
}

/** Puts a loan into the ReturnReported state. */
async function reportedLoan(escrow, roles, overrides = {}) {
  const ctx = await fundedLoan(escrow, roles, overrides);
  await escrow.connect(roles.borrower).reportReturn(ctx.loanId);
  return ctx;
}

/** Puts a loan into the Disputed state. */
async function disputedLoan(escrow, roles, overrides = {}) {
  const ctx = await reportedLoan(escrow, roles, overrides);
  await escrow.connect(roles.lender).openDispute(ctx.loanId);
  return ctx;
}

module.exports = {
  HOUR,
  DAY,
  BPS_DENOMINATOR,
  MIN_PHASE_INTERVAL,
  Status,
  ONE_ETH,
  itemId,
  futureDeadlines,
  deployEscrowFixture,
  buildTerms,
  createLoan,
  fundedLoan,
  reportedLoan,
  disputedLoan,
  time,
};
