// Sources flattened with hardhat v2.29.2 https://hardhat.org

// SPDX-License-Identifier: MIT

// File @openzeppelin/contracts/utils/StorageSlot.sol@v5.7.0

// Original license: SPDX_License_Identifier: MIT
// OpenZeppelin Contracts (last updated v5.1.0) (utils/StorageSlot.sol)
// This file was procedurally generated from scripts/generate/templates/StorageSlot.js.

pragma solidity ^0.8.20;

/**
 * @dev Library for reading and writing primitive types to specific storage slots.
 *
 * Storage slots are often used to avoid storage conflict when dealing with upgradeable contracts.
 * This library helps with reading and writing to such slots without the need for inline assembly.
 *
 * The functions in this library return Slot structs that contain a `value` member that can be used to read or write.
 *
 * Example usage to set ERC-1967 implementation slot:
 * ```solidity
 * contract ERC1967 {
 *     // Define the slot. Alternatively, use the SlotDerivation library to derive the slot.
 *     bytes32 internal constant _IMPLEMENTATION_SLOT = 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc;
 *
 *     function _getImplementation() internal view returns (address) {
 *         return StorageSlot.getAddressSlot(_IMPLEMENTATION_SLOT).value;
 *     }
 *
 *     function _setImplementation(address newImplementation) internal {
 *         require(newImplementation.code.length > 0);
 *         StorageSlot.getAddressSlot(_IMPLEMENTATION_SLOT).value = newImplementation;
 *     }
 * }
 * ```
 *
 * TIP: Consider using this library along with {SlotDerivation}.
 */
library StorageSlot {
    struct AddressSlot {
        address value;
    }

    struct BooleanSlot {
        bool value;
    }

    struct Bytes32Slot {
        bytes32 value;
    }

    struct Uint256Slot {
        uint256 value;
    }

    struct Int256Slot {
        int256 value;
    }

    struct StringSlot {
        string value;
    }

    struct BytesSlot {
        bytes value;
    }

    /**
     * @dev Returns an `AddressSlot` with member `value` located at `slot`.
     */
    function getAddressSlot(bytes32 slot) internal pure returns (AddressSlot storage r) {
        assembly ("memory-safe") {
            r.slot := slot
        }
    }

    /**
     * @dev Returns a `BooleanSlot` with member `value` located at `slot`.
     */
    function getBooleanSlot(bytes32 slot) internal pure returns (BooleanSlot storage r) {
        assembly ("memory-safe") {
            r.slot := slot
        }
    }

    /**
     * @dev Returns a `Bytes32Slot` with member `value` located at `slot`.
     */
    function getBytes32Slot(bytes32 slot) internal pure returns (Bytes32Slot storage r) {
        assembly ("memory-safe") {
            r.slot := slot
        }
    }

    /**
     * @dev Returns a `Uint256Slot` with member `value` located at `slot`.
     */
    function getUint256Slot(bytes32 slot) internal pure returns (Uint256Slot storage r) {
        assembly ("memory-safe") {
            r.slot := slot
        }
    }

    /**
     * @dev Returns a `Int256Slot` with member `value` located at `slot`.
     */
    function getInt256Slot(bytes32 slot) internal pure returns (Int256Slot storage r) {
        assembly ("memory-safe") {
            r.slot := slot
        }
    }

    /**
     * @dev Returns a `StringSlot` with member `value` located at `slot`.
     */
    function getStringSlot(bytes32 slot) internal pure returns (StringSlot storage r) {
        assembly ("memory-safe") {
            r.slot := slot
        }
    }

    /**
     * @dev Returns an `StringSlot` representation of the string storage pointer `store`.
     */
    function getStringSlot(string storage store) internal pure returns (StringSlot storage r) {
        assembly ("memory-safe") {
            r.slot := store.slot
        }
    }

    /**
     * @dev Returns a `BytesSlot` with member `value` located at `slot`.
     */
    function getBytesSlot(bytes32 slot) internal pure returns (BytesSlot storage r) {
        assembly ("memory-safe") {
            r.slot := slot
        }
    }

    /**
     * @dev Returns an `BytesSlot` representation of the bytes storage pointer `store`.
     */
    function getBytesSlot(bytes storage store) internal pure returns (BytesSlot storage r) {
        assembly ("memory-safe") {
            r.slot := store.slot
        }
    }
}


