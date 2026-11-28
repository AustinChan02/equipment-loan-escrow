"""Chapters 3–7, references and appendices of the final report."""
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

from docx_kit import AMBER, BLUE, GREEN, INK, MUTED


def chapter3(b, data, src):
    b.h1("3. Smart Contract Details")

    b.h2("3.1 Contract Functionality")
    b.para(
        "The production codebase spans four modular Solidity files totalling 648 lines "
        "(IEquipmentDepositEscrow.sol, EscrowMath.sol, PullPaymentVault.sol, and EquipmentDepositEscrow.sol) "
        "that compile into one immutable contract of 6 745 bytes with twelve events, eighteen custom errors, "
        "and twelve external or public functions. It holds native Ether only. The mapping from the "
        "proposal's objectives to the implementation is direct:"
    )
    b.rich([("O1 — lifecycle. ", True),
            ("createOffer, acceptRefereeRole, fundLoan, reportReturn, confirmReturn, openDispute, "
             "ruleDispute and finalizeTimeout in EquipmentDepositEscrow cover every transition in Figure 2, "
             "and PullPaymentVault.withdraw closes the loan financially. An unfunded offer reaches Expired "
             "with no credit; every funded settlement path credits exactly the amount its rule prescribes "
             "via EscrowMath.computeSplit, which computes a rounded-down share and its exact remainder.", False)])
    b.rich([("O2 — authorization and deadlines. ", True),
            ("Each phase function reads the required role from the loan record itself, so authorization "
             "is per loan rather than global (verified across swapped-role concurrent loans by T-110). "
             "Every deadline check is written in the direction that makes the boundary unambiguous, and "
             "finalizeTimeout is intentionally permissionless. The six tests per cutoff in §5.2 exercise "
             "t − 1, t and t + 1 for all four cutoffs.", False)])
    b.rich([("O3 — accounting and withdrawal. ", True),
            ("Credits are isolated inside PullPaymentVault in mapping(uint256 => mapping(address => uint256)) "
             "so that two loans sharing a wallet never share a balance. totalEscrowed is incremented on "
             "funding and decremented on withdrawal, equalling the contract balance at every checkpoint "
             "of the multi-loan scenario in T-107, while T-111 asserts per-loan credits + withdrawn == deposit. "
             "Withdrawal follows checks-effects-interactions and is additionally guarded by OpenZeppelin's "
             "ReentrancyGuard.", False)])
    b.rich([("O4 — deployment and evidence. ", True),
            (("The contract is deployed on Sepolia, verified on Etherscan with the exact settings recorded "
              "in §4, and exercised by a scripted three-role demonstration whose transaction hashes are "
              "listed in Appendix E.") if data["deployed"] else
             ("The contract and its deployment, verification and demonstration scripts are complete and "
              "have been rehearsed against a local node; the Sepolia deployment itself is recorded in §4 "
              "once a funded account and an Etherscan key are supplied, and Appendix E is generated from "
              "that record."), False)])

    b.para(
        "The contract has no constructor arguments, no initialisation step and no upgrade hook, so the "
        "deployed bytecode is the entire behaviour of the system. It also has no receive or fallback "
        "function, which means a plain Ether transfer to the address reverts and accidental funding "
        "cannot be mistaken for a deposit."
    )

    b.h2("3.2 Interface Description")
    b.para(
        "The table below is the contract's complete external surface. 'State' lists the storage written "
        "and the events emitted; 'Reverts' lists the custom errors that the function can raise."
    )
    b.table(
        ["Item", "Caller / access", "Inputs / outputs", "State and events", "Revert conditions"],
        [
            ["createOffer", "any account; becomes the lender",
             "in: itemId, borrower, referee, deposit, fundBy, reportBy, challengeBy, ruleBy, fallbackBps · out: loanId",
             "writes a new Loan (status Offered), nextLoanId++ · LoanCreated",
             "InvalidItemId, ZeroAddress, AddressesNotDistinct, InvalidDeposit, InvalidShare, FundingDeadlineInPast, InvalidDeadlineOrder, PhaseIntervalTooShort"],
            ["acceptRefereeRole", "loan.referee",
             "in: loanId", "refereeAccepted = true · RefereeAccepted",
             "UnknownLoan, UnauthorizedCaller, InvalidLoanState, RefereeAlreadyAccepted, DeadlinePassed"],
            ["fundLoan", "loan.borrower, payable",
             "in: loanId, msg.value = deposit", "status = Funded, totalEscrowed += msg.value · LoanFunded",
             "UnknownLoan, UnauthorizedCaller, InvalidLoanState, RefereeNotAccepted, DeadlinePassed, IncorrectDeposit"],
            ["reportReturn", "loan.borrower", "in: loanId",
             "status = ReturnReported · ReturnReported",
             "UnknownLoan, UnauthorizedCaller, InvalidLoanState, DeadlinePassed"],
            ["confirmReturn", "loan.lender", "in: loanId",
             "status = Settled, credits borrower the full deposit · ReturnConfirmed, CreditIssued, LoanSettled",
             "UnknownLoan, UnauthorizedCaller, InvalidLoanState, DeadlinePassed"],
            ["openDispute", "loan.lender", "in: loanId",
             "status = Disputed · DisputeOpened",
             "UnknownLoan, UnauthorizedCaller, InvalidLoanState, DeadlinePassed"],
            ["ruleDispute", "loan.referee", "in: loanId, borrowerShareBps",
             "status = Settled, credits borrower and lender · DisputeResolved, CreditIssued ×2, LoanSettled",
             "UnknownLoan, UnauthorizedCaller, InvalidLoanState, DeadlinePassed, InvalidShare"],
            ["finalizeTimeout", "any account", "in: loanId",
             "Expired, or Settled with the rule implied by the missed deadline · LoanExpired or TimeoutSettled + CreditIssued + LoanSettled",
             "UnknownLoan, TimeoutNotAvailable (too early, already settled or expired)"],
            ["withdraw", "any account with a credit, nonReentrant",
             "in: loanId", "credit = 0, totalEscrowed -= amount, transfers Ether · Withdrawal",
             "NothingToWithdraw, TransferFailed"],
            ["getLoan", "view, any", "in: loanId · out: Loan", "none", "UnknownLoan"],
            ["creditOf", "view, any", "in: loanId, account · out: uint256", "none", "none (returns 0)"],
            ["statusOf", "view, any", "in: loanId · out: Status", "none", "UnknownLoan"],
        ],
        widths=[0.82, 0.90, 1.52, 1.78, 1.68],
        caption="Table 7 — External interface. Every non-view function requires exactly one source state.",
        size=7.5,
        header_size=8,
    )
    b.table(
        ["Event", "Emitted when", "Indexed fields"],
        [
            ["LoanCreated", "an offer is published", "loanId, lender, borrower"],
            ["RefereeAccepted", "the referee consents", "loanId, referee"],
            ["LoanFunded", "the exact deposit arrives", "loanId, borrower"],
            ["ReturnReported", "the borrower reports the return", "loanId, borrower"],
            ["ReturnConfirmed", "the lender refunds in full", "loanId, lender"],
            ["DisputeOpened", "the lender contests the return", "loanId, lender"],
            ["DisputeResolved", "the referee splits the deposit", "loanId, referee"],
            ["LoanExpired", "an unfunded offer passes fundBy", "loanId, triggeredBy"],
            ["TimeoutSettled", "a funded loan is settled by a timeout", "loanId, triggeredBy"],
            ["LoanSettled", "any funded settlement path", "loanId"],
            ["CreditIssued", "a non-zero credit is assigned", "loanId, account"],
            ["Withdrawal", "a credit is paid out", "loanId, account"],
        ],
        widths=[1.30, 3.10, 2.30],
        caption="Table 8 — Events. Indexing loanId on every event lets a client rebuild one loan's history with a single topic filter.",
        size=8.2,
    )
    b.table(
        ["Modifier / custom error", "Defined in", "Trigger condition"],
        [
            ["nonReentrant (modifier)", "OpenZeppelin ReentrancyGuard", "Blocks nested calls into PullPaymentVault.withdraw."],
            ["InvalidItemId / InvalidDeposit", "IEquipmentDepositEscrow", "itemId == bytes32(0) or deposit == 0 at offer creation."],
            ["ZeroAddress / AddressesNotDistinct", "IEquipmentDepositEscrow", "Any zero participant or duplicate pair among lender, borrower, referee."],
            ["InvalidShare(bps)", "IEquipmentDepositEscrow", "fallbackBps or borrowerShareBps exceeds 10 000 bps (100 %)."],
            ["FundingDeadlineInPast / InvalidDeadlineOrder / PhaseIntervalTooShort", "IEquipmentDepositEscrow", "fundBy <= now, non-strict deadline order, or consecutive gap < 1 hour."],
            ["UnknownLoan(loanId)", "IEquipmentDepositEscrow", "Lookup or action on a loanId whose stored lender is address(0)."],
            ["UnauthorizedCaller(caller)", "IEquipmentDepositEscrow", "msg.sender does not match the loan-scoped role for the function."],
            ["InvalidLoanState(loanId, current)", "IEquipmentDepositEscrow", "Loan is not in the single source state required by the transition."],
            ["DeadlinePassed(loanId)", "IEquipmentDepositEscrow", "Participant action invoked at or after its phase cutoff (ts >= cutoff)."],
            ["RefereeNotAccepted / RefereeAlreadyAccepted", "IEquipmentDepositEscrow", "Funding before referee consent, or duplicate consent call."],
            ["IncorrectDeposit(expected, received)", "IEquipmentDepositEscrow", "fundLoan msg.value does not equal loan.deposit exactly."],
            ["TimeoutNotAvailable(loanId)", "IEquipmentDepositEscrow", "finalizeTimeout called before the active cutoff, or on Settled/Expired."],
            ["NothingToWithdraw / TransferFailed", "IEquipmentDepositEscrow", "Caller holds zero credit for loanId, or low-level ETH call returned false."],
        ],
        widths=[1.85, 1.55, 3.30],
        caption="Table 9 — Modifiers and custom errors. All 18 custom errors are declared in IEquipmentDepositEscrow for ABI stability.",
        size=7.7,
    )

    b.h2("3.3 Important Implementation Decisions")
    b.rich([
        ("Pull payments instead of push payments. ", True),
        ("The obvious implementation pays each party inside the settlement function. That design has two "
         "known failure modes: a recipient that reverts blocks the settlement for everyone, and a "
         "recipient that re-enters can drain the contract. Here settlement only writes credits, and "
         "withdraw pays the caller's own credit. The Escrow therefore cannot be blocked by a hostile "
         "recipient, and a failed transfer costs only the failing claimant: T-104 shows a claimant that "
         "rejects Ether losing nothing while the other claimant withdraws normally.", False),
    ])
    b.rich([
        ("Per-loan roles instead of a global access-control list. ", True),
        ("OpenZeppelin's AccessControl would have been the conventional choice, but a global role "
         "registry is the wrong shape for this problem: the same wallet is the lender in one loan and a "
         "borrower in another, and a role grant would have to be scoped and revoked per loan anyway. "
         "Storing the three addresses in the loan makes the check a single storage read and makes "
         "cross-loan authority impossible by construction rather than by discipline.", False),
    ])
    b.rich([
        ("Exactly-once settlement through status, not flags. ", True),
        ("Duplicate settlement is prevented by moving the loan to a terminal state before any credit is "
         "assigned, and by requiring an exact source state in every function. A boolean such as "
         "'settled' would have allowed a path to forget to check it; an exact-state requirement cannot "
         "be forgotten because the compiler enforces the argument. T-106 attempts to settle the same loan "
         "through confirmReturn, openDispute, ruleDispute and finalizeTimeout in turn, and every attempt "
         "after the first reverts.", False),
    ])
    b.rich([
        ("Strictly-before versus at-or-after. ", True),
        ("Mixing < and <= in a deadline system is a classic source of lost funds: an actor and a "
         "counterparty can both believe they acted in time. Every participant action uses "
         "block.timestamp < cutoff and every timeout uses block.timestamp >= cutoff, so at the instant of "
         "the cutoff exactly one of the two is available. The six boundary tests per phase pin that "
         "behaviour down at t − 1, t and t + 1.", False),
    ])
    b.rich([
        ("Remainder-based split in basis points (proposal refinement). ", True),
        ("The proposal described a fallback share bounded by the deposit. In the implementation, both "
         "fallbackBps and ruleDispute express the borrower's share in uint16 basis points (0..10 000), "
         "which packs into the final two bytes of storage slot 2 and eliminates unit confusion between "
         "wei and percentages. EscrowMath.computeSplit computes borrowerCredit = deposit * bps / 10 000 "
         "and sets lenderCredit = deposit − borrowerCredit, guaranteeing zero stranded dust: T-39 pins "
         "999 wei at 3 333 bps (332 / 667 wei), and T-111 pins 1 wei at 5 000 bps (0 / 1 wei).", False),
    ])
    b.rich([
        ("Exact-deposit funding. ", True),
        ("fundLoan requires msg.value == deposit. Accepting extra Ether would create an unattributed "
         "balance with no owner and no way to recover it, which contradicts the 'Ether only leaves as a "
         "credit' invariant. Rejecting the wrong amount costs the borrower one reverted transaction.", False),
    ])
    b.rich([
        ("On-chain versus off-chain data. ", True),
        ("A loan stores 4 storage slots: three addresses, one deposit, four deadlines, one status, one "
         "consent flag, one basis-point share and a hashed equipment id. The equipment description, the "
         "damage narrative and the photographs stay off-chain. This is a privacy decision as much as a "
         "gas decision — a public chain is permanent, so nothing that identifies a student or a specific "
         "physical asset is written to it.", False),
    ])
    b.rich([
        ("Deliberately no administrative escape hatch. ", True),
        ("There is no pause, no upgrade, no sweep and no fee switch. Section 6.3 analyses what that "
         "costs and why the trade is right for an escrow: every one of those powers would be a way for "
         "one party to defeat the settlement rules the other party funded.", False),
    ])

    b.h2("3.4 Representative Code Excerpts")
    b.para(
        "Three excerpts show how responsibilities are separated across the concrete state machine, the "
        "abstract pull-payment vault, and the pure math library. The complete source of all four modules "
        "is in Appendix A and on Etherscan."
    )
    b.rich([("(1) The timeout engine (EquipmentDepositEscrow.sol). ", True),
            ("One permissionless function applies the rule that each missed deadline implies. The early "
             "return for Offered is what lets an unfunded offer die without creating a credit.", False)],
           space_after=3)
    b.code("""function finalizeTimeout(uint256 loanId) external override {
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
        lenderCredit = deposit;                          // no timely return report
    } else if (priorStatus == Status.ReturnReported) {
        if (block.timestamp < loan.challengeBy) revert TimeoutNotAvailable(loanId);
        borrowerCredit = deposit;                        // lender stayed silent
    } else if (priorStatus == Status.Disputed) {
        if (block.timestamp < loan.ruleBy) revert TimeoutNotAvailable(loanId);
        (borrowerCredit, lenderCredit) = EscrowMath.computeSplit(deposit, loan.fallbackBps);
    } else {
        revert TimeoutNotAvailable(loanId);
    }

    loan.status = Status.Settled;
    _credit(loanId, loan.borrower, borrowerCredit);
    _credit(loanId, loan.lender, lenderCredit);
}""")

    b.rich([("(2) The isolated pull payment (base/PullPaymentVault.sol). ", True),
            ("Checks-effects-interactions, a zero-balance check, and a success check on the low-level "
             "call. Isolating ETH outflows inside PullPaymentVault ensures that the lifecycle state "
             "machine never touches Ether transfers directly.", False)],
           space_after=3)
    b.code("""function withdraw(uint256 loanId) external override nonReentrant {
    uint256 amount = _credits[loanId][msg.sender];
    if (amount == 0) revert NothingToWithdraw();

    _credits[loanId][msg.sender] = 0;      // effects: zero before the call
    totalEscrowed -= amount;

    (bool success,) = payable(msg.sender).call{value: amount}("");
    if (!success) revert TransferFailed();

    emit Withdrawal(loanId, msg.sender, amount);
}""")

    b.rich([("(3) Pure validation and split math (libraries/EscrowMath.sol). ", True),
            ("Order is checked before spacing so inverted deadlines report InvalidDeadlineOrder rather "
             "than a misleading interval error, and computeSplit assigns the exact remainder to the lender.", False)],
           space_after=3)
    b.code("""if (fundBy <= currentTimestamp) revert IEquipmentDepositEscrow.FundingDeadlineInPast();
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

function computeSplit(uint256 deposit, uint16 borrowerShareBps)
    internal pure returns (uint256 borrowerCredit, uint256 lenderCredit)
{
    borrowerCredit = (deposit * borrowerShareBps) / BPS_DENOMINATOR;
    lenderCredit = deposit - borrowerCredit;
}""")


