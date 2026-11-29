// SPDX-License-Identifier: MIT
pragma solidity 0.8.35;

import {PullPaymentVault} from "./base/PullPaymentVault.sol";
import {EscrowMath} from "./libraries/EscrowMath.sol";

// Multi-loan escrow managing refundable equipment deposits with deadline-enforced timeouts.
contract EquipmentDepositEscrow is PullPaymentVault {
    uint16 public constant BPS_DENOMINATOR = EscrowMath.BPS_DENOMINATOR;
    uint40 public constant MIN_PHASE_INTERVAL = EscrowMath.MIN_PHASE_INTERVAL;

    // Next sequential loan ID (starts at 1).
    uint256 public override nextLoanId = 1;

    mapping(uint256 loanId => Loan) private _loans;

    // Creates a new loan offer with msg.sender as the lender.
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

    // Referee must consent before fundBy so the borrower never locks funds without an arbitrator.
    function acceptRefereeRole(uint256 loanId) external override {
        Loan storage loan = _loan(loanId);
        if (msg.sender != loan.referee) revert UnauthorizedCaller(msg.sender);
        _requireStatus(loanId, loan, Status.Offered);
        if (loan.refereeAccepted) revert RefereeAlreadyAccepted(loanId);
        if (block.timestamp >= loan.fundBy) revert DeadlinePassed(loanId);

        loan.refereeAccepted = true;
        emit RefereeAccepted(loanId, msg.sender);
    }

    // Borrower escrows the exact deposit after referee consent and before fundBy.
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

    // Borrower marks the equipment as returned before reportBy.
    function reportReturn(uint256 loanId) external override {
        Loan storage loan = _loan(loanId);
        if (msg.sender != loan.borrower) revert UnauthorizedCaller(msg.sender);
        _requireStatus(loanId, loan, Status.Funded);
        if (block.timestamp >= loan.reportBy) revert DeadlinePassed(loanId);

        loan.status = Status.ReturnReported;
        emit ReturnReported(loanId, msg.sender);
    }

    // Lender accepts the return before challengeBy and credits the full deposit to the borrower.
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

    // Lender challenges the reported return before challengeBy to escalate to the referee.
    function openDispute(uint256 loanId) external override {
        Loan storage loan = _loan(loanId);
        if (msg.sender != loan.lender) revert UnauthorizedCaller(msg.sender);
        _requireStatus(loanId, loan, Status.ReturnReported);
        if (block.timestamp >= loan.challengeBy) revert DeadlinePassed(loanId);

        loan.status = Status.Disputed;
        emit DisputeOpened(loanId, msg.sender);
    }

    // Referee splits a disputed deposit before ruleBy using borrowerShareBps.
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

    // Permissionless timeout settlement once the active phase deadline has elapsed.
    function finalizeTimeout(uint256 loanId) external override {
        Loan storage loan = _loan(loanId);
        Status priorStatus = loan.status;
        uint256 deposit = loan.deposit;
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
            lenderCredit = deposit;
        } else if (priorStatus == Status.ReturnReported) {
            if (block.timestamp < loan.challengeBy) revert TimeoutNotAvailable(loanId);
            borrowerCredit = deposit;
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

    function getLoan(uint256 loanId) external view override returns (Loan memory) {
        return _loan(loanId);
    }

    function statusOf(uint256 loanId) external view override returns (Status) {
        return _loan(loanId).status;
    }

    function _loan(uint256 loanId) private view returns (Loan storage loan) {
        loan = _loans[loanId];
        if (loan.lender == address(0)) revert UnknownLoan(loanId);
    }

    function _requireStatus(uint256 loanId, Loan storage loan, Status expected) private view {
        if (loan.status != expected) revert InvalidLoanState(loanId, loan.status);
    }
}