// File @openzeppelin/contracts/utils/ReentrancyGuard.sol@v5.7.0

// Original license: SPDX_License_Identifier: MIT
// OpenZeppelin Contracts (last updated v5.5.0) (utils/ReentrancyGuard.sol)

pragma solidity ^0.8.20;

/**
 * @dev Contract module that helps prevent reentrant calls to a function.
 *
 * Inheriting from `ReentrancyGuard` will make the {nonReentrant} modifier
 * available, which can be applied to functions to make sure there are no nested
 * (reentrant) calls to them.
 *
 * Note that because there is a single `nonReentrant` guard, functions marked as
 * `nonReentrant` may not call one another. This can be worked around by making
 * those functions `private`, and then adding `external` `nonReentrant` entry
 * points to them.
 *
 * TIP: If EIP-1153 (transient storage) is available on the chain you're deploying at,
 * consider using {ReentrancyGuardTransient} instead.
 *
 * TIP: If you would like to learn more about reentrancy and alternative ways
 * to protect against it, check out our blog post
 * https://blog.openzeppelin.com/reentrancy-after-istanbul/[Reentrancy After Istanbul].
 *
 * IMPORTANT: Deprecated. This storage-based reentrancy guard will be removed and replaced
 * by the {ReentrancyGuardTransient} variant in v6.0.
 *
 * @custom:stateless
 */
abstract contract ReentrancyGuard {
    using StorageSlot for bytes32;

    // keccak256(abi.encode(uint256(keccak256("openzeppelin.storage.ReentrancyGuard")) - 1)) & ~bytes32(uint256(0xff))
    bytes32 private constant REENTRANCY_GUARD_STORAGE =
        0x9b779b17422d0df92223018b32b4d1fa46e071723d6817e2486d003becc55f00;

    // Booleans are more expensive than uint256 or any type that takes up a full
    // word because each write operation emits an extra SLOAD to first read the
    // slot's contents, replace the bits taken up by the boolean, and then write
    // back. This is the compiler's defense against contract upgrades and
    // pointer aliasing, and it cannot be disabled.

    // The values being non-zero value makes deployment a bit more expensive,
    // but in exchange the refund on every call to nonReentrant will be lower in
    // amount. Since refunds are capped to a percentage of the total
    // transaction's gas, it is best to keep them low in cases like this one, to
    // increase the likelihood of the full refund coming into effect.
    uint256 private constant NOT_ENTERED = 1;
    uint256 private constant ENTERED = 2;

    /**
     * @dev Unauthorized reentrant call.
     */
    error ReentrancyGuardReentrantCall();

    constructor() {
        _reentrancyGuardStorageSlot().getUint256Slot().value = NOT_ENTERED;
    }

    /**
     * @dev Prevents a contract from calling itself, directly or indirectly.
     * Calling a `nonReentrant` function from another `nonReentrant`
     * function is not supported. It is possible to prevent this from happening
     * by making the `nonReentrant` function external, and making it call a
     * `private` function that does the actual work.
     */
    modifier nonReentrant() {
        _nonReentrantBefore();
        _;
        _nonReentrantAfter();
    }

    /**
     * @dev A `view` only version of {nonReentrant}. Use to block view functions
     * from being called, preventing reading from inconsistent contract state.
     *
     * CAUTION: This is a "view" modifier and does not change the reentrancy
     * status. Use it only on view functions. For payable or non-payable functions,
     * use the standard {nonReentrant} modifier instead.
     */
    modifier nonReentrantView() {
        _nonReentrantBeforeView();
        _;
    }

    function _nonReentrantBeforeView() private view {
        if (_reentrancyGuardEntered()) {
            revert ReentrancyGuardReentrantCall();
        }
    }

    function _nonReentrantBefore() private {
        // On the first call to nonReentrant, _status will be NOT_ENTERED
        _nonReentrantBeforeView();

        // Any calls to nonReentrant after this point will fail
        _reentrancyGuardStorageSlot().getUint256Slot().value = ENTERED;
    }

    function _nonReentrantAfter() private {
        // By storing the original value once again, a refund is triggered (see
        // https://eips.ethereum.org/EIPS/eip-2200)
        _reentrancyGuardStorageSlot().getUint256Slot().value = NOT_ENTERED;
    }

    /**
     * @dev Returns true if the reentrancy guard is currently set to "entered", which indicates there is a
     * `nonReentrant` function in the call stack.
     */
    function _reentrancyGuardEntered() internal view returns (bool) {
        return _reentrancyGuardStorageSlot().getUint256Slot().value == ENTERED;
    }

    function _reentrancyGuardStorageSlot() internal pure virtual returns (bytes32) {
        return REENTRANCY_GUARD_STORAGE;
    }
}