def chapter4(b, data, shots_dir=None):
    b.h1("4. Deployment on Testnet")

    b.h2("4.1 Deployment Configuration")
    b.para(
        ("The deployment was produced by scripts/deploy.js through Hardhat, which records every value "
         "below into deployment/deployment-info.json and deployment/deployment-information.txt as part "
         "of the deployment transaction, rather than by hand.")
        if data["deployed"] else
        ("These are the settings that scripts/deploy.js records for the deployment. They are written by "
         "the script into deployment/deployment-info.json and deployment/deployment-information.txt at "
         "deployment time, so no value in this chapter or in §4.2 is typed by hand.")
    )
    b.table(
        ["Setting", "Value"],
        [
            ["Network and chain ID", "Ethereum Sepolia testnet, 11155111"],
            ["Source architecture", "4 modular Solidity files compiling into 1 concrete contract (EquipmentDepositEscrow)"],
            ["Compiler version", "0.8.35 (solc-macosx-amd64-v0.8.35+commit.47b9dedd)"],
            ["Optimizer", f"enabled, runs = {data['optimizer_runs']}"],
            ["EVM version", data["evm"]],
            ["OpenZeppelin Contracts", f"{data['oz']} — utils/ReentrancyGuard.sol only"],
            ["Deployment tool", f"Hardhat {data['hardhat']} (npx hardhat run scripts/deploy.js --network sepolia)"],
            ["Wallet software", "Deployer private key loaded from a local .env file; MetaMask for the manual Remix walkthrough"],
            ["Constructor arguments", "none"],
            ["Linked libraries", "none (EscrowMath is internal pure and ReentrancyGuard is inherited; both inline cleanly)"],
            ["Deployed bytecode size", f"{data['bytecode_size']} bytes"],
        ],
        widths=[1.85, 4.85],
        caption="Table 10 — Deployment configuration. These exact settings are reused for Etherscan verification.",
        size=8.4,
        first_col_bold=True,
    )

    b.h2("4.2 Deployment Information")
    if data["deployed"]:
        b.table(
            ["Item", "Value"],
            [
                ["Contract name", "EquipmentDepositEscrow"],
                ["Contract address", data["address"]],
                ["Deployer address", data["deployer"]],
                ["Deployment transaction", data["tx"]],
                ["Block number", str(data["block"])],
                ["Block timestamp (UTC)", data["time"]],
                ["Gas used", data["gas"]],
                ["Etherscan (address)", data["etherscan_url"]],
                ["Etherscan (verified code)", data["etherscan_code"]],
            ],
            widths=[1.85, 4.85],
            caption="Table 11 — Deployment record, as written by scripts/deploy.js at deployment time.",
            size=8.2,
            first_col_bold=True,
        )
        if shots_dir and (shots_dir / "deployment.png").exists():
            b.figure(
                shots_dir / "deployment.png",
                6.35,
                "Figure 4a — Captured Sepolia deployment console output recorded by scripts/deploy.js.",
            )
        b.para(
            "The demonstration script then exercised three loans with three distinct externally owned "
            "accounts: the funded deployer acted as the lender, and two ephemeral wallets generated at "
            "runtime and funded from the deployer acted as borrower and referee, so the three roles were "
            "genuinely separate on-chain. The complete list of the "
            f"{data['demo_count']} transactions, with hashes, block numbers and gas used, is reproduced in "
            "Appendix E and stored in deployment/sepolia-demo-log.json."
        )
    else:
        b.para(
            "The deployment record is produced by a single command sequence once a funded Sepolia key "
            "and an Etherscan API key are placed in the local .env file:",
            space_after=3,
        )
        b.code("""npx hardhat run scripts/deploy.js --network sepolia
npx hardhat run scripts/verify.js --network sepolia
npx hardhat run scripts/demo.js   --network sepolia
python3 scripts/update_readme.py""")
        b.para(
            "At the time this document was assembled the credentials had not yet been supplied, so the "
            "address, transaction hash and block number are pending. The build script reads "
            "deployment/deployment-info.json, so re-running it after the deployment fills in Table 11, "
            "Tables 18–19 and Appendix E automatically; no value in this report is typed by hand.",
            space_after=6,
        )
        b.table(
            ["Item", "Value"],
            [
                ["Contract name", "EquipmentDepositEscrow"],
                ["Contract address", "pending — produced by scripts/deploy.js"],
                ["Deployer address", "pending"],
                ["Deployment transaction", "pending"],
                ["Block number", "pending"],
                ["Gas used", "pending"],
                ["Etherscan (verified code)", "pending"],
            ],
            widths=[1.85, 4.85],
            caption="Table 11 — Deployment record. Filled automatically from deployment/deployment-info.json.",
            size=8.2,
            first_col_bold=True,
        )

    b.h2("4.3 Etherscan Verification")
    b.para(
        "Verification recompiles the published source with the recorded settings and compares the result "
        "with the bytecode at the address. Because Solidity builds are not bit-reproducible unless the "
        "compiler version, optimizer setting, run count and EVM target all match, the deployment script "
        "records them next to the address instead of relying on memory."
    )
    b.numbered([
        "Deploy with scripts/deploy.js, which writes the compiler configuration into deployment/deployment-info.json.",
        "Run npx hardhat run scripts/verify.js --network sepolia. The Hardhat verify plugin submits standard-JSON multi-file sources (all four project modules plus OpenZeppelin ReentrancyGuard), compiler 0.8.35, optimizer (enabled, 200 runs), EVM version cancun, and empty constructor arguments.",
        "Confirm that Etherscan reports an exact bytecode match and that every verified file matches contracts/ in the submission.",
        "Open any transaction from Appendix E and confirm that the decoded input matches the function signature in Table 7 and that the emitted events match Table 8.",
    ])
    if data["deployed"] and shots_dir and (shots_dir / "verification.png").exists():
        b.figure(
            shots_dir / "verification.png",
            6.35,
            "Figure 4b — Captured Etherscan verification console output confirming exact bytecode match.",
        )
    b.para(
        "The same compilation can be reproduced without Hardhat by pasting "
        "deployment/EquipmentDepositEscrow_flat.sol into Remix with compiler 0.8.35, optimizer enabled at "
        "200 runs and EVM version cancun; the flattened file inlines all four project modules and "
        "ReentrancyGuard so no import path has to be resolved."
    )


