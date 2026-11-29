// SPDX-License-Identifier: MIT
pragma solidity 0.8.35;

import {IEquipmentDepositEscrow} from "../interfaces/IEquipmentDepositEscrow.sol";

// Internal validation and basis-point split helpers (inlined at compile time).
library EscrowMath {
    uint16 internal constant BPS_DENOMINATOR = 10_000;
    uint40 internal constant MIN_PHASE_INTERVAL = 1 hours;

    // Validates participants, deposit, fallback share, and deadline ordering/spacing.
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

    // Splits deposit using bps; borrower share rounds down and lender gets the remainder (no dust).
    function computeSplit(
        uint256 deposit,
        uint16 borrowerShareBps
    ) internal pure returns (uint256 borrowerCredit, uint256 lenderCredit) {
        borrowerCredit = (deposit * borrowerShareBps) / BPS_DENOMINATOR;
        lenderCredit = deposit - borrowerCredit;
    }
}
