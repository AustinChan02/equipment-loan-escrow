// SPDX-License-Identifier: MIT
pragma solidity 0.8.35;

import {IEquipmentDepositEscrow} from "../interfaces/IEquipmentDepositEscrow.sol";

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