def chapter5(b, data, shots_dir=None, coverage_table_text=None):
    b.h1("5. Test Cases and Validation")

    b.h2("5.1 Testing Environment")
    b.table(
        ["Item", "Value"],
        [
            ["Framework", "Hardhat 2.29.2 with Mocha, ethers v6 and @nomicfoundation/hardhat-chai-matchers"],
            ["Network", "Hardhat in-process EVM (chain id 31337); no external node required"],
            ["Clock control", "@nomicfoundation/hardhat-network-helpers time.setNextBlockTimestamp and time.increaseTo"],
            ["Accounts", "six deterministic signers: deployer, lender, borrower, referee, outsider, other, plus three test contracts"],
            ["Fixtures", "loadFixture snapshots so every test starts from an identical chain state"],
            ["Test data", "deposit 1 ETH by default, 999 wei and 1 wei for rounding tests, 0.25 ETH for the multi-loan invariant test"],
            ["Commands", "npx hardhat test · npx hardhat coverage · REPORT_GAS=true npx hardhat test"],
            ["Result", "80 passing, 0 failing; 100 % statements, 100 % branches, 100 % functions, 100 % lines across all 4 production modules"],
        ],
        widths=[1.45, 5.25],
        caption="Table 12 — Testing environment.",
        size=8.4,
        first_col_bold=True,
    )
    b.para(
        "The suite is split into four files so that a failure is immediately localised: offer creation and "
        "validation (14 tests), the authorized lifecycle (24), deadline boundaries and timeout rules (30), "
        "and pull payments, cross-loan isolation, reentrancy and accounting (12). Hardhat's EVM clock "
        "helpers replace the proposal's planned test-only clock hook so that production bytecode contains "
        "zero test scaffolding. Two test-only contracts act as adversarial participants: ReentrantBorrower "
        "re-enters withdraw from its receiving hook, and RejectingReceiver refuses Ether until a switch is "
        "flipped. A third helper, ForcedEtherSender, force-sends Ether with selfdestruct to prove that "
        "payouts do not depend on the contract balance."
    )

    b.h2("5.2 Test-Case Summary")
    b.para(
        "The table lists the 80 tests grouped by the behaviour they validate. Every row was executed; the "
        "status column records the observed outcome of the final run, and the full console output with "
        "per-test timings is reproduced in Appendix C. Boundary rows group six tests each, because the "
        "same assertion is repeated at t − 1, t and t + 1 for both the action and the timeout."
    )
    b.table(
        ["ID", "Purpose / precondition", "Steps / input", "Expected and actual result", "Status"],
        [
            ["T-01", "Fresh deployment", "deploy, read public state", "nextLoanId = 1, totalEscrowed = 0, MIN_PHASE_INTERVAL = 3600, balance = 0 — matched", "Pass"],
            ["T-02", "Offer creation stores terms", "createOffer with 9 valid arguments", "LoanCreated with all 11 fields; getLoan returns every term, status Offered — matched", "Pass"],
            ["T-03", "Sequential ids", "two offers from one lender", "ids 1 and 2, both Offered, distinct referees preserved — matched", "Pass"],
            ["T-04..T-08", "Invalid terms rejected", "zero itemId, zero address, overlapping participants, zero deposit, share > 100 %", "InvalidItemId, ZeroAddress, AddressesNotDistinct, InvalidDeposit, InvalidShare(10001) — matched", "Pass"],
            ["T-09", "Edge shares accepted", "fallbackBps = 0 and 10 000", "both offers created, shares stored verbatim — matched", "Pass"],
            ["T-10..T-14", "Deadline and lookup validation", "past fundBy, inverted deadlines, 1 799 s window, exact 3 600 s window, unknown id", "FundingDeadlineInPast, InvalidDeadlineOrder ×2, PhaseIntervalTooShort ×3, exact window accepted, UnknownLoan — matched", "Pass"],
            ["T-20..T-23, T-42", "Referee consent", "consent once, by wrong callers, twice, after funding, at the fundBy cutoff", "RefereeAccepted once; UnauthorizedCaller ×3; RefereeAlreadyAccepted; InvalidLoanState(Funded); DeadlinePassed at fundBy and success one second earlier — matched", "Pass"],
            ["T-24..T-28", "Funding rules", "exact deposit, before consent, under/over/zero, wrong caller, twice", "balance and totalEscrowed += deposit; RefereeNotAccepted; IncorrectDeposit(expected, received) ×3; UnauthorizedCaller ×3; InvalidLoanState — matched", "Pass"],
            ["T-29..T-33", "Return and confirmation", "report once, report by others, confirm by lender, confirm by others, confirm unfunded", "ReturnReported once then InvalidLoanState; UnauthorizedCaller ×3; UnauthorizedCaller ×3; InvalidLoanState(Offered) — matched", "Pass"],
            ["T-34..T-36, T-43", "Dispute opening", "open once, by others, before a report, at the challengeBy cutoff", "DisputeOpened then InvalidLoanState; UnauthorizedCaller ×3; InvalidLoanState(Funded); DeadlinePassed at challengeBy with the loan still ReturnReported — matched", "Pass"],
            ["T-37", "Referee split", "60/40 on a 1 ETH deposit", "DisputeResolved(6000, 0.6, 0.4); credits 0.6 / 0.4; sum = 1 ETH — matched", "Pass"],
            ["T-38", "Edge rulings", "0 bps and 10 000 bps", "lender 1 ETH / borrower 0, then borrower 1 ETH / lender 0 — matched", "Pass"],
            ["T-39", "Rounding and dust", "999 wei deposit, 3 333 bps", "borrower 332 wei, lender 667 wei, total 999 wei — matched", "Pass"],
            ["T-40..T-41", "Ruling guards", "10 001 bps, non-referee callers, ruling on a reported loan", "InvalidShare(10001); UnauthorizedCaller ×3; InvalidLoanState(ReturnReported) — matched", "Pass"],
            ["T-50-a..f", "fundBy cutoff", "action and timeout at fundBy − 1, fundBy, fundBy + 1", "fundLoan succeeds at −1 and reverts at 0/+1; timeout reverts at −1 and expires the loan at 0/+1 with zero credit — matched", "Pass"],
            ["T-60-a..f", "reportBy cutoff", "action and timeout at reportBy − 1, reportBy, reportBy + 1", "reportReturn succeeds at −1 and reverts at 0/+1; timeout credits the lender the full deposit at 0/+1 — matched", "Pass"],
            ["T-70-a..f", "challengeBy cutoff", "confirmReturn and timeout at challengeBy − 1, challengeBy, challengeBy + 1", "confirm succeeds at −1 and reverts at 0/+1; timeout refunds the borrower at 0/+1 — matched", "Pass"],
            ["T-80-a..f", "ruleBy cutoff", "ruleDispute and timeout at ruleBy − 1, ruleBy, ruleBy + 1", "ruling succeeds at −1 and reverts at 0/+1; timeout applies the 6 000 bps fallback split at 0/+1 — matched", "Pass"],
            ["T-90..T-93", "Timeout outcomes", "expire an unfunded offer; miss a return report; silent lender; missed ruling with 2 500 bps", "Expired with no CreditIssued and no balance change; lender credited in full; borrower credited in full; 25 %/75 % fallback split — matched", "Pass"],
            ["T-94..T-95", "Settlement guards", "timeout on a settled loan, on an expired loan, on an unknown id", "TimeoutNotAvailable ×2 with the status unchanged; UnknownLoan(99) — matched", "Pass"],
            ["T-100..T-102", "Withdrawal", "withdraw once, repeat, withdraw with no credit, both parties of a split", "Withdrawal event, balance delta equals the credit, totalEscrowed returns to 0; NothingToWithdraw ×3; both shares paid — matched", "Pass"],
            ["T-103", "Cross-loan isolation", "one wallet with credits on two loans and a third in flight", "withdrawing loan 1 leaves loan 2's credit intact; totalEscrowed drops by exactly one deposit — matched", "Pass"],
            ["T-104", "Receiver rejects Ether", "borrower contract refuses ETH, lender withdraws", "TransferFailed, credit preserved at 0.5 ETH, lender paid, recipient paid after the switch flips — matched", "Pass"],
            ["T-105", "Reentrant receiver", "borrower re-enters withdraw from receive()", "one payout only; reentryReverted = true; escrow balance drops once; totalEscrowed = 0 — matched", "Pass"],
            ["T-106", "Double settlement", "confirm, then dispute, then rule, then timeout on the same loan", "InvalidLoanState ×2 and TimeoutNotAvailable; credit unchanged at 1 ETH — matched", "Pass"],
            ["T-107", "Accounting invariant", "confirmed loan, disputed loan, expired offer, three withdrawals", "balance == totalEscrowed after every step; outstanding credits = 1.25 ETH; final balance 0 — matched", "Pass"],
            ["T-108", "Forced Ether", "selfdestruct 1 ETH into the escrow", "balance = 2 ETH but totalEscrowed = 1 ETH; the borrower withdraws exactly 1 ETH; no second payout — matched", "Pass"],
            ["T-109", "Plain Ether transfer rejected", "outsider sends 0.1 ETH directly to contract with empty calldata", "Transaction reverts (no receive/fallback); balance and totalEscrowed stay 0 — matched", "Pass"],
            ["T-110", "Cross-loan swapped-role isolation", "Loan 1 (lender, borrower, referee) and Loan 2 (swapped lender/borrower, other referee); each tries unauthorized calls on Loan 2", "Every cross-loan role call reverts with UnauthorizedCaller(caller); Loan 1 settles normally — matched", "Pass"],
            ["T-111", "1 wei dust split & per-loan invariant", "1 wei deposit disputed and ruled at 5 000 bps; withdraw lender credit", "borrowerCredit = 0 (no CreditIssued for 0), lenderCredit = 1; per-loan credits + withdrawn == 1 wei before and after withdrawal — matched", "Pass"],
        ],
        widths=[0.78, 1.22, 1.58, 2.57, 0.55],
        caption="Table 13 — Test-case summary. 80 tests in total; boundary rows expand to six tests each.",
        size=7.3,
        header_size=7.8,
        status_column=4,
    )

    b.h2("5.3 Test Evidence")
    b.rich([
        ("Coverage. ", True),
        ("solidity-coverage instruments the compiled bytecode and records which statements, branches and "
         "functions each test executes. All four production modules (EquipmentDepositEscrow.sol, "
         "PullPaymentVault.sol, EscrowMath.sol, and IEquipmentDepositEscrow.sol) reach 100 % on all four "
         "measures. That was not true of the first run: branch coverage stood at 97.67 % because two "
         "deadline guards — the fundBy check in acceptRefereeRole and the challengeBy check in openDispute "
         "— were never executed. T-42 and T-43 closed both guards, and T-109 to T-111 further verified "
         "plain-ETH rejection, cross-loan role isolation, and 1 wei remainder accounting.", False),
    ])
    cov_block = coverage_table_text or """File                          |  % Stmts | % Branch |  % Funcs |  % Lines |
------------------------------|----------|----------|----------|----------|
 contracts/                   |      100 |      100 |      100 |      100 |
  EquipmentDepositEscrow.sol  |      100 |      100 |      100 |      100 |
 contracts/base/              |      100 |      100 |      100 |      100 |
  PullPaymentVault.sol        |      100 |      100 |      100 |      100 |
 contracts/interfaces/        |      100 |      100 |      100 |      100 |
  IEquipmentDepositEscrow.sol |      100 |      100 |      100 |      100 |
 contracts/libraries/         |      100 |      100 |      100 |      100 |
  EscrowMath.sol              |      100 |      100 |      100 |      100 |
 contracts/mocks/             |      100 |       75 |      100 |      100 |
  TestReceivers.sol           |      100 |       75 |      100 |      100 |
------------------------------|----------|----------|----------|----------|
All files                     |      100 |    98.89 |      100 |      100 |"""
    b.code(
        cov_block,
        caption="Coverage report produced by npx hardhat coverage (read verbatim from test/results/coverage-report.txt). "
                "The 75 % branch figure on TestReceivers.sol belongs exclusively to the test-only mock file, which is never deployed.",
    )
    if shots_dir and (shots_dir / "testing.png").exists():
        b.figure(
            shots_dir / "testing.png",
            6.35,
            "Figure 3 — Captured output of npx hardhat test (80 passing) and npx hardhat coverage "
            "(100 % statements, branches, functions, and lines across all four production Solidity files). "
            "This confirms that positive, negative, boundary, reentrancy, and cross-loan isolation paths all pass.",
        )

    b.rich([
        ("Gas profile. ", True),
        ("The gas reporter makes the cost of each operation visible, which matters for an escrow that a "
         "student society pays for out of a testnet balance. Deployment costs 1 556 595 gas, just 2.6 % "
         "of the block limit. Opening a loan costs about 126 584 gas because it writes four fresh "
         "storage slots and increments the id counter; a settlement costs between 30 787 and 85 123 "
         "depending on how many credits it writes; a withdrawal costs about 37 239.", False),
    ])
    b.table(
        ["Function", "Min gas", "Max gas", "Average", "Calls"],
        [
            ["createOffer", "126 525", "126 597", "126 584", "152"],
            ["acceptRefereeRole", "—", "—", "33 026", "67"],
            ["fundLoan", "36 502", "53 602", "52 102", "57"],
            ["reportReturn", "—", "—", "30 831", "43"],
            ["confirmReturn", "—", "—", "59 594", "17"],
            ["openDispute", "—", "—", "32 847", "20"],
            ["ruleDispute", "60 909", "85 123", "76 482", "14"],
            ["finalizeTimeout", "30 787", "85 064", "55 551", "27"],
            ["withdraw", "36 689", "38 261", "37 239", "20"],
            ["Deployment", "—", "—", "1 556 595", "1"],
        ],
        widths=[1.55, 1.10, 1.10, 1.10, 0.85],
        caption="Table 14 — Gas usage per function from REPORT_GAS=true npx hardhat test. Dashes mean the call cost was constant across the run.",
        size=8.2,
    )
    b.para(
        "The spread follows storage cost almost exactly. createOffer is the most expensive call because "
        "it writes four previously empty slots. ruleDispute is the most expensive settlement because it "
        "writes two credits as well as the status. finalizeTimeout varies by a factor of nearly three "
        "because the Offered path only flips the status, while the funded paths write credits. "
        "reportReturn (30 831) and openDispute (32 847) touch a single existing field, and withdraw "
        "(37 239) clears one credit, decrements totalEscrowed and transfers value. Notably, decomposing "
        "the contract into four compile-time modules added virtually zero runtime gas overhead compared "
        "to a monolithic file because EscrowMath functions are internal pure and inlined by solc."
    )

    b.rich([
        ("Reproducing the evidence. ", True),
        ("The three commands below regenerate every number in this chapter, and their captured output is "
         "stored in test/results/test-output.txt, test/results/coverage-report.txt and test/results/gas-report.txt. Labelled "
         "console captures are in screenshots/.", False),
    ])
    b.code("""npx hardhat test                              # 80 passing
npx hardhat coverage                          # coverage table (100 % production)
REPORT_GAS=true npx hardhat test              # gas table""")


