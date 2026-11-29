// SPDX-License-Identifier: MIT
pragma solidity 0.8.35;

interface IEquipmentDepositEscrow {
    // Lifecycle states for a loan; None acts as a sentinel for unknown IDs.
    enum Status {
        None,
        Offered,
        Funded,
        ReturnReported,
        Disputed,
        Settled,
        Expired
    }

    // Packed into 4 storage slots; fallbackBps is the borrower's share (in bps) on ruling timeout.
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
    event DisputeResolved(
        uint256 indexed loanId,
        address indexed referee,
        uint16 borrowerShareBps,
        uint256 borrowerCredit,
        uint256 lenderCredit
    );
    event LoanExpired(uint256 indexed loanId, address indexed triggeredBy);
    event TimeoutSettled(
        uint256 indexed loanId,
        Status priorStatus,
        address indexed triggeredBy,
        uint256 borrowerCredit,
        uint256 lenderCredit
    );
    event LoanSettled(
        uint256 indexed loanId,
        Status priorStatus,
        uint256 borrowerCredit,
        uint256 lenderCredit
    );
    event CreditIssued(uint256 indexed loanId, address indexed account, uint256 amount);
    event Withdrawal(uint256 indexed loanId, address indexed account, uint256 amount);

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

    function getLoan(uint256 loanId) external view returns (Loan memory);

    function creditOf(uint256 loanId, address account) external view returns (uint256);

    function statusOf(uint256 loanId) external view returns (Status);

    function nextLoanId() external view returns (uint256);

    function totalEscrowed() external view returns (uint256);
}
