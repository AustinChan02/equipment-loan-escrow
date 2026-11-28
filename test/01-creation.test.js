const { expect } = require("chai");
const { ethers } = require("hardhat");
const { loadFixture } = require("@nomicfoundation/hardhat-network-helpers");
const h = require("./helpers");

const offerArgs = (t) => [
  t.itemId,
  t.borrower,
  t.referee,
  t.deposit,
  t.fundBy,
  t.reportBy,
  t.challengeBy,
  t.ruleBy,
  t.fallbackBps,
];

describe("EquipmentDepositEscrow — deployment and offer creation", function () {
  it("T-01 deploys with an empty ledger and the documented constants", async () => {
    const { escrow } = await loadFixture(h.deployEscrowFixture);

    expect(await escrow.nextLoanId()).to.equal(1n);
    expect(await escrow.totalEscrowed()).to.equal(0n);
    expect(await escrow.BPS_DENOMINATOR()).to.equal(10_000n);
    expect(await escrow.MIN_PHASE_INTERVAL()).to.equal(3_600n);
    expect(await ethers.provider.getBalance(await escrow.getAddress())).to.equal(0n);
  });

  it("T-02 stores every term of the offer and emits LoanCreated", async () => {
    const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
    const terms = await h.buildTerms({ borrower, referee });

    const tx = escrow.connect(lender).createOffer(...offerArgs(terms));

    await expect(tx)
      .to.emit(escrow, "LoanCreated")
      .withArgs(
        1n,
        lender.address,
        borrower.address,
        referee.address,
        terms.itemId,
        terms.deposit,
        terms.fundBy,
        terms.reportBy,
        terms.challengeBy,
        terms.ruleBy,
        terms.fallbackBps,
      );

    const loan = await escrow.getLoan(1n);
    expect(loan.lender).to.equal(lender.address);
    expect(loan.borrower).to.equal(borrower.address);
    expect(loan.referee).to.equal(referee.address);
    expect(loan.itemId).to.equal(terms.itemId);
    expect(loan.deposit).to.equal(terms.deposit);
    expect(loan.fundBy).to.equal(terms.fundBy);
    expect(loan.reportBy).to.equal(terms.reportBy);
    expect(loan.challengeBy).to.equal(terms.challengeBy);
    expect(loan.ruleBy).to.equal(terms.ruleBy);
    expect(loan.fallbackBps).to.equal(terms.fallbackBps);
    expect(loan.status).to.equal(h.Status.Offered);
    expect(loan.refereeAccepted).to.equal(false);

    expect(await escrow.nextLoanId()).to.equal(2n);
    expect(await escrow.statusOf(1n)).to.equal(h.Status.Offered);
  });

  it("T-03 assigns sequential ids across concurrent offers", async () => {
    const { escrow, lender, borrower, referee, other } = await loadFixture(h.deployEscrowFixture);

    const first = await h.buildTerms({ borrower, referee });
    const second = await h.buildTerms({ borrower: borrower.address, referee: other.address });

    await escrow.connect(lender).createOffer(...offerArgs(first));
    await escrow.connect(lender).createOffer(...offerArgs(second));

    expect(await escrow.nextLoanId()).to.equal(3n);
    expect((await escrow.getLoan(1n)).referee).to.equal(referee.address);
    expect((await escrow.getLoan(2n)).referee).to.equal(other.address);
    expect(await escrow.statusOf(1n)).to.equal(h.Status.Offered);
    expect(await escrow.statusOf(2n)).to.equal(h.Status.Offered);
  });

  it("T-04 rejects a zero equipment identifier", async () => {
    const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
    const terms = await h.buildTerms({ borrower, referee, itemId: ethers.ZeroHash });

    await expect(escrow.connect(lender).createOffer(...offerArgs(terms))).to.be.revertedWithCustomError(
      escrow,
      "InvalidItemId",
    );
  });

  it("T-05 rejects zero participants", async () => {
    const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
    const zeroBorrower = await h.buildTerms({ borrower: ethers.ZeroAddress, referee });
    const zeroReferee = await h.buildTerms({ borrower, referee: ethers.ZeroAddress });

    await expect(
      escrow.connect(lender).createOffer(...offerArgs(zeroBorrower)),
    ).to.be.revertedWithCustomError(escrow, "ZeroAddress");
    await expect(
      escrow.connect(lender).createOffer(...offerArgs(zeroReferee)),
    ).to.be.revertedWithCustomError(escrow, "ZeroAddress");
  });

  it("T-06 rejects overlapping participants", async () => {
    const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
    const selfLend = await h.buildTerms({ borrower: lender.address, referee });
    const selfReferee = await h.buildTerms({ borrower, referee: lender.address });
    const sameCounterparty = await h.buildTerms({ borrower, referee: borrower.address });

    await expect(escrow.connect(lender).createOffer(...offerArgs(selfLend))).to.be.revertedWithCustomError(
      escrow,
      "AddressesNotDistinct",
    );
    await expect(
      escrow.connect(lender).createOffer(...offerArgs(selfReferee)),
    ).to.be.revertedWithCustomError(escrow, "AddressesNotDistinct");
    await expect(
      escrow.connect(lender).createOffer(...offerArgs(sameCounterparty)),
    ).to.be.revertedWithCustomError(escrow, "AddressesNotDistinct");
  });

  it("T-07 rejects a zero deposit", async () => {
    const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
    const terms = await h.buildTerms({ borrower, referee, deposit: 0n });

    await expect(escrow.connect(lender).createOffer(...offerArgs(terms))).to.be.revertedWithCustomError(
      escrow,
      "InvalidDeposit",
    );
  });

  it("T-08 rejects a fallback share above 100%", async () => {
    const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
    const terms = await h.buildTerms({ borrower, referee, fallbackBps: 10_001 });

    await expect(escrow.connect(lender).createOffer(...offerArgs(terms)))
      .to.be.revertedWithCustomError(escrow, "InvalidShare")
      .withArgs(10_001);
  });

  it("T-09 accepts a 0% and a 100% fallback share", async () => {
    const { escrow, lender, borrower, referee, other } = await loadFixture(h.deployEscrowFixture);

    const zero = await h.buildTerms({ borrower, referee, fallbackBps: 0 });
    const full = await h.buildTerms({ borrower: borrower.address, referee: other.address, fallbackBps: 10_000 });

    await escrow.connect(lender).createOffer(...offerArgs(zero));
    await escrow.connect(lender).createOffer(...offerArgs(full));

    expect((await escrow.getLoan(1n)).fallbackBps).to.equal(0);
    expect((await escrow.getLoan(2n)).fallbackBps).to.equal(10_000);
  });

  it("T-10 rejects a funding deadline that is not in the future", async () => {
    const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
    const now = await h.time.latest();
    const terms = await h.buildTerms({ borrower, referee });
    terms.fundBy = now; // strictly-before rule means "now" is already too late

    await expect(escrow.connect(lender).createOffer(...offerArgs(terms))).to.be.revertedWithCustomError(
      escrow,
      "FundingDeadlineInPast",
    );
  });

  it("T-11 rejects out-of-order or equal deadlines", async () => {
    const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
    const base = await h.buildTerms({ borrower, referee });

    const equal = { ...base, reportBy: base.fundBy };
    const unordered = { ...base, challengeBy: base.reportBy + h.DAY, ruleBy: base.reportBy };

    await expect(escrow.connect(lender).createOffer(...offerArgs(equal))).to.be.revertedWithCustomError(
      escrow,
      "InvalidDeadlineOrder",
    );
    await expect(escrow.connect(lender).createOffer(...offerArgs(unordered))).to.be.revertedWithCustomError(
      escrow,
      "InvalidDeadlineOrder",
    );
  });

  it("T-12 rejects a window narrower than MIN_PHASE_INTERVAL", async () => {
    const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
    const base = await h.buildTerms({ borrower, referee });

    const shortReport = { ...base, reportBy: base.fundBy + 1_799 };
    const shortChallenge = { ...base, challengeBy: base.reportBy + 1_799 };
    const shortRule = { ...base, ruleBy: base.challengeBy + 1_799 };

    for (const terms of [shortReport, shortChallenge, shortRule]) {
      await expect(
        escrow.connect(lender).createOffer(...offerArgs(terms)),
      ).to.be.revertedWithCustomError(escrow, "PhaseIntervalTooShort");
    }
  });

  it("T-13 accepts a window of exactly MIN_PHASE_INTERVAL", async () => {
    const { escrow, lender, borrower, referee } = await loadFixture(h.deployEscrowFixture);
    const base = await h.buildTerms({ borrower, referee });
    const terms = {
      ...base,
      reportBy: base.fundBy + h.HOUR,
      challengeBy: base.fundBy + 2 * h.HOUR,
      ruleBy: base.fundBy + 3 * h.HOUR,
    };

    await expect(escrow.connect(lender).createOffer(...offerArgs(terms))).to.emit(escrow, "LoanCreated");
    expect(await escrow.nextLoanId()).to.equal(2n);
  });

  it("T-14 reverts for an unknown loan id on every accessor", async () => {
    const { escrow } = await loadFixture(h.deployEscrowFixture);

    await expect(escrow.getLoan(42n)).to.be.revertedWithCustomError(escrow, "UnknownLoan").withArgs(42n);
    await expect(escrow.statusOf(42n)).to.be.revertedWithCustomError(escrow, "UnknownLoan");
    // Accessors that only read a mapping still answer for a non-existent loan id.
    expect(await escrow.creditOf(42n, ethers.ZeroAddress)).to.equal(0n);
  });
});