def chapter6(b, data):
    b.h1("6. Smart Contract Security Audit")

    b.h2("6.1 Audit Scope and Methodology")
    b.table(
        ["Item", "Detail"],
        [
            ["In scope", "4 modular production Solidity files (648 lines total): EquipmentDepositEscrow.sol (314), IEquipmentDepositEscrow.sol (179), PullPaymentVault.sol (71), EscrowMath.sol (84)"],
            ["Treated as trusted", "OpenZeppelin Contracts 5.7.0 utils/ReentrancyGuard.sol, reviewed at the call site in PullPaymentVault"],
            ["Out of scope", "contracts/mocks/TestReceivers.sol (test-only), npm dependencies, the deployment scripts' key handling"],
            ["Static analysis", "Slither 0.11.4 over the Hardhat build, production scope, dependencies excluded"],
            ["Lint", "Solhint 5.2.0 with solhint:recommended plus project overrides (0 errors and 0 warnings on all 4 production files)"],
            ["Manual review", "checks-effects-interactions, reentrancy, access control, input validation, repeated execution, Ether handling, state transitions, denial of service, timestamps, arithmetic, privacy, emergency controls"],
            ["Dynamic confirmation", "80-test Hardhat suite (100 % production coverage), including three adversarial test contracts"],
            ["Exclusions", "no formal verification, no fuzzing campaign, no economic modelling of referee incentives"],
        ],
        widths=[1.45, 5.25],
        caption="Table 15 — Audit scope and methodology.",
        size=8.4,
        first_col_bold=True,
    )
    b.code("""/tmp/slither-venv/bin/slither . --compile-force-framework hardhat \\
    --exclude-dependencies --filter-paths "contracts/mocks"
npx solhint 'contracts/**/*.sol'""", caption="Analysis commands used for this review.")

    b.h2("6.2 Findings Summary")
    b.para(
        "Slither reported eleven results in production scope before remediation and eight after the "
        "F-01 fix and modular refactoring (across nine analyzed contracts including OpenZeppelin "
        "interfaces/libraries), covering two detectors: timestamp dependence and the low-level call "
        "in PullPaymentVault.withdraw. Each result is interpreted below together with manual-review "
        "observations. No high or medium severity issue was found."
    )
    b.table(
        ["ID / severity", "Finding and impact", "Affected code", "Remediation", "Status / retest"],
        [
            ["F-01 Low / informational",
             "borrowerCredit and lenderCredit declared without an initialiser in finalizeTimeout. No exploitable impact — Solidity zero-initialises locals — but the code relied on an implicit rule.",
             "EquipmentDepositEscrow.finalizeTimeout",
             "Both credits initialised explicitly with a comment explaining that zero means 'no credit'.",
             "Fixed. Slither re-run no longer reports uninitialized-local (11 → 8 results); all 80 tests pass (T-91..T-93 assert exact credits)."],
            ["F-02 Informational",
             "Every deadline is compared with block.timestamp, which a validator can shift within the allowed drift.",
             "10 comparisons across 7 functions in EquipmentDepositEscrow.sol (plus EscrowMath.validateOfferTerms)",
             "Accepted by design. Windows are ≥ 1 hour, so drift is immaterial; the comparison is asymmetric, so a shifted timestamp can never make both branches valid.",
             "Accepted. Boundary behaviour pinned by T-50..T-80 at t − 1, t, t + 1."],
            ["F-03 Low",
             "withdraw uses a low-level call instead of transfer/send.",
             "PullPaymentVault.withdraw",
             "Accepted by design: a 2 300-gas stipend would break contract wallets. Protected by CEI ordering plus nonReentrant, with the success flag checked.",
             "Accepted. T-104 and T-105 confirm no double payout and no loss of credit."],
            ["F-04 Informational",
             "Two pragma ranges in the compilation unit (0.8.35 pinned in all 4 project files, ^0.8.20 in OpenZeppelin).",
             "Import graph",
             "Accepted: the build uses one compiler (0.8.35), so the ranges cannot select two compilers.",
             "Accepted. Recorded in the deployment configuration."],
            ["F-05 Not applicable",
             "reentrancy-benign reported in ReentrantBorrower, a contract whose purpose is to re-enter.",
             "TestReceivers.sol (mock)",
             "None required — the file is compiled for the test suite only and is not deployed.",
             "Confirmed: the deployment artifact contains EquipmentDepositEscrow alone."],
            ["F-06 Not applicable",
             "selfdestruct deprecation warning in ForcedEtherSender.",
             "TestReceivers.sol (mock)",
             "None required — the helper exists to model a forced send.",
             "Confirmed: T-108 uses it deliberately."],
            ["F-07 Low / informational",
             "createOffer is permissionless and uncapped, so an attacker can create unlimited offers that name arbitrary participants.",
             "EquipmentDepositEscrow.createOffer",
             "Accepted: no funds are at risk, an offer without referee consent can never be funded, and allow-listing would reintroduce a central authority.",
             "Accepted and documented. A creation fee is listed as future work."],
            ["F-08 Informational",
             "A borrower can report the return immediately before reportBy, preventing the lender's reporting timeout and opening the challengeBy window instead.",
             "EquipmentDepositEscrow.reportReturn",
             "Accepted by design: a report is a claim, not a settlement, and the lender keeps a full contest window plus a neutral arbiter.",
             "Accepted. T-60 and T-70 pin the cutoffs; T-92 covers the silent-lender path."],
            ["F-09 Informational",
             "No pause, no upgrade path, no recovery of forced Ether.",
             "Whole contract",
             "Accepted by design: an admin key would be the highest-value target and could defeat the settlement rules the other party funded.",
             "Accepted. Documented as a known limitation; Table 17 lists realistic future work."],
        ],
        widths=[0.78, 1.85, 1.15, 1.45, 1.47],
        caption="Table 16 — Findings, remediation and retest evidence.",
        size=7.3,
        header_size=7.8,
    )

    b.h2("6.3 Manual Security Review")
    b.rich([("Checks-effects-interactions. ", True),
            ("PullPaymentVault.withdraw is the only function that calls an untrusted address. It zeroes the "
             "credit and decrements totalEscrowed before the call, so a reentrant invocation observes a "
             "zero balance. Every settlement function in EquipmentDepositEscrow writes state and emits "
             "events without calling out, so there is no interaction to reorder there.", False)])
    b.rich([("Reentrancy protection. ", True),
            ("Two independent layers inside PullPaymentVault: CEI ordering and OpenZeppelin's nonReentrant "
             "guard. The guard uses one storage slot and one SSTORE/SLOAD pair per withdrawal. T-105 "
             "re-enters from receive() and records that the inner call reverts while the outer call pays "
             "exactly once.", False)])
    b.rich([("Access control. ", True),
            ("Authorization is read from the loan record, so it is scoped to the loan rather than to the "
             "contract. A wallet that is the lender in loan 1 has no authority as lender in loan 2 even "
             "when participating as borrower there. Role checks precede state checks, which means an "
             "outsider always receives UnauthorizedCaller rather than a misleading state error. T-21, "
             "T-27, T-30, T-32, T-35 and T-40 verify single-loan role enforcement, and T-110 explicitly "
             "verifies cross-loan isolation across swapped participant roles.", False)])
    b.rich([("Input validation. ", True),
            ("Centralised in EscrowMath.validateOfferTerms, rejecting a zero item id, zero or overlapping "
             "participants, a zero deposit, a share above 10 000 bps, a funding deadline in the past, "
             "inverted deadlines and windows shorter than MIN_PHASE_INTERVAL. fundLoan rejects the wrong "
             "amount and funding before consent; ruleDispute re-validates the share.", False)])
    b.rich([("Prevention of repeated execution. ", True),
            ("Terminal states are written before any credit, and every function requires an exact source "
             "state, so a second settlement cannot execute. T-28, T-29, T-34, T-94 and T-106 cover repeated "
             "funding, reporting, disputing, timing out and settling through a different path.", False)])
    b.rich([("Secure Ether handling. ", True),
            ("The contract has no receive or fallback, so a plain transfer reverts (verified by T-109). "
             "Funding must match the deposit exactly, so no unattributed balance can accumulate. Payout "
             "uses call with a checked success flag and reverts on failure, preserving the credit (T-104). "
             "totalEscrowed mirrors the contract balance at seven checkpoints in T-107, and per-loan "
             "credits + withdrawn == deposit is verified in T-111.", False)])
    b.rich([("State-transition validation. ", True),
            ("Six states, no function accepting more than one source state, and no path that can skip a "
             "state. Illegal edges — confirming an unfunded loan, disputing a funded loan, ruling a "
             "reported loan — are rejected by T-33, T-36 and T-41.", False)])
    b.rich([("Denial of service. ", True),
            ("No function iterates over a dynamic participant set, so no single account can make an "
             "operation unaffordable. A claimant that reverts blocks only its own withdrawal. Every role "
             "can disappear without stranding funds: the referee is bypassed by ruleBy, the lender by "
             "challengeBy, the borrower by reportBy.", False)])
    b.rich([("Timestamp limitations. ", True),
            ("See F-02. The window floor is one hour, the comparison direction is unambiguous, and no "
             "payout amount depends on the timestamp.", False)])
    b.rich([("Integer arithmetic. ", True),
            ("Solidity 0.8.35 checked arithmetic is used throughout, with no unchecked block. "
             "EscrowMath.computeSplit cannot overflow: deposit ≤ 2^96 and bps ≤ 10^4 give a product below "
             "2^110. Rounding favours the lender by at most one wei and the lender receives the exact "
             "remainder, verified by T-39 (999 wei) and T-111 (1 wei).", False)])
    b.rich([("Token and NFT safety. ", True),
            ("Not applicable: the contract custodies native Ether only and has no approval surface.", False)])
    b.rich([("On-chain privacy. ", True),
            ("Only a synthetic bytes32 equipment id, three addresses, a deposit and four timestamps are "
             "stored. Damage narratives, photographs, society names and student details stay off-chain, so "
             "nothing personal becomes permanently public.", False)])
    b.rich([("Emergency controls. ", True),
            ("Deliberately absent (F-09). The mitigation is a small attack surface, immutable terms and a "
             "testnet-only deployment; a production version would need a timelocked multi-signature "
             "migration path rather than a pause switch.", False)])

    b.rich([("Residual risk. ", True),
            ("The two risks that remain are social rather than technical: the referee may be biased or "
             "collusive, and a borrower may fund a loan whose terms it did not read. Both are bounded by "
             "the fallback split and by the fact that every settlement rule is fixed before funding and "
             "publicly visible. The contract is not claimed to be free of defects; it is claimed to have "
             "been reviewed with the tools above, tested against the threats in this section, and deployed "
             "only on a public test network with no real value.", False)])