// File contracts/interfaces/IEquipmentDepositEscrow.sol

// Original license: SPDX_License_Identifier: MIT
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


// File contracts/base/PullPaymentVault.sol

// Original license: SPDX_License_Identifier: MIT
pragma solidity 0.8.35;


/**
 * @title  PullPaymentVault
 * @author CHEN, Jieming (21323716) — CSIT5760 individual project
 *
 * @notice Abstract ETH custody and pull-payment ledger isolated per (loanId, account).
 * @dev    Encapsulates all Ether outflows and accounting state (`totalEscrowed`,
 *         `_credits`) separately from the loan lifecycle state machine.
 *
 *         Funds accounting invariant, maintained across every state transition:
 *         `address(this).balance == totalEscrowed`, where `totalEscrowed` is
 *         increased on funding via {_recordDeposit} and decreased on withdrawal
 *         in {withdraw}. The contract deliberately defines no `receive` or
 *         `fallback`, so plain transfers revert; even if Ether is force-sent
 *         (e.g. via `selfdestruct`), per-loan payouts remain exact because
 *         {withdraw} reads only `_credits`, never `address(this).balance`.
 */
abstract contract PullPaymentVault is ReentrancyGuard, IEquipmentDepositEscrow {
    /// @notice Total wei accounted for by unsettled loans and unwithdrawn credits.
    uint256 public override totalEscrowed;

    /// @dev loanId => account => claimable wei. Nested on purpose: the same
    ///      account can participate in many loans without its claims merging.
    mapping(uint256 loanId => mapping(address account => uint256)) private _credits;

    /**
     * @notice Withdraw the caller's credit for one loan.
     * @dev    Checks-effects-interactions: the credit is zeroed and the
     *         accounted total is reduced *before* the external call, so a
     *         reentrant call sees a zero balance. `nonReentrant` provides an
     *         independent second defence. A failed transfer reverts the entire
     *         call, preserving the credit so the claimant can retry without
     *         blocking any other claimant.
     */
    function withdraw(uint256 loanId) external override nonReentrant {
        uint256 amount = _credits[loanId][msg.sender];
        if (amount == 0) revert NothingToWithdraw();

        // --- effects ----------------------------------------------------------
        _credits[loanId][msg.sender] = 0;
        totalEscrowed -= amount;

        // --- interactions -----------------------------------------------------
        (bool success,) = payable(msg.sender).call{value: amount}("");
        if (!success) revert TransferFailed();

        emit Withdrawal(loanId, msg.sender, amount);
    }

    /// @notice Withdrawable wei that `account` holds for `loanId`.
    function creditOf(uint256 loanId, address account) external view override returns (uint256) {
        return _credits[loanId][account];
    }

    /// @dev Records newly escrowed Ether when a loan is funded.
    function _recordDeposit(uint256 amount) internal {
        totalEscrowed += amount;
    }

    /// @dev Adds a credit and emits the audit event. Zero credits emit nothing.
    function _credit(uint256 loanId, address account, uint256 amount) internal {
        if (amount == 0) return;
        _credits[loanId][account] += amount;
        emit CreditIssued(loanId, account, amount);
    }
}


