// SPDX-License-Identifier: MIT
pragma solidity 0.8.35;

import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {IEquipmentDepositEscrow} from "../interfaces/IEquipmentDepositEscrow.sol";

// Isolated per-loan ETH custody and pull-payment ledger.
abstract contract PullPaymentVault is ReentrancyGuard, IEquipmentDepositEscrow {
    // Total wei currently held for active loans and unclaimed credits.
    uint256 public override totalEscrowed;

    // Claimable wei isolated by (loanId, account).
    mapping(uint256 loanId => mapping(address account => uint256)) private _credits;

    // Pulls the caller's credit for a loan (CEI + nonReentrant).
    function withdraw(uint256 loanId) external override nonReentrant {
        uint256 amount = _credits[loanId][msg.sender];
        if (amount == 0) revert NothingToWithdraw();

        _credits[loanId][msg.sender] = 0;
        totalEscrowed -= amount;

        (bool success,) = payable(msg.sender).call{value: amount}("");
        if (!success) revert TransferFailed();

        emit Withdrawal(loanId, msg.sender, amount);
    }

    function creditOf(uint256 loanId, address account) external view override returns (uint256) {
        return _credits[loanId][account];
    }

    function _recordDeposit(uint256 amount) internal {
        totalEscrowed += amount;
    }

    function _credit(uint256 loanId, address account, uint256 amount) internal {
        if (amount == 0) return;
        _credits[loanId][account] += amount;
        emit CreditIssued(loanId, account, amount);
    }
}
