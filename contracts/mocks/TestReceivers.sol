// SPDX-License-Identifier: MIT
pragma solidity 0.8.35;

import {EquipmentDepositEscrow} from "../EquipmentDepositEscrow.sol";

// Mock borrower that attempts reentrancy during withdraw.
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

// Mock receiver that rejects incoming ETH until toggled off.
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

// Mock helper that force-sends ETH via selfdestruct.
contract ForcedEtherSender {
    constructor() payable {}

    function forceSend(address payable target) external {
        selfdestruct(target);
    }
}
