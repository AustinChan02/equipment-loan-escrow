const { expect } = require("chai");
const { ethers } = require("hardhat");
const { loadFixture } = require("@nomicfoundation/hardhat-network-helpers");
const h = require("./helpers");

const escrowBalance = async (escrow) => ethers.provider.getBalance(await escrow.getAddress());

/** Sums the outstanding credits of `accounts` over `loanIds`. */
async function outstandingCredits(escrow, loanIds, accounts) {
  let total = 0n;
  for (const loanId of loanIds) {
    for (const account of accounts) {
      total += await escrow.creditOf(loanId, account);
    }
  }
  return total;
}

/** The accounting invariant: held Ether equals the tracked escrowed total. */
async function expectAccountingInvariant(escrow) {
  expect(await escrowBalance(escrow)).to.equal(await escrow.totalEscrowed());
}

describe("EquipmentDepositEscrow — pull payments and accounting", function () {
  it("T-100 pays a confirmed refund to the borrower exactly once", async () => {
    const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
    const roles = { lender: signers.lender, borrower: signers.borrower, referee: signers.referee };
    const { loanId, terms } = await h.reportedLoan(escrow, roles);
    await escrow.connect(signers.lender).confirmReturn(loanId);

    const tx = escrow.connect(signers.borrower).withdraw(loanId);
    await expect(tx)
      .to.emit(escrow, "Withdrawal")
      .withArgs(loanId, signers.borrower.address, terms.deposit);
    await expect(tx).to.changeEtherBalances(
      [signers.borrower, escrow],
      [terms.deposit, -terms.deposit],
    );

    expect(await escrow.creditOf(loanId, signers.borrower.address)).to.equal(0n);
    expect(await escrow.totalEscrowed()).to.equal(0n);
    expect(await escrowBalance(escrow)).to.equal(0n);
  });

  it("T-101 rejects a repeated withdrawal and a withdrawal with no credit", async () => {
    const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
    const roles = { lender: signers.lender, borrower: signers.borrower, referee: signers.referee };
    const { loanId } = await h.reportedLoan(escrow, roles);
    await escrow.connect(signers.lender).confirmReturn(loanId);
    await escrow.connect(signers.borrower).withdraw(loanId);

    await expect(escrow.connect(signers.borrower).withdraw(loanId)).to.be.revertedWithCustomError(
      escrow,
      "NothingToWithdraw",
    );
    await expect(escrow.connect(signers.outsider).withdraw(loanId)).to.be.revertedWithCustomError(
      escrow,
      "NothingToWithdraw",
    );
    // The lender was never credited on this loan because the refund was full.
    await expect(escrow.connect(signers.lender).withdraw(loanId)).to.be.revertedWithCustomError(
      escrow,
      "NothingToWithdraw",
    );
  });

  it("T-102 pays both parties their ruling credits", async () => {
    const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
    const roles = { lender: signers.lender, borrower: signers.borrower, referee: signers.referee };
    const { loanId, terms } = await h.disputedLoan(escrow, roles);
    await escrow.connect(signers.referee).ruleDispute(loanId, 7_500);

    const borrowerCredit = (terms.deposit * 7_500n) / h.BPS_DENOMINATOR;
    const lenderCredit = terms.deposit - borrowerCredit;

    await expect(escrow.connect(signers.borrower).withdraw(loanId)).to.changeEtherBalances(
      [signers.borrower, escrow],
      [borrowerCredit, -borrowerCredit],
    );
    await expect(escrow.connect(signers.lender).withdraw(loanId)).to.changeEtherBalances(
      [signers.lender, escrow],
      [lenderCredit, -lenderCredit],
    );

    expect(await escrow.totalEscrowed()).to.equal(0n);
    expect(await escrowBalance(escrow)).to.equal(0n);
  });

  it("T-103 keeps credits of concurrent loans independent for a shared participant", async () => {
    const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
    const roles = { lender: signers.lender, borrower: signers.borrower, referee: signers.referee };

    const first = await h.reportedLoan(escrow, roles);
    await escrow.connect(signers.lender).confirmReturn(first.loanId);
    const second = await h.reportedLoan(escrow, roles);
    await escrow.connect(signers.lender).confirmReturn(second.loanId);
    // A third loan in the same wallet but a different lifecycle state.
    const third = await h.disputedLoan(escrow, roles);

    expect(await escrow.creditOf(first.loanId, signers.borrower.address)).to.equal(h.ONE_ETH);
    expect(await escrow.creditOf(second.loanId, signers.borrower.address)).to.equal(h.ONE_ETH);
    expect(await escrow.creditOf(third.loanId, signers.borrower.address)).to.equal(0n);

    await escrow.connect(signers.borrower).withdraw(first.loanId);

    // Withdrawing one loan must not touch the other loan's credit.
    expect(await escrow.creditOf(first.loanId, signers.borrower.address)).to.equal(0n);
    expect(await escrow.creditOf(second.loanId, signers.borrower.address)).to.equal(h.ONE_ETH);
    expect(await escrow.totalEscrowed()).to.equal(h.ONE_ETH * 3n - h.ONE_ETH);
    await expectAccountingInvariant(escrow);
  });

  it("T-104 preserves a credit when the recipient rejects the transfer", async () => {
    const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
    const receiver = await (await ethers.getContractFactory("RejectingReceiver")).deploy(
      await escrow.getAddress(),
    );
    await receiver.waitForDeployment();
    const receiverAddress = await receiver.getAddress();

    const terms = await h.buildTerms({ borrower: receiverAddress, referee: signers.referee });
    const { loanId } = await h.createLoan(escrow, signers.lender, terms);
    await receiver.setLoanId(loanId);
    await escrow.connect(signers.referee).acceptRefereeRole(loanId);
    await receiver.fundLoan({ value: terms.deposit });
    await receiver.reportReturn();

    await escrow.connect(signers.lender).openDispute(loanId);
    await escrow.connect(signers.referee).ruleDispute(loanId, 5_000);

    const half = terms.deposit / 2n;
    expect(await escrow.creditOf(loanId, receiverAddress)).to.equal(half);

    // The broken claimant cannot be paid, but its credit survives and the other
    // claimant is completely unaffected.
    await expect(receiver.attemptWithdraw()).to.be.revertedWithCustomError(escrow, "TransferFailed");
    expect(await escrow.creditOf(loanId, receiverAddress)).to.equal(half);
    expect(await escrow.creditOf(loanId, signers.lender.address)).to.equal(terms.deposit - half);

    await escrow.connect(signers.lender).withdraw(loanId);
    expect(await escrow.creditOf(loanId, signers.lender.address)).to.equal(0n);
    expect(await escrow.totalEscrowed()).to.equal(half);

    // Once the claimant can receive Ether again it collects the preserved credit.
    await receiver.setRejectEther(false);
    await expect(receiver.attemptWithdraw()).to.changeEtherBalances(
      [receiver, escrow],
      [half, -half],
    );
    expect(await escrow.creditOf(loanId, receiverAddress)).to.equal(0n);
    await expectAccountingInvariant(escrow);
  });

  it("T-105 blocks a reentrant withdrawal from the receiving hook", async () => {
    const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
    const attacker = await (await ethers.getContractFactory("ReentrantBorrower")).deploy(
      await escrow.getAddress(),
    );
    await attacker.waitForDeployment();
    const attackerAddress = await attacker.getAddress();

    const terms = await h.buildTerms({ borrower: attackerAddress, referee: signers.referee });
    const { loanId } = await h.createLoan(escrow, signers.lender, terms);
    await attacker.setLoanId(loanId);
    await escrow.connect(signers.referee).acceptRefereeRole(loanId);
    await attacker.fundLoan({ value: terms.deposit });
    await attacker.reportReturn();
    await escrow.connect(signers.lender).confirmReturn(loanId);

    const before = await escrowBalance(escrow);

    await expect(attacker.attemptWithdraw()).to.changeEtherBalances(
      [attacker, escrow],
      [terms.deposit, -terms.deposit],
    );

    expect(await attacker.reentryAttempts()).to.equal(1n);
    expect(await attacker.reentryReverted()).to.equal(true);
    // Exactly one payout: the escrow lost the deposit once, not twice.
    expect(await escrowBalance(escrow)).to.equal(before - terms.deposit);
    expect(await escrow.totalEscrowed()).to.equal(0n);
  });

  it("T-106 refuses to settle the same loan twice through different paths", async () => {
    const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
    const roles = { lender: signers.lender, borrower: signers.borrower, referee: signers.referee };
    const { loanId, loan } = await h.reportedLoan(escrow, roles);

    await escrow.connect(signers.lender).confirmReturn(loanId);

    await expect(escrow.connect(signers.lender).openDispute(loanId)).to.be.revertedWithCustomError(
      escrow,
      "InvalidLoanState",
    );
    await expect(escrow.connect(signers.referee).ruleDispute(loanId, 5_000)).to.be.revertedWithCustomError(
      escrow,
      "InvalidLoanState",
    );
    await h.time.setNextBlockTimestamp(Number(loan.ruleBy) + 1);
    await expect(escrow.finalizeTimeout(loanId)).to.be.revertedWithCustomError(
      escrow,
      "TimeoutNotAvailable",
    );

    expect(await escrow.creditOf(loanId, signers.borrower.address)).to.equal(h.ONE_ETH);
  });

  it("T-107 keeps balance and tracked escrow equal across a multi-loan scenario", async () => {
    const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
    const roles = { lender: signers.lender, borrower: signers.borrower, referee: signers.referee };
    await expectAccountingInvariant(escrow);

    const confirmed = await h.reportedLoan(escrow, roles);
    await expectAccountingInvariant(escrow);

    await escrow.connect(signers.lender).confirmReturn(confirmed.loanId);
    await expectAccountingInvariant(escrow);

    const disputed = await h.disputedLoan(escrow, roles, { deposit: ethers.parseEther("0.25") });
    await escrow.connect(signers.referee).ruleDispute(disputed.loanId, 4_000);
    await expectAccountingInvariant(escrow);

    const expiringTerms = await h.buildTerms({
      borrower: signers.borrower,
      referee: signers.referee,
    });
    const expiring = await h.createLoan(escrow, signers.lender, expiringTerms);
    await h.time.setNextBlockTimestamp(expiring.loan.fundBy);
    await escrow.finalizeTimeout(expiring.loanId);
    await expectAccountingInvariant(escrow);

    const loanIds = [confirmed.loanId, disputed.loanId, expiring.loanId];
    const accounts = [signers.lender.address, signers.borrower.address];
    const expectedCredits = h.ONE_ETH + ethers.parseEther("0.25");
    expect(await outstandingCredits(escrow, loanIds, accounts)).to.equal(expectedCredits);
    expect(await escrowBalance(escrow)).to.equal(expectedCredits);

    await escrow.connect(signers.borrower).withdraw(confirmed.loanId);
    await expectAccountingInvariant(escrow);
    await escrow.connect(signers.lender).withdraw(disputed.loanId);
    await expectAccountingInvariant(escrow);
    await escrow.connect(signers.borrower).withdraw(disputed.loanId);
    await expectAccountingInvariant(escrow);

    expect(await escrow.totalEscrowed()).to.equal(0n);
    expect(await escrowBalance(escrow)).to.equal(0n);
  });

  it("T-108 keeps payouts correct when Ether is force-sent into the contract", async () => {
    const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
    const roles = { lender: signers.lender, borrower: signers.borrower, referee: signers.referee };
    const { loanId, terms } = await h.reportedLoan(escrow, roles);
    await escrow.connect(signers.lender).confirmReturn(loanId);

    const forced = await (await ethers.getContractFactory("ForcedEtherSender")).deploy({
      value: ethers.parseEther("1"),
    });
    await forced.waitForDeployment();
    await forced.forceSend(await escrow.getAddress());

    // The forced send breaks the balance/total equality, but not the ledger:
    // payouts are driven by per-loan credits, never by address(this).balance.
    expect(await escrowBalance(escrow)).to.equal(terms.deposit + ethers.parseEther("1"));
    expect(await escrow.totalEscrowed()).to.equal(terms.deposit);

    await expect(escrow.connect(signers.borrower).withdraw(loanId)).to.changeEtherBalances(
      [signers.borrower, escrow],
      [terms.deposit, -terms.deposit],
    );
    expect(await escrow.totalEscrowed()).to.equal(0n);
    expect(await escrowBalance(escrow)).to.equal(ethers.parseEther("1"));
    await expect(escrow.connect(signers.borrower).withdraw(loanId)).to.be.revertedWithCustomError(
      escrow,
      "NothingToWithdraw",
    );
  });

  it("T-109 rejects plain Ether transfers directly to the contract", async () => {
    const { escrow, outsider } = await loadFixture(h.deployEscrowFixture);
    const escrowAddress = await escrow.getAddress();

    await expect(
      outsider.sendTransaction({ to: escrowAddress, value: ethers.parseEther("0.1") }),
    ).to.be.reverted;

    expect(await escrowBalance(escrow)).to.equal(0n);
    expect(await escrow.totalEscrowed()).to.equal(0n);
  });

  it("T-110 isolates role authorization across concurrent loans with swapped participants", async () => {
    const { escrow, lender, borrower, referee, other } = await loadFixture(h.deployEscrowFixture);

    // Loan 1: lender=lender, borrower=borrower, referee=referee
    const loan1 = await h.reportedLoan(escrow, { lender, borrower, referee });

    // Loan 2: roles swapped — borrower acts as lender, lender acts as borrower, other acts as referee
    const loan2Terms = await h.buildTerms({ borrower: lender, referee: other });
    const loan2 = await h.createLoan(escrow, borrower, loan2Terms);

    // Referee of Loan 1 has no authority over Loan 2
    await expect(escrow.connect(referee).acceptRefereeRole(loan2.loanId))
      .to.be.revertedWithCustomError(escrow, "UnauthorizedCaller")
      .withArgs(referee.address);

    await escrow.connect(other).acceptRefereeRole(loan2.loanId);

    // Borrower of Loan 1 cannot fund Loan 2 (where they are the lender)
    await expect(escrow.connect(borrower).fundLoan(loan2.loanId, { value: loan2Terms.deposit }))
      .to.be.revertedWithCustomError(escrow, "UnauthorizedCaller")
      .withArgs(borrower.address);

    await escrow.connect(lender).fundLoan(loan2.loanId, { value: loan2Terms.deposit });

    // Borrower of Loan 1 cannot report return on Loan 2
    await expect(escrow.connect(borrower).reportReturn(loan2.loanId))
      .to.be.revertedWithCustomError(escrow, "UnauthorizedCaller")
      .withArgs(borrower.address);

    await escrow.connect(lender).reportReturn(loan2.loanId);

    // Lender of Loan 1 cannot confirm or dispute Loan 2 (where they are the borrower)
    await expect(escrow.connect(lender).confirmReturn(loan2.loanId))
      .to.be.revertedWithCustomError(escrow, "UnauthorizedCaller")
      .withArgs(lender.address);
    await expect(escrow.connect(lender).openDispute(loan2.loanId))
      .to.be.revertedWithCustomError(escrow, "UnauthorizedCaller")
      .withArgs(lender.address);

    await escrow.connect(borrower).openDispute(loan2.loanId);

    // Referee of Loan 1 cannot rule on Loan 2
    await expect(escrow.connect(referee).ruleDispute(loan2.loanId, 5_000))
      .to.be.revertedWithCustomError(escrow, "UnauthorizedCaller")
      .withArgs(referee.address);

    // Loan 1 remains unaffected and still settles normally
    await expect(escrow.connect(lender).confirmReturn(loan1.loanId)).to.emit(escrow, "ReturnConfirmed");
    expect(await escrow.statusOf(loan1.loanId)).to.equal(h.Status.Settled);
    expect(await escrow.statusOf(loan2.loanId)).to.equal(h.Status.Disputed);
  });

  it("T-111 handles 1 wei split cleanly and preserves per-loan credit + withdrawn == deposit", async () => {
    const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
    const roles = { lender, borrower, referee };

    // 1 wei at 5000 bps -> floor(1 * 5000 / 10000) = 0 for borrower, 1 wei remainder for lender
    const tiny = await h.disputedLoan(escrow, roles, { deposit: 1n });
    const ruleTx = escrow.connect(referee).ruleDispute(tiny.loanId, 5_000);

    await expect(ruleTx)
      .to.emit(escrow, "DisputeResolved")
      .withArgs(tiny.loanId, referee.address, 5_000, 0n, 1n);
    // Only the non-zero lender credit emits CreditIssued
    await expect(ruleTx)
      .to.emit(escrow, "CreditIssued")
      .withArgs(tiny.loanId, lender.address, 1n);

    expect(await escrow.creditOf(tiny.loanId, borrower.address)).to.equal(0n);
    expect(await escrow.creditOf(tiny.loanId, lender.address)).to.equal(1n);

    // Per-loan accounting invariant: outstanding credits + withdrawn == original deposit
    let withdrawn = 0n;
    const sumCredits = async (id) =>
      (await escrow.creditOf(id, borrower.address)) + (await escrow.creditOf(id, lender.address));

    expect((await sumCredits(tiny.loanId)) + withdrawn).to.equal(1n);
    await escrow.connect(lender).withdraw(tiny.loanId);
    withdrawn += 1n;
    expect((await sumCredits(tiny.loanId)) + withdrawn).to.equal(1n);
    expect(await escrow.totalEscrowed()).to.equal(0n);
    await expectAccountingInvariant(escrow);
  });
});
