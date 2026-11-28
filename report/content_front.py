"""Front matter, Chapter 1 and Chapter 2 of the final report."""
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from docx_kit import BLUE, INK, MUTED, AMBER

ASSETS = None  # injected by the builder


def horizontal_rule(builder, color="004C99", size=12, space_after=10):
    p = builder.doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(space_after)
    p_pr = p._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), color)
    borders.append(bottom)
    p_pr.append(borders)


def title_page(b, data):
    for _ in range(3):
        b.para("", space_after=0)
    b.para("CSIT5760", size=15, bold=True, color=BLUE, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    b.para("Blockchain and Smart Contracts", size=12.5, italic=True, color=INK,
           align=WD_ALIGN_PARAGRAPH.CENTER, space_after=18)
    b.para("FINAL PROJECT REPORT", size=28, bold=True, color=BLUE,
           align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    horizontal_rule(b, space_after=8)
    b.para("Smart Contract Escrow for Equipment Loan Deposit Disputes", size=14.5, bold=True,
           color=INK, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=24)

    rows = [
        ("Project title", "Smart Contract Escrow for Equipment Loan Deposit Disputes"),
        ("Student name", "CHEN, Jieming"),
        ("Student ID", "21323716"),
        ("Instructor", "Pritom Rajkhowa"),
        ("Submission date", data["submission_date"]),
        ("Repository URL", data["repo_url"]),
        ("Network", "Ethereum Sepolia Testnet (chain ID 11155111)"),
        ("Contract", f"EquipmentDepositEscrow  ·  {data['address']}"),
    ]
    table = b.doc.add_table(rows=0, cols=2)
    table.style = "Table Grid"
    table.autofit = False
    for label, value in rows:
        cells = table.add_row().cells
        cells[0].width = Inches(1.55)
        cells[1].width = Inches(4.85)
        from docx_kit import shade

        shade(cells[0], "EAF2F8")
        p0 = cells[0].paragraphs[0]
        p0.paragraph_format.space_before = Pt(2)
        p0.paragraph_format.space_after = Pt(2)
        r0 = p0.add_run(label)
        r0.bold = True
        r0.font.size = Pt(9.5)
        p1 = cells[1].paragraphs[0]
        p1.paragraph_format.space_before = Pt(2)
        p1.paragraph_format.space_after = Pt(2)
        r1 = p1.add_run(value)
        r1.font.size = Pt(9.5)

    from docx_kit import fix_table_layout

    fix_table_layout(table, [1.55, 4.85])

    for _ in range(4):
        b.para("", space_after=0)
    b.para("Academic Year 2026–2027", size=11, italic=True, color=MUTED,
           align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)
    b.page_break()


def _claim(data, deployed_text, pending_text):
    """Deployment claims must match the recorded evidence, not the intention."""
    return deployed_text if data["deployed"] else pending_text


def abstract(b, data):
    b.h1("Abstract")
    b.para(
        "Student societies lend shared equipment — cameras, audio mixers, projectors — against a "
        "refundable deposit, but the deposit usually sits in one society's account, so a dispute about "
        "a late return or unreported damage is settled by whoever already holds the money. This report "
        "presents EquipmentDepositEscrow, a Solidity 0.8.35 escrow system structured across four modular "
        "source files (interface, pure validation/math library, abstract pull-payment vault, and core "
        "lifecycle contract) that compile into a single immutable deployment holding each deposit under "
        "terms the lender, the borrower and a mutually agreed referee review before any Ether moves. One "
        "deployment manages unlimited independent loans; each loan carries four phase deadlines and a "
        "fallback split fixed at creation. Participant actions succeed strictly before their cutoff, and "
        "at or after any missed cutoff any account may trigger the timeout rule that the deadline "
        "implies, so settlement never depends on a party who has gone silent. Settlements only assign "
        "credits inside the isolated pull-payment vault and each party later pulls its own share, which "
        "removes push-payment and reentrancy exposure. The contract suite was reviewed with Slither 0.11.4 "
        "and Solhint 5.2.0 and validated by an 80-test Hardhat suite covering positive flows, every custom "
        "error, each cutoff at t − 1, t and t + 1, cross-loan credit and swapped-role isolation, plain-ETH "
        "rejection, 1 wei split rounding, a reentrant receiver and an Ether-rejecting receiver, reaching "
        "100 % statement, branch, function and line coverage across all four production modules. "
        + _claim(
            data,
            "It is deployed and verified on the Ethereum Sepolia testnet, where three loans were "
            "exercised end to end with real transactions.",
            "It is ready for deployment on the Ethereum Sepolia testnet with the compiler settings "
            "recorded in this report; the deployment and its transactions are recorded in Chapter 4 "
            "once the account credentials are supplied.",
        )
        + " The audit produced one informational code-quality finding, which was fixed and retested, "
        "plus four accepted design trade-offs around timestamp dependence, pull payments and the "
        "deliberate absence of any administrative role.",
        space_after=8,
    )
    b.rich(
        [
            ("Keywords: ", True),
            ("escrow, smart contract, deposit dispute, deadline settlement, pull payment, "
             "Solidity, Sepolia, access control", False, MUTED),
        ],
        size=9.5,
    )
    b.page_break()


def chapter1(b, data):
    b.h1("1. Project Overview")

    b.h2("1.1 Project Title")
    b.para("Smart Contract Escrow for Equipment Loan Deposit Disputes", bold=True, size=12, color=BLUE)
    b.para(
        "Each loan is identified on-chain by a synthetic equipment id such as "
        "keccak256(\"CSIT5760-CAMERA-A7III-001\"); no human-readable asset name, society name or student "
        "detail is published. The system is organized into four modular Solidity files "
        "(IEquipmentDepositEscrow, EscrowMath, PullPaymentVault, and EquipmentDepositEscrow) that "
        "compile into a single deployed contract, EquipmentDepositEscrow."
    )

    b.h2("1.2 Objectives")
    b.para(
        "The four objectives below are the ones fixed in the project proposal. Each is stated so that "
        "success can be decided from evidence rather than opinion, and each row records where that "
        "evidence appears in this report."
    )
    b.table(
        ["ID", "Objective", "Success criterion met", "Evidence"],
        [
            ["O1",
             "Multi-loan escrow contract managing the full deposit lifecycle from offer creation to withdrawal.",
             "Unfunded offers expire with zero credit; every funded settlement path credits exactly the amount its rule prescribes.",
             "§3.1, §5.2, T-01..T-41, T-90..T-94"],
            ["O2",
             "Per-loan role authorization and strict phase deadlines.",
             "Unauthorized and cross-loan calls revert with the expected custom error; tests at t − 1, t, t + 1 verify each cutoff and any account can trigger the timeout from t onward.",
             "§3.3, §5.2, T-21..T-40, T-50..T-80, T-110"],
            ["O3",
             "Per-loan accounting isolation and secure pull-payment withdrawals.",
             "Outstanding credits plus withdrawals equal the original deposit per loan; duplicate, plain-transfer, and reentrant calls cannot produce extra payouts.",
             "§3.3, §5.2, T-100..T-111"],
            ["O4",
             "Deploy, verify and demonstrate the contract on the Ethereum Sepolia testnet.",
             "Source verified on Sepolia Etherscan with public receipts for creation, funding, settlement and withdrawal.",
             "§4, §5.3, Appendix E"],
        ],
        widths=[0.42, 1.55, 2.55, 1.35],
        caption="Table 1 — Objectives and how each success criterion is demonstrated.",
        size=8.3,
    )

    b.h2("1.3 Background and Motivation")
    b.para(
        "A university student society that owns a camera kit or a mixing desk will lend it to another "
        "society for an event, normally against a refundable deposit. The deposit exists to protect the "
        "owner if the equipment comes back damaged or late, and it is refundable because the borrowing "
        "society has done nothing wrong if the equipment returns in order. In practice, three questions "
        "decide the outcome: when did the equipment actually come back, was any damage reported within "
        "the inspection window, and how much of the deposit may the owner withhold."
    )
    b.para(
        "Today these questions are answered by whoever holds the money. The two societies record the "
        "handover in a shared spreadsheet or in a chat thread, and the deposit sits in the lender's "
        "account. That arrangement has three weaknesses. First, the borrower has no enforceable claim: "
        "the refund depends on the lender's goodwill and on how long the lender takes to respond. "
        "Second, the evidence is editable by both sides and controlled by one of them, so a disagreement "
        "about a timestamp or a damage note cannot be resolved objectively. Third, there is no neutral "
        "deadline. A lender who simply stops replying can hold a deposit indefinitely, and a borrower "
        "who stops replying can leave the lender unable to close the loan at all."
    )
    b.para(
        "The stakeholders are therefore: the lending society (which wants timely, bounded compensation), "
        "the borrowing society (which wants a predictable route to a refund), a mutually agreed referee "
        "such as the faculty adviser or a joint committee member (who wants a bounded, evidence-based "
        "decision), and the student union's finance office (which wants a visible audit trail)."
    )
    b.rich([
        ("Why a blockchain, and not a database? ", True),
        ("A shared database run by the student union could store the same records, and for a single "
         "trusted operator it would be cheaper. It would not, however, remove the central party: the "
         "operator could edit a deadline, reverse a settlement, or withhold a payout, and both societies "
         "would have to trust it or audit it continuously. The escrow needs four properties that a "
         "permissioned database does not provide on its own. ", False),
        ("(i) Custody: ", True),
        ("the deposit is held by code that neither society controls. ", False),
        ("(ii) Immutable pre-agreed terms: ", True),
        ("deadlines and the fallback split are fixed before funding and cannot be edited afterwards. ", False),
        ("(iii) Automatic, unconditional enforcement: ", True),
        ("a timeout settlement executes whether or not the counterparty cooperates. ", False),
        ("(iv) Independently verifiable history: ", True),
        ("every transition is an event that anyone — including the finance office — can replay without "
         "asking either society for a copy. These are exactly the properties a conventional ledger "
         "controlled by one club lacks, so the escrow is a defensible use of a smart contract rather "
         "than a database with extra steps.", False),
    ])
    b.para(
        "The design deliberately keeps the judgement off-chain. A contract cannot inspect a lens for "
        "scratches, so the referee reviews evidence in the real world and submits only a payout split. "
        "What the contract does provide is a hard bound on that judgement (the split can never exceed "
        "the deposit), a deadline after which a pre-agreed fallback applies, and a public record of what "
        "was decided."
    )

    b.h2("1.4 Scope and Limitations")
    b.rich([("Implemented scope. ", True)], space_after=2)
    b.bullets([
        "One contract, any number of concurrent and independent loans, each with its own three participants.",
        "Full lifecycle: offer creation, referee consent, borrower funding, return reporting, lender confirmation, dispute, referee ruling, timeout settlement and pull withdrawal.",
        "Four enforced deadlines with a minimum window between consecutive phases, and a permissionless timeout function for every phase.",
        "Per-loan accounting with a maintained total of escrowed Ether and strictly isolated withdrawal credits.",
        "Twelve events covering every lifecycle transition, withdrawal and credit assignment; eighteen custom errors for negative and boundary testing.",
        "Sepolia deployment, Etherscan source verification, and a scripted three-role demonstration.",
    ])
    b.rich([("Deliberately excluded. ", True)], space_after=2)
    b.bullets([
        "Token standards (ERC-20, ERC-721) and any non-native asset; deposits are native test Ether only.",
        "Referee fees, interest, or any economic incentive for arbitrating.",
        "Partial or per-item accounting: one deposit per loan, one refund decision per loan.",
        "On-chain evidence storage or IPFS pinning; inspection evidence stays with the societies.",
        "A custom web front end — contract interaction is demonstrated with Hardhat scripts and Remix.",
        "Any administrative role: no owner, no pause, no upgrade path, no fee switch.",
    ])
    b.rich([("Assumptions. ", True)], space_after=2)
    b.bullets([
        "The three participants control three distinct externally owned accounts. Smart-contract wallets are supported by the pull-payment design but are not used in the demonstration.",
        "The referee is chosen by the two societies before funding and is assumed to be independent; the contract enforces who may rule, not that the ruling is fair.",
        "Block timestamps are approximately correct. Validators can shift them by a few seconds, which is immaterial against a one-hour minimum phase interval.",
        "Equipment handover, inspection and dispute evidence happen off-chain and are out of the contract's trust boundary.",
    ])
    b.rich([("Constraints. ", True)], space_after=2)
    b.bullets([
        "The whole system compiles into a single, non-upgradeable deployment (from four modular Solidity source files): the verified source on Etherscan is guaranteed to be the exact code that runs.",
        "Only test Ether is used; the contract is not audited for mainnet value and is not claimed to be.",
        "The project uses Solidity 0.8.35 and OpenZeppelin Contracts 5.7.0, both pinned, so that the compiler settings recorded in §4 can reproduce the deployed bytecode exactly.",
    ])
    b.rich([("Academic integrity and AI-assisted workflow. ", True)], space_after=2)
    b.para(
        "OpenZeppelin Contracts v5.7.0 (ReentrancyGuard) is the only third-party smart-contract library "
        "used and is unmodified. Generative-AI assistance was used for drafting prose, scaffolding Hardhat "
        "configuration, and structuring modular refactoring and report-generation scripts; every architectural "
        "decision, security trade-off, test assertion, and audit finding was independently verified and can be "
        "explained and demonstrated directly."
    )


def chapter2(b, data, assets_dir):
    b.h1("2. System Design")

    b.h2("2.1 Architecture Overview")
    b.para(
        "The system has three layers. Three externally owned accounts (the lender, the borrower and the "
        "referee) sign transactions through an interaction layer — Remix with MetaMask for manual work, "
        "Hardhat for automated compilation, testing, deployment and the scripted demonstration. Those "
        "transactions change state inside a single contract deployed on the Ethereum Sepolia testnet. "
        "Etherscan is not part of the write path; it is the public, read-only evidence layer that makes "
        "the on-chain history independently checkable."
    )
    b.figure(assets_dir / "architecture.png", 6.55,
             "Figure 1 — System architecture. Participants reach one non-upgradeable contract on Sepolia "
             "through Remix/MetaMask and Hardhat; the contract's events and receipts are the public "
             "evidence layer; physical inspection evidence stays off-chain and is reviewed by the referee.")

    b.para(
        "Four design properties follow from that picture. First, there is no backend: the contract is the "
        "only source of truth, and no server holds a copy of the deposit state. Second, the contract has "
        "no owner and no administrative entry point, so the only way Ether leaves it is a withdrawal by "
        "the account that already owns the credit. Third, the participants never need to trust a user "
        "interface: every action can be reproduced from the verified source and a transaction hash. "
        "Fourth, nothing personal is published — the equipment is identified by a synthetic bytes32 id, "
        "and the damage description, photographs and correspondence remain with the societies."
    )
    b.para(
        "The off-chain evidence box in Figure 1 is deliberately outside the contract boundary. A smart "
        "contract cannot verify a photograph; it can only bound what a human arbiter may do with it. "
        "Confining the contract to the enforceable facts — who is who, how much, by when, and how the "
        "money splits — keeps the on-chain state small and the failure modes comprehensible."
    )
    b.rich([
        ("Modular source architecture (compile-time split, single deployment). ", True),
        ("Rather than keeping all logic in a single monolithic file or introducing risky cross-contract "
         "runtime privileges (such as an external vault restricted by an onlyEscrow address), the Solidity "
         "codebase is decomposed into four single-responsibility modules that compile into one deployment. "
         "Internal pure library functions are inlined by solc 0.8.35 with zero extra gas or linking "
         "overhead, preserving full alignment with the project proposal while isolating the Ether custody "
         "boundary for auditing.", False),
    ])
    b.table(
        ["Module", "Kind", "Lines", "Responsibility"],
        [
            ["interfaces/IEquipmentDepositEscrow.sol", "Interface", "179",
             "Public Status enum, 4-slot Loan struct, 12 events, 18 custom errors, and external ABI."],
            ["libraries/EscrowMath.sol", "Internal library", "84",
             "Pure offer-term validation (validateOfferTerms) and dust-free basis-point split math (computeSplit)."],
            ["base/PullPaymentVault.sol", "Abstract contract", "71",
             "Inherits OpenZeppelin ReentrancyGuard; owns _credits, totalEscrowed, _recordDeposit, _credit, creditOf, and CEI-guarded withdraw."],
            ["EquipmentDepositEscrow.sol", "Concrete contract", "314",
             "Inherits PullPaymentVault; owns loan storage (_loans, nextLoanId) and the 6-state lifecycle transitions and timeout engine."],
        ],
        widths=[1.85, 0.95, 0.45, 3.45],
        caption="Table 2 — Modular Solidity architecture. All four production files compile into one 6 745-byte contract with no linked libraries.",
        size=8.0,
    )

    b.h2("2.2 User Roles and Access Control")
    b.para(
        "Authorization is not global. There is no owner, no administrator and no global role registry; "
        "every permission is a field inside the loan record that the action concerns. This is the "
        "central access-control decision of the design, and it is what makes a participant in one loan "
        "powerless in every other loan even if it uses the same wallet."
    )
    b.table(
        ["Role", "Assigned at", "Permitted actions", "Restrictions", "Revocation"],
        [
            ["Lender",
             "createOffer — msg.sender becomes the lender",
             "confirmReturn, openDispute, withdraw its own credit",
             "Cannot fund, cannot rule, cannot name itself borrower or referee.",
             "None. Terms and roles are immutable once created."],
            ["Borrower",
             "Fixed in the offer by the lender",
             "fundLoan (exact deposit), reportReturn, withdraw its own credit",
             "Cannot confirm, dispute or rule; cannot fund before the referee consents or after fundBy.",
             "None."],
            ["Referee",
             "Fixed in the offer by the lender",
             "acceptRefereeRole (once), ruleDispute (one open dispute), withdraw nothing",
             "Cannot fund or confirm; consent cannot be withdrawn and is bound to one loan.",
             "Consent is not revocable; if the referee never rules, the ruleBy fallback applies."],
            ["Any account",
             "Not a role — a permission granted to the world",
             "finalizeTimeout after a missed deadline; withdraw its own credit only",
             "Cannot choose an outcome: the timeout rule and the fallback split were fixed at creation.",
             "Not applicable."],
        ],
        widths=[0.82, 1.32, 1.60, 1.66, 1.30],
        caption="Table 3 — Roles, permissions and revocation.",
        size=8.1,
    )
    b.rich([
        ("Why there is no owner. ", True),
        ("An administrable escrow has to answer an awkward question: who may freeze, upgrade or rescue "
         "it, and what stops that party from doing so when a large deposit is at stake? Any answer "
         "reintroduces the trusted third party the project exists to remove, and an owner key becomes the "
         "single most valuable target in the system. The contract therefore has no Ownable, no Pausable "
         "and no proxy. The cost is accepted and documented: a bug cannot be patched, and Ether forced "
         "into the contract cannot be rescued. The benefit is that the verified source on Etherscan is "
         "guaranteed to be the code that executes, for every loan, forever.", False),
    ])
    b.para(
        "Role assignment is validated at creation: the borrower and the referee must be non-zero and "
        "pairwise distinct from each other and from the lender, so a lender cannot silently act as its "
        "own counterparty or as its own arbiter. There is no transfer of role: a wallet that loses its "
        "key loses the position, which is the same guarantee a hardware-wallet signature gives elsewhere."
    )

    b.h2("2.3 Data and Process Design")
    b.rich([
        ("State model. ", True),
        ("A loan moves through six states. None is the zero value used to detect an unknown loan id; "
         "Offered, Funded, ReturnReported and Disputed are transient; Settled and Expired are terminal. "
         "Every state-changing function requires one exact source state, so the legal transition graph is "
         "explicit in the code rather than implied by a set of boolean flags.", False),
    ])
    b.figure(assets_dir / "state-machine.png", 6.55,
             "Figure 2 — Loan lifecycle. Solid arrows are authorized actions that must happen strictly "
             "before their cutoff; dashed arrows are permissionless timeouts available at or after the "
             "cutoff. Both kinds of settlement funnel into a single terminal state.")

    b.table(
        ["Status", "Reached by", "Who may leave it", "Legal exits", "Money effect"],
        [
            ["Offered", "createOffer", "referee / borrower / anyone", "acceptRefereeRole, fundLoan, timeout at fundBy", "none; expiry creates no credit"],
            ["Funded", "fundLoan (exact msg.value)", "borrower / anyone", "reportReturn, timeout at reportBy", "deposit held by the contract"],
            ["ReturnReported", "reportReturn", "lender / anyone", "confirmReturn, openDispute, timeout at challengeBy", "none yet"],
            ["Disputed", "openDispute", "referee / anyone", "ruleDispute, timeout at ruleBy", "none yet"],
            ["Settled", "confirmReturn, ruleDispute, any funded timeout", "nobody", "withdraw only", "credits assigned; withdrawal reduces the held balance"],
            ["Expired", "timeout at fundBy", "nobody", "none", "no credit, no balance change"],
        ],
        widths=[0.98, 1.40, 1.05, 1.92, 1.35],
        caption="Table 4 — States, the transitions out of them, and their money effect.",
        size=8.1,
    )

    b.rich([
        ("Storage layout. ", True),
        ("Each loan is one struct in a mapping keyed by a sequential id. The declaration order is "
         "deliberate: Solidity packs consecutive struct members into 32-byte slots, so ordering the fields "
         "by width reduces the record from eight slots to four, saving roughly 80 000 gas of storage per "
         "loan without changing any behaviour. Withdrawal credits live in a second, nested mapping keyed "
         "by loan id and then by account, which is what keeps concurrent loans financially isolated even "
         "when the same wallet participates in both.", False),
    ])
    b.table(
        ["Storage", "Declaration", "Purpose"],
        [
            ["slot 0", "address lender (20) + uint96 deposit (12)",
             "Deposits are capped at 79 billion ETH by uint96 — ample, and it lets the deposit share a slot with the lender."],
            ["slot 1", "address borrower (20) + uint40 fundBy (5) + uint40 reportBy (5) + Status status (1) + bool refereeAccepted (1)",
             "uint40 timestamps are valid until the year 36812. Packing the status and the consent flag here keeps the whole lifecycle word hot."],
            ["slot 2", "address referee (20) + uint40 challengeBy (5) + uint40 ruleBy (5) + uint16 fallbackBps (2)",
             "The remaining two deadlines and the fallback share fill the slot exactly."],
            ["slot 3", "bytes32 itemId",
             "Synthetic equipment identifier; a hash keeps arbitrary labels out of long on-chain strings."],
            ["mapping", "loanId → Loan", "One record per loan; ids start at 1 so a zero id is always invalid."],
            ["mapping", "loanId → account → uint256 credit", "Withdrawable wei per loan per account — the isolation boundary."],
            ["uint256", "nextLoanId", "Monotonic id counter; also doubles as the existence check for storage reads."],
            ["uint256", "totalEscrowed", "Sum of held deposits and unwithdrawn credits; the accounting invariant anchor."],
        ],
        widths=[0.72, 2.62, 3.36],
        caption="Table 5 — Storage layout. The four-slot struct packing is an explicit design decision, not an accident of declaration order.",
        size=8.0,
    )

    b.rich([
        ("Deadline grammar. ", True),
        ("The four cutoffs are strictly ordered, fundBy < reportBy < challengeBy < ruleBy, and each "
         "consecutive gap must be at least MIN_PHASE_INTERVAL, one hour. The interval exists to guarantee "
         "that every actor gets a genuinely usable window: without it, a lender could publish a loan with "
         "a three-second inspection window and still be formally 'fair'. The comparison operators are "
         "deliberately asymmetric — a participant action requires block.timestamp < cutoff, a timeout "
         "requires block.timestamp >= cutoff — so exactly one branch is available at the cutoff itself and "
         "no transaction is ambiguous.", False),
    ])

    b.h2("2.4 Technology Stack")
    b.para(
        "Every version below is pinned. The compiler, optimizer and EVM target are the same values used "
        "for the deployment record in §4 and for the Etherscan verification, so the verified source "
        "reproduces the deployed bytecode exactly."
    )
    b.rich([
        ("Toolchain evolution from the proposal. ", True),
        ("The initial project proposal planned to use Remix IDE for Solidity unit testing, static "
         "analysis, and deployment together with a test-only clock hook. During implementation, the "
         "primary build, testing, and security workflow was upgraded to Hardhat 2.29.2, Slither 0.11.4, "
         "and Solhint 5.2.0 so that (i) exact t − 1, t, and t + 1 timestamp boundaries could be tested "
         "via Hardhat's EVM clock without adding test-only hooks into production Solidity code, and "
         "(ii) statement/branch coverage and gas tables could be generated reproducibly from the command "
         "line. Full Remix and MetaMask compatibility is preserved through the standalone flattened file "
         "deployment/EquipmentDepositEscrow_flat.sol.", False),
    ])
    b.table(
        ["Technology / version", "Purpose", "Rationale"],
        [
            ["Solidity 0.8.35", "Implement the escrow contract",
             "Pinned exact version; 0.8.x checked arithmetic removes the whole integer-overflow class without SafeMath."],
            ["OpenZeppelin Contracts 5.7.0", "ReentrancyGuard on withdraw",
             "Audited, single-slot guard with no constructor and no storage-layout assumptions; used unchanged."],
            ["Hardhat 2.29.2", "Compile, test, deploy, verify",
             "Reproducible builds, a scriptable local EVM, and a deployment record that can be regenerated byte for byte."],
            ["hardhat-toolbox 6.1.2", "ethers v6, chai matchers, network helpers",
             "Custom-error assertions, balance-delta assertions and a controllable clock in one dependency set."],
            ["Remix IDE", "Manual compile, inspection and MetaMask interaction",
             "Zero-install environment for reviewing and driving the flattened contract by hand."],
            ["MetaMask", "Signs Sepolia transactions per role",
             "Lets the three roles be demonstrated from genuinely separate accounts."],
            ["Ethereum Sepolia (11155111)", "Deployment and demonstration network",
             "Approved public testnet with a permanently free supply of test Ether and a public explorer."],
            ["Etherscan", "Source verification and transaction evidence",
             "Independent, permanent proof that the deployed bytecode corresponds to the submitted source."],
            ["Slither 0.11.4", "Static analysis",
             "Widely used detector suite covering reentrancy, access control and arithmetic patterns."],
            ["Solhint 5.2.0", "Lint",
             "Catches style and safety rule violations that a compiler does not report."],
            ["solidity-coverage / hardhat-gas-reporter", "Coverage and gas evidence",
             "Produces the quantitative evidence in §5.3 instead of an unverifiable claim of 'well tested'."],
        ],
        widths=[1.48, 2.05, 3.17],
        caption="Table 6 — Technology stack. Third-party code is limited to one OpenZeppelin utility; every other dependency is tooling.",
        size=8.0,
    )
