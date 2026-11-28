const { expect } = require("chai");
const { ethers } = require("hardhat");
const { loadFixture } = require("@nomicfoundation/hardhat-network-helpers");
const h = require("./helpers");

/**
 * One entry per cutoff. Each entry knows how to put a loan in the state that
 * the cutoff governs, and which participant action must happen before it.
 */
const CUTOFFS = {
  fundBy: {
    phase: "funding",
    id: "T-50",
    reaches: async (escrow, roles) => {
      const terms = await h.buildTerms({ borrower: roles.borrower, referee: roles.referee });
      const { loanId, loan } = await h.createLoan(escrow, roles.lender, terms);
      await escrow.connect(roles.referee).acceptRefereeRole(loanId);
      return { loanId, loan, terms };
    },
    act: (escrow, roles, ctx) =>
      escrow.connect(roles.borrower).fundLoan(ctx.loanId, { value: ctx.terms.deposit }),
    timeoutStatus: h.Status.Expired,
    timeoutBorrowerCredit: 0n,
    timeoutLenderCredit: 0n,
  },
  reportBy: {
    phase: "return reporting",
    id: "T-60",
    reaches: (escrow, roles) => h.fundedLoan(escrow, roles),
    act: (escrow, roles, ctx) => escrow.connect(roles.borrower).reportReturn(ctx.loanId),
    timeoutStatus: h.Status.Settled,
    timeoutBorrowerCredit: 0n,
    timeoutLenderCredit: h.ONE_ETH,
  },
  challengeBy: {
    phase: "return confirmation",
    id: "T-70",
    reaches: (escrow, roles) => h.reportedLoan(escrow, roles),
    act: (escrow, roles, ctx) => escrow.connect(roles.lender).confirmReturn(ctx.loanId),
    timeoutStatus: h.Status.Settled,
    timeoutBorrowerCredit: h.ONE_ETH,
    timeoutLenderCredit: 0n,
  },
  ruleBy: {
    phase: "referee ruling",
    id: "T-80",
    reaches: (escrow, roles) => h.disputedLoan(escrow, roles),
    act: (escrow, roles, ctx) => escrow.connect(roles.referee).ruleDispute(ctx.loanId, 7_500),
    timeoutStatus: h.Status.Settled,
    // default fallbackBps in the fixture is 6000
    timeoutBorrowerCredit: (h.ONE_ETH * 6_000n) / h.BPS_DENOMINATOR,
    timeoutLenderCredit: h.ONE_ETH - (h.ONE_ETH * 6_000n) / h.BPS_DENOMINATOR,
  },
};

const rolesOf = ({ lender, borrower, referee }) => ({ lender, borrower, referee });

