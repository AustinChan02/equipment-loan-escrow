// SPDX-License-Identifier: MIT
pragma solidity 0.8.35;

import {PullPaymentVault} from "./base/PullPaymentVault.sol";
import {EscrowMath} from "./libraries/EscrowMath.sol";

/**
 * @title  EquipmentDepositEscrow
 * @author CHEN, Jieming (21323716) — CSIT5760 individual project
 *
 * @notice A multi-loan escrow for refundable equipment deposits between two
 *         student societies. One deployment holds any number of independent
 *         loans. For every loan the lender posts the terms, a mutually agreed
 *         referee consents to arbitrate, and the borrower deposits the exact
 *         amount before the funding deadline.
 *
 *         Every phase has an explicit cutoff. Actors may call the phase
 *         function strictly before its cutoff; at or after the cutoff *any*
 *         account may call {finalizeTimeout}, which applies a rule fixed at
 *         offer creation. That asymmetry is what makes settlement reachable
 *         even when one party stops responding.
 *
 *         Settlement never pushes Ether. Each settlement only *credits* the
 *         recipients via {PullPaymentVault}, and each recipient later pulls
 *         its own credit through {withdraw}.
 *
 * @dev    Modular architecture (single deployed contract):
 *         - {IEquipmentDepositEscrow} : public types, events, errors, ABI
 *         - {EscrowMath}              : pure internal validation & split math
 *         - {PullPaymentVault}        : ETH custody, accounting & pull payouts
 *         - {EquipmentDepositEscrow}  : per-loan lifecycle state machine
 */
