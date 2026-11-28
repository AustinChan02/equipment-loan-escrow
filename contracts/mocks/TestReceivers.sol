// SPDX-License-Identifier: MIT
pragma solidity 0.8.35;

import {EquipmentDepositEscrow} from "../EquipmentDepositEscrow.sol";

/// @dev Test-only borrower that tries to re-enter {EquipmentDepositEscrow-withdraw}
///      from inside the ETH-receiving hook. Used by the reentrancy tests.
contract ReentrantBorrower {
    EquipmentDepositEscrow public immutable escrow;
    uint256 public loanId;

    bool private _attacking;
    uint256 public reentryAttempts;
    bool public reentryReverted;

    constructor(address escrowAddress) {
        escrow = EquipmentDepositEscrow(escrowAddress);
    }

    function setLoanId(uint256 id) external {
        loanId = id;
    }

    function fundLoan() external payable {
        escrow.fundLoan{value: msg.value}(loanId);
    }

    function reportReturn() external {
        escrow.reportReturn(loanId);
    }

    function attemptWithdraw() external {
        _attacking = true;
        escrow.withdraw(loanId);
        _attacking = false;
    }

    receive() external payable {
        if (_attacking) {
            ++reentryAttempts;
            try escrow.withdraw(loanId) {}
            catch {
                reentryReverted = true;
            }
        }
    }
}

/// @dev Test-only claimant that refuses Ether until the switch is flipped.
///      Models a party whose wallet cannot receive a push payment.
contract RejectingReceiver {
    EquipmentDepositEscrow public immutable escrow;
    uint256 public loanId;
    bool public rejectEther = true;

    constructor(address escrowAddress) {
        escrow = EquipmentDepositEscrow(escrowAddress);
    }

    function setLoanId(uint256 id) external {
        loanId = id;
    }

    function setRejectEther(bool value) external {
        rejectEther = value;
    }

    function fundLoan() external payable {
        escrow.fundLoan{value: msg.value}(loanId);
    }

    function reportReturn() external {
        escrow.reportReturn(loanId);
    }

    function attemptWithdraw() external {
        escrow.withdraw(loanId);
    }

    receive() external payable {
        require(!rejectEther, "RejectingReceiver: refuse ETH");
    }
}

/// @dev Test-only helper that pushes Ether into the escrow without calling it,
///      modelling a forced send (e.g. a pre-Cancun `selfdestruct`).
contract ForcedEtherSender {
    constructor() payable {}

    function forceSend(address payable target) external {
        selfdestruct(target);
    }
}