describe("EquipmentDepositEscrow — deadline boundaries and timeout rules", function () {
  for (const [cutoff, spec] of Object.entries(CUTOFFS)) {
    describe(`${spec.phase} (${cutoff})`, function () {
      it(`${spec.id}-a permits the action one second before the cutoff`, async () => {
        const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
        const roles = rolesOf(signers);
        const ctx = await spec.reaches(escrow, roles);

        await h.time.setNextBlockTimestamp(Number(ctx.loan[cutoff]) - 1);
        await expect(spec.act(escrow, roles, ctx)).to.not.be.reverted;
      });

      it(`${spec.id}-b rejects the action exactly at the cutoff`, async () => {
        const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
        const roles = rolesOf(signers);
        const ctx = await spec.reaches(escrow, roles);

        await h.time.setNextBlockTimestamp(ctx.loan[cutoff]);
        await expect(spec.act(escrow, roles, ctx))
          .to.be.revertedWithCustomError(escrow, "DeadlinePassed")
          .withArgs(ctx.loanId);
      });

      it(`${spec.id}-c rejects the action one second after the cutoff`, async () => {
        const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
        const roles = rolesOf(signers);
        const ctx = await spec.reaches(escrow, roles);

        await h.time.setNextBlockTimestamp(Number(ctx.loan[cutoff]) + 1);
        await expect(spec.act(escrow, roles, ctx)).to.be.revertedWithCustomError(
          escrow,
          "DeadlinePassed",
        );
      });

      it(`${spec.id}-d refuses the timeout one second before the cutoff`, async () => {
        const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
        const roles = rolesOf(signers);
        const ctx = await spec.reaches(escrow, roles);

        await h.time.setNextBlockTimestamp(Number(ctx.loan[cutoff]) - 1);
        await expect(escrow.connect(signers.outsider).finalizeTimeout(ctx.loanId))
          .to.be.revertedWithCustomError(escrow, "TimeoutNotAvailable")
          .withArgs(ctx.loanId);
      });

      it(`${spec.id}-e lets any account settle exactly at the cutoff`, async () => {
        const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
        const roles = rolesOf(signers);
        const ctx = await spec.reaches(escrow, roles);

        await h.time.setNextBlockTimestamp(ctx.loan[cutoff]);
        await expect(escrow.connect(signers.outsider).finalizeTimeout(ctx.loanId)).to.not.be
          .reverted;

        expect(await escrow.statusOf(ctx.loanId)).to.equal(spec.timeoutStatus);
        expect(await escrow.creditOf(ctx.loanId, signers.borrower.address)).to.equal(
          spec.timeoutBorrowerCredit,
        );
        expect(await escrow.creditOf(ctx.loanId, signers.lender.address)).to.equal(
          spec.timeoutLenderCredit,
        );
      });

      it(`${spec.id}-f lets any account settle after the cutoff and blocks a second settlement`, async () => {
        const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
        const roles = rolesOf(signers);
        const ctx = await spec.reaches(escrow, roles);

        await h.time.setNextBlockTimestamp(Number(ctx.loan[cutoff]) + 1);
        await expect(escrow.connect(signers.outsider).finalizeTimeout(ctx.loanId)).to.not.be
          .reverted;
        await expect(escrow.connect(signers.other).finalizeTimeout(ctx.loanId))
          .to.be.revertedWithCustomError(escrow, "TimeoutNotAvailable")
          .withArgs(ctx.loanId);
      });
    });
  }

  describe("timeout settlement details", function () {
    it("T-90 expires an unfunded offer with zero credit and no Ether moved", async () => {
      const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
      const terms = await h.buildTerms({ borrower: signers.borrower, referee: signers.referee });
      const { loanId, loan } = await h.createLoan(escrow, signers.lender, terms);

      await h.time.increaseTo(loan.fundBy);
      const tx = escrow.connect(signers.outsider).finalizeTimeout(loanId);

      await expect(tx).to.emit(escrow, "LoanExpired").withArgs(loanId, signers.outsider.address);
      await expect(tx).to.not.emit(escrow, "CreditIssued");

      expect(await escrow.statusOf(loanId)).to.equal(h.Status.Expired);
      expect(await escrow.creditOf(loanId, signers.lender.address)).to.equal(0n);
      expect(await escrow.creditOf(loanId, signers.borrower.address)).to.equal(0n);
      expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(0n);
    });

    it("T-91 credits the lender when the return is never reported", async () => {
      const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
      const roles = rolesOf(signers);
      const { loanId, loan, terms } = await h.fundedLoan(escrow, roles);

      await h.time.increaseTo(loan.reportBy);
      const tx = escrow.connect(signers.outsider).finalizeTimeout(loanId);

      await expect(tx)
        .to.emit(escrow, "TimeoutSettled")
        .withArgs(loanId, h.Status.Funded, signers.outsider.address, 0n, terms.deposit);
      expect(await escrow.creditOf(loanId, signers.lender.address)).to.equal(terms.deposit);
    });

    it("T-92 refunds the borrower when the lender stays silent", async () => {
      const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
      const roles = rolesOf(signers);
      const { loanId, loan, terms } = await h.reportedLoan(escrow, roles);

      await h.time.increaseTo(loan.challengeBy);
      await expect(escrow.connect(signers.outsider).finalizeTimeout(loanId))
        .to.emit(escrow, "TimeoutSettled")
        .withArgs(loanId, h.Status.ReturnReported, signers.outsider.address, terms.deposit, 0n);
      expect(await escrow.creditOf(loanId, signers.borrower.address)).to.equal(terms.deposit);
    });

    it("T-93 applies the fallback split when the referee misses the ruling deadline", async () => {
      const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
      const roles = rolesOf(signers);
      const { loanId, loan, terms } = await h.disputedLoan(escrow, roles, { fallbackBps: 2_500 });

      const expectedBorrower = (terms.deposit * 2_500n) / h.BPS_DENOMINATOR;
      const expectedLender = terms.deposit - expectedBorrower;

      await h.time.increaseTo(loan.ruleBy);
      await expect(escrow.connect(signers.outsider).finalizeTimeout(loanId))
        .to.emit(escrow, "TimeoutSettled")
        .withArgs(
          loanId,
          h.Status.Disputed,
          signers.outsider.address,
          expectedBorrower,
          expectedLender,
        );
      expect(await escrow.creditOf(loanId, signers.borrower.address)).to.equal(expectedBorrower);
      expect(await escrow.creditOf(loanId, signers.lender.address)).to.equal(expectedLender);
    });

    it("T-94 rejects a timeout on a settled loan and on an expired loan", async () => {
      const { escrow, ...signers } = await loadFixture(h.deployEscrowFixture);
      const roles = rolesOf(signers);

      const settled = await h.reportedLoan(escrow, roles);
      await escrow.connect(signers.lender).confirmReturn(settled.loanId);
      await h.time.increaseTo(Number(settled.loan.ruleBy) + 1);
      await expect(escrow.finalizeTimeout(settled.loanId)).to.be.revertedWithCustomError(
        escrow,
        "TimeoutNotAvailable",
      );

      const expiring = await h.buildTerms({ borrower: signers.borrower, referee: signers.referee });
      const { loanId } = await h.createLoan(escrow, signers.lender, expiring);
      const expiringLoan = await escrow.getLoan(loanId);
      await h.time.increaseTo(expiringLoan.fundBy);
      await escrow.finalizeTimeout(loanId);
      await expect(escrow.finalizeTimeout(loanId)).to.be.revertedWithCustomError(
        escrow,
        "TimeoutNotAvailable",
      );
      expect(await escrow.statusOf(loanId)).to.equal(h.Status.Expired);
    });

    it("T-95 rejects a timeout for an unknown loan", async () => {
      const { escrow } = await loadFixture(h.deployEscrowFixture);
      await expect(escrow.finalizeTimeout(99n))
        .to.be.revertedWithCustomError(escrow, "UnknownLoan")
        .withArgs(99n);
    });
  });
});