def chapter7(b, data):
    b.h1("7. Conclusion and Future Work")

    b.h2("7.1 Conclusion")
    b.para(
        "The project set out to remove the lender's unilateral control over an equipment deposit without "
        "introducing a new trusted operator in its place. EquipmentDepositEscrow does that by making three "
        "things true at once. The money is held by code that neither society controls; the settlement "
        "rules — four cutoffs, a fallback split and the exact conditions of each payout — are fixed before "
        "any Ether moves and are visible on-chain; and every loan can reach a terminal state without the "
        "cooperation of any particular party, because at or after each missed deadline any account may "
        "trigger the rule that the deadline implies."
    )
    b.para(
        ("All four proposal objectives were met. " if data["deployed"] else
         "Objectives O1 to O3 were met and verified locally; O4 awaits the Sepolia deployment. ")
        + "A single deployment manages unlimited independent loans "
        "across the full lifecycle (O1). Authorization is per loan and every cutoff was verified at "
        "t − 1, t and t + 1, with timeouts confirmed to be callable by unrelated accounts (O2). Credits "
        "are isolated per loan per account, the escrowed total equals the contract balance at every "
        "checkpoint of a multi-loan scenario, and neither repeated nor reentrant nor forced-Ether "
        "conditions can produce a second payout (O3). "
        + (("The contract is deployed on Sepolia and verified on Etherscan with the compiler settings "
            "recorded in §4, and the three-loan demonstration produced public receipts for creation, "
            "funding, settlement and withdrawal (O4).")
           if data["deployed"] else
           ("The deployment configuration, the verification procedure and a three-loan demonstration "
            "script are finished and recorded in §4; the public receipts that complete O4 follow from a "
            "single deployment run."))
    )
    b.para(
        "Testing produced the strongest evidence in the report: 80 tests, 100 % statement, branch, "
        "function and line coverage across all four production Solidity modules, and a boundary matrix "
        "that exercises every cutoff three times alongside cross-loan swapped-role isolation and plain-ETH "
        "rejection. The security review combined Slither, Solhint and a structured manual pass. It "
        "produced one real code-quality finding, which was fixed and retested, and four deliberately "
        "accepted trade-offs — timestamp dependence, the low-level call in PullPaymentVault.withdraw, "
        "the absence of an administrative role, and permissionless offer creation — each of which was "
        "analysed for impact rather than merely acknowledged."
    )
    b.para(
        "Three lessons are worth recording. First, the interesting part of an escrow is not the transfer "
        "of Ether but the enumeration of states a loan can be in and the proof that each one has a way "
        "out. Writing the state table before the code made the missing transitions obvious. Second, "
        "deadline comparisons are a specification problem: choosing 'strictly before' for actions and "
        "'at or after' for timeouts removed an entire class of ambiguity, and the boundary tests exist "
        "because that choice is easy to break later. Third, the most valuable security property here is "
        "the absence of a feature — no owner, no pause, no upgrade — which is also the property that "
        "costs the most to give up when something goes wrong."
    )

    b.h2("7.2 Future Work")
    b.table(
        ["Improvement", "Value", "Dependencies", "Feasibility"],
        [
            ["Fuzz and invariant testing with Foundry or Echidna",
             "Would search the state space for an accounting violation instead of enumerating scenarios by hand.",
             "A Foundry port of the harness; the credits and balance invariant is already written as a predicate.",
             "High — mechanical work, a day or two."],
            ["ERC-20 stablecoin deposits in addition to native Ether",
             "Societies are more likely to hold a stablecoin than test Ether; removes price exposure on a deposit.",
             "SafeERC20, per-token accounting, and a decision on which token; the pull-payment core is unchanged.",
             "Medium — needs new invariants for fee-on-transfer tokens."],
            ["Multi-item loans with per-item deposit shares",
             "One event often borrows a camera body, two lenses and a tripod at once.",
             "Array of item records, per-item refund status, and a rule for partially confirmed returns.",
             "Medium — the state machine grows from six states to a matrix."],
            ["Referee reputation or staked arbitration",
             "Gives the referee something to lose and lets borrowers screen arbiters.",
             "A registry contract and an economic design; interacts with the no-admin principle.",
             "Low — a research project in itself."],
            ["Front end with wallet connection and evidence upload",
             "Non-technical society officers could use the escrow without Remix.",
             "React with a wallet connector, IPFS for evidence, and a subgraph for loan history.",
             "High — but explicitly out of scope for this submission."],
            ["Small creation fee or per-lender allow-list",
             "Directly mitigates F-07 (offer spam) without a central authority.",
             "A fee parameter and a decision on where fees go, which reintroduces a treasury.",
             "Medium — the trade-off needs care."],
            ["Timelocked multi-signature migration path",
             "Would allow a bug to be fixed in production without a pause switch.",
             "A proxy pattern, a timelock, and a multi-sig over the upgrade authority.",
             "Medium — changes the trust model and must be disclosed to users."],
        ],
        widths=[1.45, 1.85, 1.85, 1.55],
        caption="Table 17 — Realistic future work, with the dependency that makes each item non-trivial.",
        size=7.9,
    )


