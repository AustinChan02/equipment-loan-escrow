// SPDX-License-Identifier: MIT
pragma solidity 0.8.35;

/**
 * @title  IEquipmentDepositEscrow
 * @author CHEN, Jieming (21323716) — CSIT5760 individual project
 *
 * @notice Public interface, data structures, events, and custom errors for the
 *         multi-loan equipment deposit escrow system.
 * @dev    Separating the interface from the implementation allows off-chain
 *         clients, integration tests, and future contracts to bind against a
 *         stable ABI without importing storage internals.
 */
interface IEquipmentDepositEscrow {
    /* ------------------------------------------------------------------ */
    /*                          Type definitions                          */
    /* ------------------------------------------------------------------ */

    /// @notice Lifecycle of one loan. `None` is the sentinel for unknown ids.
    enum Status {
        None, // 0 — never stored / unknown loan
        Offered, // 1 — terms published, waiting for referee consent and funding
        Funded, // 2 — deposit is held by the contract
        ReturnReported, // 3 — borrower reported the return, lender may react
        Disputed, // 4 — lender challenged the return, awaiting the referee
        Settled, // 5 — credits assigned, terminal
        Expired // 6 — never funded, terminal, no credits
    }

    /**
     * @notice Complete record of one loan.
     * @dev    Packed into four 32-byte storage slots:
     *         slot 0: lender (20) + deposit (12)
     *         slot 1: borrower (20) + fundBy (5) + reportBy (5) + status (1) + refereeAccepted (1)
     *         slot 2: referee (20) + challengeBy (5) + ruleBy (5) + fallbackBps (2)
     *         slot 3: itemId (32)
     */
    struct Loan {
        address lender;
        uint96 deposit;
        address borrower;
        uint40 fundBy;
        uint40 reportBy;
        Status status;
        bool refereeAccepted;
        address referee;
        uint40 challengeBy;
        uint40 ruleBy;
        uint16 fallbackBps;
        bytes32 itemId;
    }

    /* ------------------------------------------------------------------ */
    /*                               Events                               */
    /* ------------------------------------------------------------------ */

    event LoanCreated(
        uint256 indexed loanId,
        address indexed lender,
        address indexed borrower,
        address referee,
        bytes32 itemId,
        uint256 deposit,
        uint40 fundBy,
        uint40 reportBy,
        uint40 challengeBy,
        uint40 ruleBy,
        uint16 fallbackBps
    );
    event RefereeAccepted(uint256 indexed loanId, address indexed referee);
    event LoanFunded(uint256 indexed loanId, address indexed borrower, uint256 amount);
    event ReturnReported(uint256 indexed loanId, address indexed borrower);
    event ReturnConfirmed(uint256 indexed loanId, address indexed lender, uint256 borrowerCredit);
    event DisputeOpened(uint256 indexed loanId, address indexed lender);

    /// @notice Emitted whenever settlement required a referee decision.
    event DisputeResolved(
        uint256 indexed loanId,
        address indexed referee,
        uint16 borrowerShareBps,
        uint256 borrowerCredit,
        uint256 lenderCredit
    );

    /// @notice Emitted when an unfunded offer passes `fundBy`. No credit is created.
    event LoanExpired(uint256 indexed loanId, address indexed triggeredBy);

    /// @notice Emitted when a funded loan is settled by a timeout rule.
    event TimeoutSettled(
        uint256 indexed loanId,
        Status priorStatus,
        address indexed triggeredBy,
        uint256 borrowerCredit,
        uint256 lenderCredit
    );

    /// @notice Uniform settlement log, emitted on every funded settlement path.
    event LoanSettled(
        uint256 indexed loanId,
        Status priorStatus,
        uint256 borrowerCredit,
        uint256 lenderCredit
    );

    /// @notice Emitted for every non-zero credit assigned by a settlement.
    event CreditIssued(uint256 indexed loanId, address indexed account, uint256 amount);

    /// @notice Emitted on a successful pull payment.
    event Withdrawal(uint256 indexed loanId, address indexed account, uint256 amount);

    /* ------------------------------------------------------------------ */
    /*                           Custom errors                            */
    /* ------------------------------------------------------------------ */

    error UnknownLoan(uint256 loanId);
    error ZeroAddress();
    error AddressesNotDistinct();
    error InvalidItemId();
    error InvalidDeposit();
    error InvalidShare(uint16 borrowerShareBps);
    error InvalidDeadlineOrder();
    error PhaseIntervalTooShort();
    error FundingDeadlineInPast();
    error UnauthorizedCaller(address caller);
    error InvalidLoanState(uint256 loanId, Status current);
    error DeadlinePassed(uint256 loanId);
    error RefereeNotAccepted(uint256 loanId);
    error RefereeAlreadyAccepted(uint256 loanId);
    error IncorrectDeposit(uint256 expected, uint256 received);
    error TimeoutNotAvailable(uint256 loanId);
    error NothingToWithdraw();
    error TransferFailed();

    /* ------------------------------------------------------------------ */
    /*                         External functions                         */
    /* ------------------------------------------------------------------ */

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
    ) external returns (uint256 loanId);

    function acceptRefereeRole(uint256 loanId) external;

    function fundLoan(uint256 loanId) external payable;

    function reportReturn(uint256 loanId) external;

    function confirmReturn(uint256 loanId) external;

    function openDispute(uint256 loanId) external;

    function ruleDispute(uint256 loanId, uint16 borrowerShareBps) external;

    function finalizeTimeout(uint256 loanId) external;

    function withdraw(uint256 loanId) external;

    /* ------------------------------------------------------------------ */
    /*                               Views                                */
    /* ------------------------------------------------------------------ */

    function getLoan(uint256 loanId) external view returns (Loan memory);

    function creditOf(uint256 loanId, address account) external view returns (uint256);

    function statusOf(uint256 loanId) external view returns (Status);

    function nextLoanId() external view returns (uint256);

    function totalEscrowed() external view returns (uint256);
}
