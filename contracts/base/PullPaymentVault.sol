// SPDX-License-Identifier: MIT
pragma solidity 0.8.35;

import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {IEquipmentDepositEscrow} from "../interfaces/IEquipmentDepositEscrow.sol";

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