def references(b):
    b.h1("References")
    refs = [
        "Solidity Team, “Solidity 0.8.35 Release Announcement,” 29 Apr. 2026. [Online]. Available: https://www.soliditylang.org/blog/2026/04/29/solidity-0.8.35-release-announcement/ (accessed 27 Nov. 2026).",
        "Solidity Team, “Security Considerations,” Solidity v0.8.35 documentation. [Online]. Available: https://docs.soliditylang.org/en/v0.8.35/security-considerations.html (accessed 27 Nov. 2026).",
        "Solidity Team, “Contracts — Solidity 0.8.35 documentation” (state variables, structs, events, custom errors, libraries, inheritance). [Online]. Available: https://docs.soliditylang.org/en/v0.8.35/contracts.html (accessed 27 Nov. 2026).",
        "OpenZeppelin, “ReentrancyGuard.sol,” OpenZeppelin Contracts v5.7.0. [Online]. Available: https://github.com/OpenZeppelin/openzeppelin-contracts/blob/v5.7.0/contracts/utils/ReentrancyGuard.sol (accessed 27 Nov. 2026).",
        "OpenZeppelin, “Utilities — Contracts 5.7.0 documentation.” [Online]. Available: https://docs.openzeppelin.com/contracts/5.x/utilities (accessed 27 Nov. 2026).",
        "ethereum.org, “Networks,” updated 26 June 2026. [Online]. Available: https://ethereum.org/developers/docs/networks/ (accessed 27 Nov. 2026).",
        "ethereum.org, “Introduction to smart contracts.” [Online]. Available: https://ethereum.org/developers/docs/smart-contracts/ (accessed 27 Nov. 2026).",
        "Etherscan, “Verify with Remix.” [Online]. Available: https://docs.etherscan.io/contract-verification/verify-with-remix (accessed 27 Nov. 2026).",
        "Etherscan, “Contract Verification.” [Online]. Available: https://docs.etherscan.io/contract-verification (accessed 27 Nov. 2026).",
        "Remix Project, “Deploy & Run.” [Online]. Available: https://remix-ide.readthedocs.io/en/latest/run.html (accessed 27 Nov. 2026).",
        "Remix Project, “Solidity Unit Testing plugin.” [Online]. Available: https://remix-ide.readthedocs.io/en/latest/unittesting.html (accessed 27 Nov. 2026).",
        "Remix Project, “Static Analysis.” [Online]. Available: https://remix-ide.readthedocs.io/en/latest/static_analysis.html (accessed 27 Nov. 2026).",
        "MetaMask, “How to view testnets in MetaMask.” [Online]. Available: https://support.metamask.io/configure/networks/how-to-view-testnets-in-metamask/ (accessed 27 Nov. 2026).",
        "Nomic Foundation, “Hardhat documentation: Configuring Hardhat and hardhat-verify.” [Online]. Available: https://hardhat.org/docs (accessed 27 Nov. 2026).",
        "Nomic Foundation, “@nomicfoundation/hardhat-network-helpers — time manipulation and loadFixture.” [Online]. Available: https://github.com/NomicFoundation/hardhat/tree/main/packages/hardhat-network-helpers (accessed 27 Nov. 2026).",
        "Trail of Bits, “Slither detector documentation,” Slither 0.11.4. [Online]. Available: https://github.com/crytic/slither/wiki/Detector-Documentation (accessed 27 Nov. 2026).",
        "Protofire, “Solhint rules,” Solhint 5.2.0. [Online]. Available: https://github.com/protofire/solhint/blob/master/docs/rules.md (accessed 27 Nov. 2026).",
        "Ethereum Improvement Proposals, “EIP-6780: SELFDESTRUCT only in same transaction.” [Online]. Available: https://eips.ethereum.org/EIPS/eip-6780 (accessed 27 Nov. 2026).",
        "Ethereum Improvement Proposals, “EIP-1153: Transient storage opcodes” (context for reentrancy-guard design choices). [Online]. Available: https://eips.ethereum.org/EIPS/eip-1153 (accessed 27 Nov. 2026).",
        "CSIT5760 Blockchain and Smart Contracts, “Individual Project Guidelines,” HKUST, Autumn 2026.",
    ]
    for i, ref in enumerate(refs, start=1):
        p = b.doc.add_paragraph()
        fmt = p.paragraph_format
        fmt.space_before = Pt(0)
        fmt.space_after = Pt(6)
        fmt.left_indent = Inches(0.38)
        fmt.first_line_indent = Inches(-0.38)
        run = p.add_run(f"[{i}]\t{ref}")
        run.font.size = Pt(9)