contract EquipmentDepositEscrow is PullPaymentVault {
    /* ------------------------------------------------------------------ */
    /*                             Constants                              */
    /* ------------------------------------------------------------------ */

    /// @notice Denominator for the borrower-share basis points (100.00 %).
    uint16 public constant BPS_DENOMINATOR = EscrowMath.BPS_DENOMINATOR;

    /// @notice Smallest gap allowed between two consecutive phase deadlines.
    uint40 public constant MIN_PHASE_INTERVAL = EscrowMath.MIN_PHASE_INTERVAL;

    /* ------------------------------------------------------------------ */
    /*                              Storage                               */
    /* ------------------------------------------------------------------ */

    /// @notice Id that the next {createOffer} call will receive. Ids start at 1.
    uint256 public override nextLoanId = 1;

    /// @dev loanId => loan record.
    mapping(uint256 loanId => Loan) private _loans;

    /* ------------------------------------------------------------------ */
    /*                        Phase 1 — publish terms                     */
    /* ------------------------------------------------------------------ */

    /**
     * @notice Publish a new loan offer. `msg.sender` becomes the lender.
     * @param itemId      Non-zero synthetic identifier of the equipment.
     * @param borrower    The borrowing society's wallet; must differ from the lender and referee.
     * @param referee     The neutral wallet that must consent before funding.
     * @param deposit     Exact wei the borrower must escrow.
     * @param fundBy      Instant by which funding must happen.
     * @param reportBy    Instant by which the borrower must report the return.
     * @param challengeBy Instant by which the lender must confirm or dispute the reported return.
     * @param ruleBy      Instant by which the referee must rule on an open dispute.
     * @param fallbackBps Borrower share used if the ruling deadline passes, in basis points.
     * @return loanId     Sequential id of the created loan.
     */
    function createOffer(
        bytes32 itemId,
        address borrower,
        address referee,
        uint96 deposit,
        uint40 fundBy,
        uint40 reportBy,
        uint40 challengeBy,
        uint40 ruleBy,
        uint16 fallbackBps
    ) external override returns (uint256 loanId) {
        EscrowMath.validateOfferTerms(
            itemId,
            msg.sender,
            borrower,
            referee,
            deposit,
            fundBy,
            reportBy,
            challengeBy,
            ruleBy,
            fallbackBps,
            block.timestamp
        );

        loanId = nextLoanId++;
        _loans[loanId] = Loan({
            lender: msg.sender,
            deposit: deposit,
            borrower: borrower,
            fundBy: fundBy,
            reportBy: reportBy,
            status: Status.Offered,
            refereeAccepted: false,
            referee: referee,
            challengeBy: challengeBy,
            ruleBy: ruleBy,
            fallbackBps: fallbackBps,
            itemId: itemId
        });

        emit LoanCreated(
            loanId,
            msg.sender,
            borrower,
            referee,
            itemId,
            deposit,
            fundBy,
            reportBy,
            challengeBy,
            ruleBy,
            fallbackBps
        );
    }

    /**
     * @notice Referee consent. Must happen before `fundBy`, otherwise the offer
     *         can no longer become fundable and will expire instead.
     * @dev    Consent is a distinct on-chain step so the borrower cannot lock
     *         a deposit into a loan that has no one to arbitrate it later.
     */
    function acceptRefereeRole(uint256 loanId) external override {
        Loan storage loan = _loan(loanId);
        if (msg.sender != loan.referee) revert UnauthorizedCaller(msg.sender);
        _requireStatus(loanId, loan, Status.Offered);
        if (loan.refereeAccepted) revert RefereeAlreadyAccepted(loanId);
        if (block.timestamp >= loan.fundBy) revert DeadlinePassed(loanId);

        loan.refereeAccepted = true;
        emit RefereeAccepted(loanId, msg.sender);
    }

    /**
     * @notice Borrower escrows the exact deposit. Only possible after the
     *         referee consented and strictly before `fundBy`.
     */
    function fundLoan(uint256 loanId) external payable override {
        Loan storage loan = _loan(loanId);
        if (msg.sender != loan.borrower) revert UnauthorizedCaller(msg.sender);
        _requireStatus(loanId, loan, Status.Offered);
        if (!loan.refereeAccepted) revert RefereeNotAccepted(loanId);
        if (block.timestamp >= loan.fundBy) revert DeadlinePassed(loanId);
        if (msg.value != loan.deposit) revert IncorrectDeposit(loan.deposit, msg.value);

        loan.status = Status.Funded;
        _recordDeposit(msg.value);

        emit LoanFunded(loanId, msg.sender, msg.value);
    }

    /* ------------------------------------------------------------------ */
    /*                    Phase 2 — return and reaction                   */
    /* ------------------------------------------------------------------ */

    /// @notice Borrower reports that the equipment came back, before `reportBy`.
    function reportReturn(uint256 loanId) external override {
        Loan storage loan = _loan(loanId);
        if (msg.sender != loan.borrower) revert UnauthorizedCaller(msg.sender);
        _requireStatus(loanId, loan, Status.Funded);
        if (block.timestamp >= loan.reportBy) revert DeadlinePassed(loanId);

        loan.status = Status.ReturnReported;
        emit ReturnReported(loanId, msg.sender);
    }

    /**
     * @notice Lender accepts the return and refunds the deposit in full.
     * @dev    Credits the borrower; the borrower pulls the Ether via {withdraw}.
     */
    function confirmReturn(uint256 loanId) external override {
        Loan storage loan = _loan(loanId);
        if (msg.sender != loan.lender) revert UnauthorizedCaller(msg.sender);
        _requireStatus(loanId, loan, Status.ReturnReported);
        if (block.timestamp >= loan.challengeBy) revert DeadlinePassed(loanId);

        uint256 borrowerCredit = loan.deposit;
        loan.status = Status.Settled;
        _credit(loanId, loan.borrower, borrowerCredit);

        emit ReturnConfirmed(loanId, msg.sender, borrowerCredit);
        emit LoanSettled(loanId, Status.ReturnReported, borrowerCredit, 0);
    }

    /// @notice Lender contests the reported return before `challengeBy`.
    function openDispute(uint256 loanId) external override {
        Loan storage loan = _loan(loanId);
        if (msg.sender != loan.lender) revert UnauthorizedCaller(msg.sender);
        _requireStatus(loanId, loan, Status.ReturnReported);
        if (block.timestamp >= loan.challengeBy) revert DeadlinePassed(loanId);

        loan.status = Status.Disputed;
        emit DisputeOpened(loanId, msg.sender);
    }

    /* ------------------------------------------------------------------ */
    /*                     Phase 3 — referee decision                     */
    /* ------------------------------------------------------------------ */

    /**
     * @notice Referee splits a disputed deposit, strictly before `ruleBy`.
     * @param borrowerShareBps Share credited to the borrower; the lender is
     *        credited with the remainder so the two credits always sum to the
     *        deposit and no dust is stranded.
     */
    function ruleDispute(uint256 loanId, uint16 borrowerShareBps) external override {
        Loan storage loan = _loan(loanId);
        if (msg.sender != loan.referee) revert UnauthorizedCaller(msg.sender);
        _requireStatus(loanId, loan, Status.Disputed);
        if (block.timestamp >= loan.ruleBy) revert DeadlinePassed(loanId);
        if (borrowerShareBps > BPS_DENOMINATOR) revert InvalidShare(borrowerShareBps);

        (uint256 borrowerCredit, uint256 lenderCredit) =
            EscrowMath.computeSplit(loan.deposit, borrowerShareBps);

        loan.status = Status.Settled;
        _credit(loanId, loan.borrower, borrowerCredit);
        _credit(loanId, loan.lender, lenderCredit);

        emit DisputeResolved(loanId, msg.sender, borrowerShareBps, borrowerCredit, lenderCredit);
        emit LoanSettled(loanId, Status.Disputed, borrowerCredit, lenderCredit);
    }

    /* ------------------------------------------------------------------ */
    /*                       Phase 4 — timeout rules                      */
    /* ------------------------------------------------------------------ */

    /**
     * @notice Apply the settlement rule that a missed deadline implies.
     *
     * @dev    Permissionless on purpose: nobody has to depend on a counterparty
     *         to move the loan forward. Once a loan is `Settled` or `Expired`,
     *         any further call reverts so a loan can never be settled twice.
     *
     *         | status at call      | precondition      | outcome                        |
     *         |---------------------|-------------------|--------------------------------|
     *         | Offered             | ts >= fundBy      | Expired, zero credits          |
     *         | Funded              | ts >= reportBy    | full deposit to lender         |
     *         | ReturnReported      | ts >= challengeBy | full deposit to borrower       |
     *         | Disputed            | ts >= ruleBy      | split by fallbackBps           |
     */
    function finalizeTimeout(uint256 loanId) external override {
        Loan storage loan = _loan(loanId);
        Status priorStatus = loan.status;
        uint256 deposit = loan.deposit;
        // Both credits are initialised explicitly: a timeout rule that assigns
        // the whole deposit to one party leaves the other credit at zero, and
        // {_credit} treats a zero amount as "no credit" rather than paying 0 wei.
        uint256 borrowerCredit = 0;
        uint256 lenderCredit = 0;

        if (priorStatus == Status.Offered) {
            if (block.timestamp < loan.fundBy) revert TimeoutNotAvailable(loanId);
            loan.status = Status.Expired;
            emit LoanExpired(loanId, msg.sender);
            return;
        }

        if (priorStatus == Status.Funded) {
            if (block.timestamp < loan.reportBy) revert TimeoutNotAvailable(loanId);
            lenderCredit = deposit; // no timely return report: lender keeps the deposit
        } else if (priorStatus == Status.ReturnReported) {
            if (block.timestamp < loan.challengeBy) revert TimeoutNotAvailable(loanId);
            borrowerCredit = deposit; // lender stayed silent: borrower is refunded
        } else if (priorStatus == Status.Disputed) {
            if (block.timestamp < loan.ruleBy) revert TimeoutNotAvailable(loanId);
            (borrowerCredit, lenderCredit) = EscrowMath.computeSplit(deposit, loan.fallbackBps);
        } else {
            revert TimeoutNotAvailable(loanId);
        }

        loan.status = Status.Settled;
        _credit(loanId, loan.borrower, borrowerCredit);
        _credit(loanId, loan.lender, lenderCredit);

        emit TimeoutSettled(loanId, priorStatus, msg.sender, borrowerCredit, lenderCredit);
        emit LoanSettled(loanId, priorStatus, borrowerCredit, lenderCredit);
    }

    /* ------------------------------------------------------------------ */
    /*                          Views and helpers                         */
    /* ------------------------------------------------------------------ */

    /// @notice Full record of `loanId`; reverts for an unknown id.
    function getLoan(uint256 loanId) external view override returns (Loan memory) {
        return _loan(loanId);
    }

    /// @notice Current lifecycle state of `loanId`.
    function statusOf(uint256 loanId) external view override returns (Status) {
        return _loan(loanId).status;
    }

    /// @dev Loads a loan and rejects unknown ids (lender is never the zero address).
    function _loan(uint256 loanId) private view returns (Loan storage loan) {
        loan = _loans[loanId];
        if (loan.lender == address(0)) revert UnknownLoan(loanId);
    }

    /// @dev Rejects calls made from the wrong lifecycle state.
    function _requireStatus(uint256 loanId, Loan storage loan, Status expected) private view {
        if (loan.status != expected) revert InvalidLoanState(loanId, loan.status);
    }
}
