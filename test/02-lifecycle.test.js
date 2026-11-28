const { expect } = require("chai");
const { ethers } = require("hardhat");
const { loadFixture } = require("@nomicfoundation/hardhat-network-helpers");
const h = require("./helpers");

describe("EquipmentDepositEscrow — authorized lifecycle", function () {
  describe("referee consent", function () {
    it("T-20 records consent exactly once", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const terms = await h.buildTerms({ borrower, referee });
      const { loanId } = await h.createLoan(escrow, lender, terms);

      await expect(escrow.connect(referee).acceptRefereeRole(loanId))
        .to.emit(escrow, "RefereeAccepted")
        .withArgs(loanId, referee.address);

      const loan = await escrow.getLoan(loanId);
      expect(loan.refereeAccepted).to.equal(true);
      expect(loan.status).to.equal(h.Status.Offered);
    });

    it("T-21 rejects consent from anyone but the appointed referee", async () => {
      const { escrow, lender, borrower, referee, outsider } = await loadFixture(h.deployEscrowFixture);
      const terms = await h.buildTerms({ borrower, referee });
      const { loanId } = await h.createLoan(escrow, lender, terms);

      for (const signer of [lender, borrower, outsider]) {
        await expect(escrow.connect(signer).acceptRefereeRole(loanId))
          .to.be.revertedWithCustomError(escrow, "UnauthorizedCaller")
          .withArgs(signer.address);
      }
    });

    it("T-22 rejects a second consent", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const terms = await h.buildTerms({ borrower, referee });
      const { loanId } = await h.createLoan(escrow, lender, terms);
      await escrow.connect(referee).acceptRefereeRole(loanId);

      await expect(escrow.connect(referee).acceptRefereeRole(loanId)).to.be.revertedWithCustomError(
        escrow,
        "RefereeAlreadyAccepted",
      );
    });

    it("T-23 rejects consent once the loan is funded", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const { loanId } = await h.fundedLoan(escrow, { lender, borrower, referee });

      await expect(escrow.connect(referee).acceptRefereeRole(loanId))
        .to.be.revertedWithCustomError(escrow, "InvalidLoanState")
        .withArgs(loanId, h.Status.Funded);
    });

    it("T-42 rejects consent at or after the funding deadline", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const terms = await h.buildTerms({ borrower, referee });
      const { loanId, loan } = await h.createLoan(escrow, lender, terms);

      await h.time.setNextBlockTimestamp(loan.fundBy);
      await expect(escrow.connect(referee).acceptRefereeRole(loanId))
        .to.be.revertedWithCustomError(escrow, "DeadlinePassed")
        .withArgs(loanId);

      // One second earlier the same call succeeds, so the cutoff is exact.
      const fresh = await h.createLoan(escrow, lender, await h.buildTerms({ borrower, referee }));
      await h.time.setNextBlockTimestamp(Number(fresh.loan.fundBy) - 1);
      await expect(escrow.connect(referee).acceptRefereeRole(fresh.loanId)).to.not.be.reverted;
    });
  });

  describe("funding", function () {
    it("T-24 escrows the exact deposit and moves to Funded", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const terms = await h.buildTerms({ borrower, referee });
      const { loanId } = await h.createLoan(escrow, lender, terms);
      const escrowAddress = await escrow.getAddress();

      await escrow.connect(referee).acceptRefereeRole(loanId);
      const tx = escrow.connect(borrower).fundLoan(loanId, { value: terms.deposit });

      await expect(tx)
        .to.emit(escrow, "LoanFunded")
        .withArgs(loanId, borrower.address, terms.deposit);
      await expect(tx).to.changeEtherBalances([borrower, escrow], [-terms.deposit, terms.deposit]);

      expect(await escrow.statusOf(loanId)).to.equal(h.Status.Funded);
      expect(await escrow.totalEscrowed()).to.equal(terms.deposit);
      expect(await ethers.provider.getBalance(escrowAddress)).to.equal(terms.deposit);
      expect(await escrow.creditOf(loanId, borrower.address)).to.equal(0n);
    });

    it("T-25 rejects funding before the referee consents", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const terms = await h.buildTerms({ borrower, referee });
      const { loanId } = await h.createLoan(escrow, lender, terms);

      await expect(escrow.connect(borrower).fundLoan(loanId, { value: terms.deposit }))
        .to.be.revertedWithCustomError(escrow, "RefereeNotAccepted")
        .withArgs(loanId);
      expect(await escrow.totalEscrowed()).to.equal(0n);
    });

    it("T-26 rejects an underpayment and an overpayment", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const terms = await h.buildTerms({ borrower, referee });
      const { loanId } = await h.createLoan(escrow, lender, terms);
      await escrow.connect(referee).acceptRefereeRole(loanId);

      await expect(escrow.connect(borrower).fundLoan(loanId, { value: terms.deposit - 1n }))
        .to.be.revertedWithCustomError(escrow, "IncorrectDeposit")
        .withArgs(terms.deposit, terms.deposit - 1n);
      await expect(escrow.connect(borrower).fundLoan(loanId, { value: terms.deposit + 1n }))
        .to.be.revertedWithCustomError(escrow, "IncorrectDeposit")
        .withArgs(terms.deposit, terms.deposit + 1n);
      await expect(escrow.connect(borrower).fundLoan(loanId, { value: 0n }))
        .to.be.revertedWithCustomError(escrow, "IncorrectDeposit");

      expect(await escrow.statusOf(loanId)).to.equal(h.Status.Offered);
      expect(await escrow.totalEscrowed()).to.equal(0n);
    });

    it("T-27 rejects funding from anyone but the borrower", async () => {
      const { escrow, lender, borrower, referee, outsider } = await loadFixture(h.deployEscrowFixture);
      const terms = await h.buildTerms({ borrower, referee });
      const { loanId } = await h.createLoan(escrow, lender, terms);
      await escrow.connect(referee).acceptRefereeRole(loanId);

      for (const signer of [lender, referee, outsider]) {
        await expect(escrow.connect(signer).fundLoan(loanId, { value: terms.deposit }))
          .to.be.revertedWithCustomError(escrow, "UnauthorizedCaller")
          .withArgs(signer.address);
      }
    });

    it("T-28 rejects a second funding", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const { loanId, terms } = await h.fundedLoan(escrow, { lender, borrower, referee });

      await expect(escrow.connect(borrower).fundLoan(loanId, { value: terms.deposit }))
        .to.be.revertedWithCustomError(escrow, "InvalidLoanState")
        .withArgs(loanId, h.Status.Funded);
    });
  });

  describe("return reporting and confirmation", function () {
    it("T-29 reports a return and records it once", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const { loanId } = await h.fundedLoan(escrow, { lender, borrower, referee });

      await expect(escrow.connect(borrower).reportReturn(loanId))
        .to.emit(escrow, "ReturnReported")
        .withArgs(loanId, borrower.address);
      expect(await escrow.statusOf(loanId)).to.equal(h.Status.ReturnReported);

      await expect(escrow.connect(borrower).reportReturn(loanId))
        .to.be.revertedWithCustomError(escrow, "InvalidLoanState")
        .withArgs(loanId, h.Status.ReturnReported);
    });

    it("T-30 rejects a return report from anyone but the borrower", async () => {
      const { escrow, lender, borrower, referee, outsider } = await loadFixture(h.deployEscrowFixture);
      const { loanId } = await h.fundedLoan(escrow, { lender, borrower, referee });

      for (const signer of [lender, referee, outsider]) {
        await expect(escrow.connect(signer).reportReturn(loanId)).to.be.revertedWithCustomError(
          escrow,
          "UnauthorizedCaller",
        );
      }
    });

    it("T-31 confirms the return and credits the borrower in full", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const { loanId, terms } = await h.reportedLoan(escrow, { lender, borrower, referee });

      const tx = escrow.connect(lender).confirmReturn(loanId);

      await expect(tx)
        .to.emit(escrow, "ReturnConfirmed")
        .withArgs(loanId, lender.address, terms.deposit);
      await expect(tx)
        .to.emit(escrow, "LoanSettled")
        .withArgs(loanId, h.Status.ReturnReported, terms.deposit, 0n);
      await expect(tx)
        .to.emit(escrow, "CreditIssued")
        .withArgs(loanId, borrower.address, terms.deposit);

      expect(await escrow.statusOf(loanId)).to.equal(h.Status.Settled);
      expect(await escrow.creditOf(loanId, borrower.address)).to.equal(terms.deposit);
      expect(await escrow.creditOf(loanId, lender.address)).to.equal(0n);
      // Settlement only assigns credits; it never pushes Ether.
      expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(terms.deposit);
    });

    it("T-32 rejects confirmation from anyone but the lender", async () => {
      const { escrow, lender, borrower, referee, outsider } = await loadFixture(h.deployEscrowFixture);
      const { loanId } = await h.reportedLoan(escrow, { lender, borrower, referee });

      for (const signer of [borrower, referee, outsider]) {
        await expect(escrow.connect(signer).confirmReturn(loanId)).to.be.revertedWithCustomError(
          escrow,
          "UnauthorizedCaller",
        );
      }
    });

    it("T-33 rejects confirmation of a loan that was never funded", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const terms = await h.buildTerms({ borrower, referee });
      const { loanId } = await h.createLoan(escrow, lender, terms);

      await expect(escrow.connect(lender).confirmReturn(loanId))
        .to.be.revertedWithCustomError(escrow, "InvalidLoanState")
        .withArgs(loanId, h.Status.Offered);
    });
  });

  describe("disputes and rulings", function () {
    it("T-34 opens a dispute once the return is reported", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const { loanId } = await h.reportedLoan(escrow, { lender, borrower, referee });

      await expect(escrow.connect(lender).openDispute(loanId))
        .to.emit(escrow, "DisputeOpened")
        .withArgs(loanId, lender.address);
      expect(await escrow.statusOf(loanId)).to.equal(h.Status.Disputed);

      await expect(escrow.connect(lender).openDispute(loanId))
        .to.be.revertedWithCustomError(escrow, "InvalidLoanState")
        .withArgs(loanId, h.Status.Disputed);
    });

    it("T-35 rejects a dispute from anyone but the lender", async () => {
      const { escrow, lender, borrower, referee, outsider } = await loadFixture(h.deployEscrowFixture);
      const { loanId } = await h.reportedLoan(escrow, { lender, borrower, referee });

      for (const signer of [borrower, referee, outsider]) {
        await expect(escrow.connect(signer).openDispute(loanId)).to.be.revertedWithCustomError(
          escrow,
          "UnauthorizedCaller",
        );
      }
    });

    it("T-36 rejects a dispute before the return is reported", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const { loanId } = await h.fundedLoan(escrow, { lender, borrower, referee });

      await expect(escrow.connect(lender).openDispute(loanId))
        .to.be.revertedWithCustomError(escrow, "InvalidLoanState")
        .withArgs(loanId, h.Status.Funded);
    });

    it("T-43 rejects a dispute at or after the challenge deadline", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const { loanId, loan } = await h.reportedLoan(escrow, { lender, borrower, referee });

      await h.time.setNextBlockTimestamp(loan.challengeBy);
      await expect(escrow.connect(lender).openDispute(loanId))
        .to.be.revertedWithCustomError(escrow, "DeadlinePassed")
        .withArgs(loanId);
      expect(await escrow.statusOf(loanId)).to.equal(h.Status.ReturnReported);
    });

    it("T-37 splits a disputed deposit 60/40 and credits both parties", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const { loanId, terms } = await h.disputedLoan(escrow, { lender, borrower, referee });

      const borrowerShare = 6_000;
      const expectedBorrower = (terms.deposit * BigInt(borrowerShare)) / 10_000n;
      const expectedLender = terms.deposit - expectedBorrower;

      const tx = escrow.connect(referee).ruleDispute(loanId, borrowerShare);

      await expect(tx)
        .to.emit(escrow, "DisputeResolved")
        .withArgs(loanId, referee.address, borrowerShare, expectedBorrower, expectedLender);
      await expect(tx)
        .to.emit(escrow, "LoanSettled")
        .withArgs(loanId, h.Status.Disputed, expectedBorrower, expectedLender);

      expect(await escrow.statusOf(loanId)).to.equal(h.Status.Settled);
      expect(await escrow.creditOf(loanId, borrower.address)).to.equal(expectedBorrower);
      expect(await escrow.creditOf(loanId, lender.address)).to.equal(expectedLender);
      expect(expectedBorrower + expectedLender).to.equal(terms.deposit);
    });

    it("T-38 supports the 0% and 100% edge splits", async () => {
      const { escrow, lender, borrower, referee, other } = await loadFixture(h.deployEscrowFixture);

      const allToLender = await h.disputedLoan(escrow, { lender, borrower, referee });
      await escrow.connect(referee).ruleDispute(allToLender.loanId, 0);
      expect(await escrow.creditOf(allToLender.loanId, lender.address)).to.equal(allToLender.terms.deposit);
      expect(await escrow.creditOf(allToLender.loanId, borrower.address)).to.equal(0n);

      const allToBorrower = await h.disputedLoan(
        escrow,
        { lender, borrower, referee: other },
        { offset: 2 * h.HOUR },
      );
      await escrow.connect(other).ruleDispute(allToBorrower.loanId, 10_000);
      expect(await escrow.creditOf(allToBorrower.loanId, borrower.address)).to.equal(
        allToBorrower.terms.deposit,
      );
      expect(await escrow.creditOf(allToBorrower.loanId, lender.address)).to.equal(0n);
    });

    it("T-39 rounds the borrower share down and leaves no dust", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const deposit = 999n; // 999 * 3333 / 10000 = 332.9667 -> 332
      const { loanId } = await h.disputedLoan(escrow, { lender, borrower, referee }, { deposit });

      await escrow.connect(referee).ruleDispute(loanId, 3_333);

      const borrowerCredit = await escrow.creditOf(loanId, borrower.address);
      const lenderCredit = await escrow.creditOf(loanId, lender.address);
      expect(borrowerCredit).to.equal(332n);
      expect(lenderCredit).to.equal(667n);
      expect(borrowerCredit + lenderCredit).to.equal(deposit);
    });

    it("T-40 rejects an out-of-range share and unauthorized rulers", async () => {
      const { escrow, lender, borrower, referee, outsider } = await loadFixture(h.deployEscrowFixture);
      const { loanId } = await h.disputedLoan(escrow, { lender, borrower, referee });

      await expect(escrow.connect(referee).ruleDispute(loanId, 10_001))
        .to.be.revertedWithCustomError(escrow, "InvalidShare")
        .withArgs(10_001);
      for (const signer of [lender, borrower, outsider]) {
        await expect(escrow.connect(signer).ruleDispute(loanId, 5_000))
          .to.be.revertedWithCustomError(escrow, "UnauthorizedCaller")
          .withArgs(signer.address);
      }
      expect(await escrow.statusOf(loanId)).to.equal(h.Status.Disputed);
    });

    it("T-41 rejects a ruling on a loan that is not disputed", async () => {
      const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
      const { loanId } = await h.reportedLoan(escrow, { lender, borrower, referee });

      await expect(escrow.connect(referee).ruleDispute(loanId, 5_000))
        .to.be.revertedWithCustomError(escrow, "InvalidLoanState")
        .withArgs(loanId, h.Status.ReturnReported);
    });
  });
});