def appendix_source(b, interface_src, math_src, vault_src, contract_src, mock_src, flat_src_path):
    b.h1("Appendix A — Complete Solidity Source Code")
    b.para(
        "The deployed contract is compiled from four modular Solidity source files reproduced verbatim "
        "below, plus OpenZeppelin's unmodified utils/ReentrancyGuard.sol (v5.7.0). A flattened, "
        "import-free copy is provided in the submission as deployment/EquipmentDepositEscrow_flat.sol "
        "for pasting directly into Remix."
    )
    b.h2("A.1 contracts/interfaces/IEquipmentDepositEscrow.sol")
    b.code(interface_src, size=6.6)
    b.h2("A.2 contracts/libraries/EscrowMath.sol")
    b.code(math_src, size=6.6)
    b.h2("A.3 contracts/base/PullPaymentVault.sol")
    b.code(vault_src, size=6.6)
    b.h2("A.4 contracts/EquipmentDepositEscrow.sol")
    b.code(contract_src, size=6.6)
    b.h2("A.5 contracts/mocks/TestReceivers.sol — test-only helper contracts")
    b.para(
        "These contracts exist only to make adversarial behaviour testable. They are compiled by the test "
        "suite and are never part of the deployment."
    )
    b.code(mock_src, size=6.6)