// File contracts/libraries/EscrowMath.sol

// Original license: SPDX_License_Identifier: MIT
pragma solidity 0.8.35;

/**
 * @title  EscrowMath
 * @author CHEN, Jieming (21323716) — CSIT5760 individual project
 *
 * @notice Pure validation and basis-point split helpers for {EquipmentDepositEscrow}.
 * @dev    Every function in this library is `internal pure`, so the compiler
 *         inlines it directly into the calling contract bytecode. No external
 *         library deployment or bytecode linking is required, and runtime gas
 *         is identical to inline code while keeping validation and arithmetic
 *         isolated in a single auditable unit.
 */
library EscrowMath {
    /// @notice Denominator for the borrower-share basis points (100.00 %).
    uint16 internal constant BPS_DENOMINATOR = 10_000;

    /// @notice Smallest gap allowed between two consecutive phase deadlines.
    /// @dev    Guarantees every actor a non-degenerate reaction window.
    uint40 internal constant MIN_PHASE_INTERVAL = 1 hours;

    /**
     * @notice Validates all terms of a newly created loan offer.
     * @dev    Checks are ordered so that each violation raises the most
     *         specific custom error (e.g. inverted deadlines raise
     *         {InvalidDeadlineOrder} before spacing is tested).
     */
    function validateOfferTerms(
        bytes32 itemId,
        address lender,
        address borrower,
        address referee,
        uint96 deposit,
        uint40 fundBy,
        uint40 reportBy,
        uint40 challengeBy,
        uint40 ruleBy,
        uint16 fallbackBps,
        uint256 currentTimestamp
    ) internal pure {
        if (itemId == bytes32(0)) revert IEquipmentDepositEscrow.InvalidItemId();
        if (borrower == address(0) || referee == address(0)) {
            revert IEquipmentDepositEscrow.ZeroAddress();
        }
        if (borrower == lender || referee == lender || borrower == referee) {
            revert IEquipmentDepositEscrow.AddressesNotDistinct();
        }
        if (deposit == 0) revert IEquipmentDepositEscrow.InvalidDeposit();
        if (fallbackBps > BPS_DENOMINATOR) {
            revert IEquipmentDepositEscrow.InvalidShare(fallbackBps);
        }
        if (fundBy <= currentTimestamp) {
            revert IEquipmentDepositEscrow.FundingDeadlineInPast();
        }
        if (!(fundBy < reportBy && reportBy < challengeBy && challengeBy < ruleBy)) {
            revert IEquipmentDepositEscrow.InvalidDeadlineOrder();
        }
        if (
            uint256(reportBy) - fundBy < MIN_PHASE_INTERVAL
                || uint256(challengeBy) - reportBy < MIN_PHASE_INTERVAL
                || uint256(ruleBy) - challengeBy < MIN_PHASE_INTERVAL
        ) {
            revert IEquipmentDepositEscrow.PhaseIntervalTooShort();
        }
    }

    /**
     * @notice Splits `deposit` between borrower and lender using basis points.
     * @dev    The borrower share rounds down and the lender receives the exact
     *         remainder, guaranteeing `borrowerCredit + lenderCredit == deposit`
     *         with zero stranded dust. Cannot overflow because `deposit` fits
     *         in `uint96` (< 2^96) and `borrowerShareBps <= 10_000`.
     */
    function computeSplit(
        uint256 deposit,
        uint16 borrowerShareBps
    ) internal pure returns (uint256 borrowerCredit, uint256 lenderCredit) {
        borrowerCredit = (deposit * borrowerShareBps) / BPS_DENOMINATOR;
        lenderCredit = deposit - borrowerCredit;
    }
}


// File contracts/EquipmentDepositEscrow.sol

// Original license: SPDX_License_Identifier: MIT
pragma solidity 0.8.35;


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