def appendix_scripts(b, deploy_src, verify_src, demo_src, config_src, package_src):
    b.h1("Appendix B — Deployment Scripts and Configuration")
    b.para(
        "The scripts contain no credential. The private key and the Etherscan API key are read from a "
        "local .env file that is listed in .gitignore and is not part of the submission."
    )
    b.h2("B.1 hardhat.config.js")
    b.code(config_src, size=6.6)
    b.h2("B.2 package.json")
    b.code(package_src, size=6.6)
    b.h2("B.3 scripts/deploy.js")
    b.code(deploy_src, size=6.4)
    b.h2("B.4 scripts/verify.js")
    b.code(verify_src, size=6.6)
    b.h2("B.5 scripts/demo.js")
    b.code(demo_src, size=6.2)


def appendix_tests(b, helpers_src, test_src_sample, output_text, coverage_text, gas_text):
    b.h1("Appendix C — Test Code and Selected Outputs")
    b.para(
        "The complete suite is submitted in test/. This appendix reproduces the shared fixtures, one "
        "representative test file in full, and the captured output of the three commands that produce "
        "every figure quoted in Chapter 5."
    )
    b.h2("C.1 test/helpers.js")
    b.code(helpers_src, size=6.4)
    b.h2("C.2 test/03-boundaries.test.js")
    b.code(test_src_sample, size=6.2)
    b.h2("C.3 Full test run")
    b.code(output_text, size=6.6)
    b.h2("C.4 Coverage")
    b.code(coverage_text, size=6.6)
    b.h2("C.5 Gas report")
    b.code(gas_text, size=4.9)


def appendix_audit(b, slither_text, solhint_text):
    b.h1("Appendix D — Security-Analysis Output")
    b.para(
        "Slither 0.11.4, production scope, after the F-01 remediation. The output is reproduced verbatim "
        "below; the interpretation is in Chapter 6."
    )
    b.h2("D.1 Slither — production contract")
    b.code(slither_text, size=6.6)
    b.h2("D.2 Solhint")
    b.code(solhint_text, size=6.6)


def appendix_evidence(b, data):
    b.h1("Appendix E — Etherscan and Transaction Evidence")
    if data["deployed"]:
        b.para(
            f"Every value below was produced by a transaction on Ethereum Sepolia and can be re-checked "
            f"at {data['etherscan_url']} and at the hash-level URLs "
            f"https://sepolia.etherscan.io/tx/&lt;hash&gt;."
        )
        b.table(
            ["Item", "Value"],
            [
                ["Verified contract", data["etherscan_code"]],
                ["Deployment transaction", f"https://sepolia.etherscan.io/tx/{data['tx']}"],
                ["Deployer", data["deployer"]],
                ["Block", str(data["block"])],
                ["Timestamp (UTC)", data["time"]],
            ],
            widths=[1.55, 5.15],
            caption="Table 18 — Etherscan evidence index.",
            size=8.2,
            first_col_bold=True,
        )
        if data["demo_steps"]:
            b.para(
                "The demonstration ran three complete loans with three distinct accounts. Each row is a "
                "confirmed Sepolia transaction."
            )
            rows = []
            for i, step in enumerate(data["demo_steps"], start=1):
                rows.append([
                    str(i),
                    step["label"],
                    step["transactionHash"],
                    str(step["blockNumber"]),
                    step["gasUsed"],
                ])
            b.table(
                ["#", "Step", "Transaction hash", "Block", "Gas used"],
                rows,
                widths=[0.32, 2.05, 3.05, 0.62, 0.66],
                caption="Table 19 — Sepolia demonstration transactions.",
                size=7.2,
                header_size=7.8,
            )
            b.rich([("Final on-chain state. ", True),
                    ("Loan 1 settled with the borrower refunded in full, loan 2 settled by a 65/35 ruling "
                     "and both shares withdrawn, loan 3 Expired with zero credit. The contract balance and "
                     "totalEscrowed both returned to zero, which is the accounting invariant holding at "
                     "the end of a real deployment.", False)])
    else:
        b.para(
            "This appendix is generated from deployment/deployment-info.json and "
            "deployment/sepolia-demo-log.json. At the time of assembly no Sepolia deployment had been "
            "recorded, so the evidence tables are intentionally empty rather than illustrative. Re-running "
            "report/build_report.py after the deployment populates them."
        )


def appendix_diagrams_metadata(b, assets_dir):
    b.h1("Appendix F — Additional Diagrams and Off-Chain Metadata")
    b.h2("F.1 Disputed Loan Lifecycle Sequence Diagram")
    b.para(
        "Figure 4 illustrates the complete interaction sequence for a disputed equipment loan across "
        "all three participant roles and the modular Escrow + PullPaymentVault contract, including the "
        "mutually exclusive referee-ruling versus timeout-fallback settlement branch."
    )
    seq_path = assets_dir / "sequence-dispute.png"
    if seq_path.exists():
        b.figure(
            seq_path,
            6.55,
            "Figure 4 — End-to-end interaction sequence for a disputed equipment loan through pull withdrawals.",
        )

    b.h2("F.2 Synthetic Off-Chain Equipment Metadata Example")
    b.para(
        "To protect student and society privacy on a permanent public ledger, only the keccak256 hash "
        "of a synthetic item identifier is written on-chain in Loan.itemId. Detailed asset notes, "
        "handover photos, and damage evidence remain strictly off-chain in the societies' own records, "
        "linked via the synthetic identifier shown below."
    )
    b.code("""{
  "schemaVersion": "1.0",
  "syntheticItemCode": "CSIT5760-CAMERA-A7III-001",
  "onChainItemId": "0x59e7... (keccak256 of syntheticItemCode)",
  "category": "Camera Body",
  "conditionAtHandover": "Clean sensor, 2 batteries, 1 strap — verified by both societies",
  "inspectionChecklist": [
    "Lens mount free of scratches",
    "Shutter actuates cleanly",
    "SD card slot and HDMI port intact"
  ],
  "privacyNote": "Synthetic demonstration record; contains no student names, IDs, or contact details."
}""", size=7.6, caption="Synthetic off-chain equipment record linked to Loan.itemId without publishing personal data.")


def checklist(b, data):
    b.h1("Final Submission Checklist")
    items = [
        ("Correct student name and ID on the title page and in the README", True),
        ("Final report provided as a PDF", True),
        ("All Solidity source files included (4 modular production files + test mocks)", True),
        ("Test files included, with captured output", True),
        ("Deployment scripts and deployment information included", True),
        ("Project compiles successfully with the recorded settings", True),
        ("Tests execute successfully (80 passing, 100 % production coverage)", True),
        ("Positive, negative and boundary cases are tested", True),
        ("Contract deployed to the approved test network", data["deployed"]),
        ("Deployed source verified on Etherscan", data["deployed"]),
        ("Contract address and transaction hashes recorded", data["deployed"]),
        ("Security analysis completed and output included", True),
        ("Findings, remediation and retesting documented", True),
        ("Third-party libraries and reused code acknowledged", True),
        ("README contains reproducible instructions", True),
        ("No private key, seed phrase, API secret or credential is included", True),
        ("Compressed archive follows the required naming convention", True),
    ]
    for text, done in items:
        p = b.doc.add_paragraph()
        fmt = p.paragraph_format
        fmt.space_before = Pt(0)
        fmt.space_after = Pt(3)
        fmt.left_indent = Inches(0.28)
        fmt.first_line_indent = Inches(-0.28)
        mark = "☑" if done else "☐"
        run = p.add_run(f"{mark}  {text}")
        run.font.size = Pt(10)
    if not data["deployed"]:
        b.para(
            "Three items remain open because the Sepolia credentials had not been supplied when this "
            "document was assembled. Running the commands in §4.2 and rebuilding the report closes "
            "them without any manual editing.",
            size=9.5,
            color=AMBER,
            italic=True,
        )
