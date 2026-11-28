# Smart Contract Escrow for Equipment Loan Deposit Disputes

**CSIT5760 Blockchain and Smart Contracts — Individual Project**

| Item | Value |
| --- | --- |
| Student name | CHEN, Jieming |
| Student ID | 21323716 |
| Instructor | Pritom Rajkhowa |
| Network | Ethereum Sepolia Testnet (chain ID 11155111) |
| Deployed Contract | `EquipmentDepositEscrow` (modular 4-file source architecture) |
| Solidity | 0.8.35 |
| Repository | <https://github.com/AustinChan02/equipment-loan-escrow> |

---

## 1. Project summary

University student societies lend shared equipment — cameras, audio mixers,
projectors — against a refundable deposit. Disputes are common: when was the
gear returned, was the damage reported in time, how much of the deposit should
be withheld. Today the deposit usually sits in one society's account, so the
borrower depends entirely on the lender's goodwill and on chat logs as evidence.

`EquipmentDepositEscrow` holds each deposit in a neutral contract whose terms
both societies and a mutually agreed referee review *before* the money moves.
The contract enforces four phase deadlines and, crucially, keeps settlement
reachable even if one party stops responding: at or after any missed deadline
**any** account can trigger the timeout rule that was fixed when the offer was
created. Settlement never pushes Ether — it only credits the parties inside an
isolated pull-payment vault, and each party later pulls its own share.

The Solidity source is organized into four cohesive modules that compile into
one immutable, non-upgradeable Sepolia deployment (zero external library links,
zero cross-contract attack surface):

* `contracts/interfaces/IEquipmentDepositEscrow.sol` — public types (`Status`, `Loan`), 12 events, 18 custom errors, and external ABI;
* `contracts/libraries/EscrowMath.sol` — pure internal term validation and dust-free basis-point split arithmetic;
* `contracts/base/PullPaymentVault.sol` — abstract ETH custody ledger (`_credits`, `totalEscrowed`) and `ReentrancyGuard`-protected `withdraw`;
* `contracts/EquipmentDepositEscrow.sol` — per-loan lifecycle state machine inheriting `PullPaymentVault`.

Physical handover, inspection, and damage evidence stay off-chain; only the
synthetic `bytes32` equipment ID, the three participants, the deposit terms,
and the resulting credits are recorded on-chain.

---

## 2. Repository layout

```
21323716_CHENJIEMING_CSIT5760_FinalProject/
├── report.pdf                              final report (PDF)
├── report.docx                             editable source of the report
├── README.md                               this file
├── package.json                            npm scripts: compile, test, deploy, verify, demo
├── hardhat.config.js                       compiler, networks and Etherscan settings
├── .env.example                            template for the secrets (never committed)
├── .solhint.json                           lint configuration
├── contracts/
│   ├── EquipmentDepositEscrow.sol          core lifecycle state machine
│   ├── interfaces/
│   │   └── IEquipmentDepositEscrow.sol     types, events, custom errors, external interface
│   ├── libraries/
│   │   └── EscrowMath.sol                  pure validation & dust-free basis-point split math
│   ├── base/
│   │   └── PullPaymentVault.sol            abstract ETH custody & ReentrancyGuard pull ledger
│   └── mocks/
│       └── TestReceivers.sol               test-only reentrant / rejecting / forced-send helpers
├── test/                                   Hardhat default test directory (80 automated tests)
│   ├── helpers.js                          fixtures, roles and deadline builders
│   ├── 01-creation.test.js                 14 offer-creation and validation tests
│   ├── 02-lifecycle.test.js                24 authorized lifecycle tests
│   ├── 03-boundaries.test.js               30 deadline and timeout tests
│   ├── 04-security.test.js                 12 withdrawal, reentrancy, cross-loan & accounting tests
│   └── results/                            captured test, coverage and gas output
├── scripts/                                deploy.js, verify.js, demo.js (runnable directly)
├── deployment/
│   ├── deployment-information.txt          address, hashes, block, compiler settings (written by deploy.js)
│   ├── deployment-info.json                the same record, machine readable
│   ├── sepolia-demo-log.md                 every demonstration transaction (written by demo.js)
│   ├── EquipmentDepositEscrow_flat.sol     import-free flattened copy for Remix
│   └── scripts/                            mirror of deploy.js, verify.js, demo.js
├── audit/
│   ├── security-report.md                  findings, remediation and retest evidence
│   ├── slither-production.txt              Slither, initial run before F-01 fix
│   ├── slither-production-retest.txt       Slither, after F-01 fix & modular refactor
│   ├── slither-full-with-mocks.txt         Slither including test mocks
│   ├── slither-report.json                 machine-readable Slither output
│   └── solhint-report.txt                  Solhint output
├── screenshots/
│   ├── testing.png                         real test and coverage run
│   ├── deployment.png                      real Sepolia deployment run (after deploy)
│   └── verification.png                    real Etherscan verification run (after verify)
└── assets/                                 architecture, state-machine, and dispute-sequence diagrams
```

*(Note: Hardhat uses `test/` rather than `tests/` by convention so `npx hardhat test` works out of the box after unzipping.)*

---

## 3. Software prerequisites

| Software | Version used | Notes |
| --- | --- | --- |
| Node.js | v24.21.0 | Hardhat 2.x needs Node ≥ 18 |
| npm | 11.x | ships with Node |
| Hardhat | 2.29.2 | compile / test / deploy runner |
| `@nomicfoundation/hardhat-toolbox` | 6.1.2 | ethers v6, chai matchers, network helpers |
| `@openzeppelin/contracts` | 5.7.0 | `ReentrancyGuard` only |
| Solidity | 0.8.35 | downloaded automatically by Hardhat |
| Slither | 0.11.4 | static analysis |
| Solhint | 5.2.0 | Solidity linter |
| MetaMask | any current version | only for manual Remix interaction |

A MetaMask wallet and Sepolia ETH are **not** required to compile or to run the
test suite; all 80 tests execute locally on Hardhat's in-process EVM.

---

## 4. Installation

```bash
git clone https://github.com/AustinChan02/equipment-loan-escrow.git
cd equipment-loan-escrow
npm install
```

Create a local `.env` (already listed in `.gitignore`):

```bash
cp .env.example .env
```

```ini
SEPOLIA_PRIVATE_KEY=0x...      # funded Sepolia account, never commit this
SEPOLIA_RPC_URL=               # optional; public node used when blank
ETHERSCAN_API_KEY=...          # needed only for verification
```

---

## 5. Compilation

```bash
npx hardhat compile
```

Settings used everywhere (and recorded in every report table):

| Setting | Value |
| --- | --- |
| Compiler | 0.8.35 |
| Optimizer | enabled, `runs = 200` |
| EVM target | `cancun` |
| OpenZeppelin | 5.7.0 |
| Deployed bytecode size | 6 745 bytes (single contract, no linked libraries) |

The exact same settings are used for the Sepolia deployment and for Etherscan
verification, so the verified source is byte-identical to the deployed bytecode.

---

## 6. Tests

```bash
npx hardhat test                   # 80 tests
npx hardhat coverage               # statement / branch / function / line coverage
REPORT_GAS=true npx hardhat test   # gas table
```

Last recorded results:

```
80 passing (≈0.5 s)

File                          |  % Stmts | % Branch |  % Funcs |  % Lines |
------------------------------|----------|----------|----------|----------|
 contracts/                   |      100 |      100 |      100 |      100 |
  EquipmentDepositEscrow.sol  |      100 |      100 |      100 |      100 |
 contracts/base/              |      100 |      100 |      100 |      100 |
  PullPaymentVault.sol        |      100 |      100 |      100 |      100 |
 contracts/interfaces/        |      100 |      100 |      100 |      100 |
  IEquipmentDepositEscrow.sol |      100 |      100 |      100 |      100 |
 contracts/libraries/         |      100 |      100 |      100 |      100 |
  EscrowMath.sol              |      100 |      100 |      100 |      100 |
```

Full outputs are stored in [`test/results/test-output.txt`](test/results/test-output.txt),
[`test/results/coverage-report.txt`](test/results/coverage-report.txt) and
[`test/results/gas-report.txt`](test/results/gas-report.txt).

The suite covers:

* **positive flows** — confirmed return, referee ruling, and all four timeout paths;
* **negative flows** — every custom error, unauthorized caller, wrong state, wrong amount, plain ETH transfer rejection;
* **boundary flows** — each cutoff checked at `t − 1`, `t`, and `t + 1`, 0 % / 100 % splits, 999 wei and 1 wei dust rounding;
* **security flows** — repeated withdrawal, cross-loan credit isolation, cross-loan swapped-role authorization isolation, Ether-rejecting receiver, reentrant receiver, forced Ether, per-loan `credits + withdrawn == deposit`, and the global `balance == totalEscrowed` invariant.

---

## 7. Deployment

```bash
npx hardhat run scripts/deploy.js --network sepolia
npx hardhat run scripts/verify.js --network sepolia
npx hardhat run scripts/demo.js   --network sepolia   # optional live demonstration
python3 scripts/update_readme.py                      # updates table below & §9.1 address
```

`deploy.js` writes `deployment/deployment-info.json` and
`deployment/deployment-information.txt`, containing the address, transaction
hash, block number, deployer, gas used, and the full compiler configuration.

### 7.1 Deployed contract

<!-- DEPLOYMENT:START -->
| Item | Value |
| --- | --- |
| Network | Sepolia (chain ID 11155111) |
| Contract address | `0x3A8F7a30430F14b0A4687709ABD5E1B8Bf091d9F` |
| Deployer address | `0xc44527c1020bFc6c05496F4f554Bb9e286dF3aBC` |
| Deployment transaction | `0xd36f95b361828cf93f506f908f8ce5ba4d9032f32c64aef1ec361d7f1bf9adde` |
| Deployment block | 12223914 |
| Deployment time (UTC) | 2026-11-27 14:36:00 |
| Deployment gas used | 10859151 |
| Compiler / optimizer | 0.8.35, 200 runs, cancun |
| Etherscan (verified source) | https://sepolia.etherscan.io/address/0x3A8F7a30430F14b0A4687709ABD5E1B8Bf091d9F#code |
| Etherscan (address) | https://sepolia.etherscan.io/address/0x3A8F7a30430F14b0A4687709ABD5E1B8Bf091d9F |

The demonstration logged 18 confirmed Sepolia transactions; the full table is in
[`deployment/sepolia-demo-log.md`](deployment/sepolia-demo-log.md).
<!-- DEPLOYMENT:END -->

### 7.2 Live demonstration transactions

`scripts/demo.js` plays the lender, borrower, and referee with three distinct
EOAs and exercises three loans end to end on Sepolia (sweeping leftover test ETH
from the ephemeral wallets back to the deployer afterwards). The complete table
of transaction hashes, block numbers, and gas figures is written to
[`deployment/sepolia-demo-log.md`](deployment/sepolia-demo-log.md).

| Loan | Path exercised | Outcome |
| --- | --- | --- |
| 1 | create → referee consent → fund → report return → confirm → withdraw | full refund to borrower |
| 2 | create → consent → fund → report → dispute → referee rules 65/35 → both withdraw | split settlement |
| 3 | create → never funded → `finalizeTimeout` at `fundBy` | `Expired`, zero credit |

---

## 8. Roles and account assumptions

| Role | Wallet | Permissions | Revocation |
| --- | --- | --- | --- |
| Lender | creator of the offer | confirm the return, open a dispute, withdraw its ruling credit | none — terms are immutable by design |
| Borrower | fixed at creation | fund the exact deposit, report the return, withdraw its credit | none |
| Referee | fixed at creation | consent once, rule on an open dispute, withdraw nothing | consent cannot be withdrawn; the role is bound to one loan |
| Any account | anyone | trigger `finalizeTimeout` after a missed deadline, withdraw its own credit | n/a |

The contract has **no owner and no admin role**. There is deliberately no
pause, no upgrade path, and no way to move funds out of a loan: the only code
path that transfers Ether is `PullPaymentVault.withdraw`, and it can only pay
the caller's own credit. The trade-off (no emergency stop) is discussed in §12.

The three participants must be three distinct non-zero addresses; `createOffer`
(via `EscrowMath.validateOfferTerms`) rejects a lender that names itself as
borrower or referee, and rejects a borrower that equals the referee.

---

## 9. Interacting with the contract

### 9.1 With a script

```bash
npx hardhat console --network sepolia
```

```js
const escrow = await ethers.getContractAt("EquipmentDepositEscrow", "0x3A8F7a30430F14b0A4687709ABD5E1B8Bf091d9F");
const now = (await ethers.provider.getBlock("latest")).timestamp;
await escrow.createOffer(
  ethers.id("CAMERA-A7III-001"), borrower, referee,
  ethers.parseEther("0.001"),
  now + 600, now + 4200, now + 7800, now + 11400,
  6000,                                  // 60 % fallback share to the borrower
);
await escrow.connect(referee).acceptRefereeRole(1);
await escrow.connect(borrower).fundLoan(1, { value: ethers.parseEther("0.001") });
```

### 9.2 With Remix and MetaMask

1. Open <https://remix.ethereum.org>, create `EquipmentDepositEscrow.sol`, and
   paste [`deployment/EquipmentDepositEscrow_flat.sol`](deployment/EquipmentDepositEscrow_flat.sol)
   (the flattened source with `IEquipmentDepositEscrow`, `EscrowMath`,
   `PullPaymentVault`, and OpenZeppelin `ReentrancyGuard` inlined) — or use the
   verified source on Etherscan.
2. Compiler tab: **0.8.35**, optimizer **enabled, 200 runs**, EVM version **cancun**.
3. Deploy & Run: environment **Injected Provider – MetaMask**, network **Sepolia**.
4. Attach to the deployed address with **At Address**.
5. Switch MetaMask accounts to act as lender, borrower, referee, or an outsider.
   `finalizeTimeout` is deliberately callable from *any* account, which is the
   easiest way to demonstrate the timeout rules in a live demo.

### 9.3 Lifecycle reference

| Current status | Function | Caller | Deadline rule | Next status |
| --- | --- | --- | --- | --- |
| — | `createOffer` | anyone (becomes lender) | `fundBy` must be in the future | `Offered` |
| `Offered` | `acceptRefereeRole` | referee | strictly before `fundBy` | `Offered` |
| `Offered` | `fundLoan` (payable) | borrower | strictly before `fundBy`, referee must have consented | `Funded` |
| `Funded` | `reportReturn` | borrower | strictly before `reportBy` | `ReturnReported` |
| `ReturnReported` | `confirmReturn` | lender | strictly before `challengeBy` | `Settled` (borrower credited) |
| `ReturnReported` | `openDispute` | lender | strictly before `challengeBy` | `Disputed` |
| `Disputed` | `ruleDispute` | referee | strictly before `ruleBy` | `Settled` (split) |
| `Offered` | `finalizeTimeout` | anyone | at/after `fundBy` | `Expired` (no credit) |
| `Funded` | `finalizeTimeout` | anyone | at/after `reportBy` | `Settled` (lender credited) |
| `ReturnReported` | `finalizeTimeout` | anyone | at/after `challengeBy` | `Settled` (borrower credited) |
| `Disputed` | `finalizeTimeout` | anyone | at/after `ruleBy` | `Settled` (fallback split) |
| `Settled` | `withdraw` | any credited party | anytime | `Settled` |

---

## 10. External libraries and exact versions

| Library | Version | What is used | Why |
| --- | --- | --- | --- |
| `@openzeppelin/contracts` | 5.7.0 | `utils/ReentrancyGuard.sol` only | audited, minimal, no constructor and no storage collision |
| `hardhat` | 2.29.2 | compile, test, deploy | reproducible builds and a scriptable local EVM |
| `@nomicfoundation/hardhat-toolbox` | 6.1.2 | ethers v6, chai matchers, `time` helpers | standard assertions incl. custom errors and balance deltas |
| `hardhat-gas-reporter` | via toolbox | gas table | documents the cost of every function |
| `solidity-coverage` | via toolbox | coverage | proves the tests reach 100 % of all production modules |
| `slither-analyzer` | 0.11.4 | static analysis | detector-based review |
| `solhint` | 5.2.0 | lint | style and safety rules |

`ReentrancyGuard` contributes one storage slot and a single modifier inside
`PullPaymentVault`. The contract is deliberately **not** `Ownable` and **not**
`Pausable`: adding a central admin would reintroduce the trusted-third-party
problem the escrow is meant to remove.

---

## 11. Known limitations

1. **Timestamps are validator-influenced.** Deadlines are compared against
   `block.timestamp`. A proposer can shift it by a few seconds; `MIN_PHASE_INTERVAL`
   (1 hour) makes that immaterial for the intended use.
2. **No refund of accidental overpayment.** `fundLoan` requires `msg.value` to
   equal the deposit exactly; an incorrect value reverts cleanly.
3. **Forced Ether cannot be rejected.** A `selfdestruct` from another contract
   can push Ether into the escrow. Payouts read only per-loan `_credits`, never
   `address(this).balance`, so credits stay exact; only `balance == totalEscrowed`
   is broken (test T-108).
4. **Terms are immutable.** A typo in a deadline or deposit cannot be edited;
   the lender lets the offer expire and creates a new one.
5. **Referee independence is a social assumption.** The contract enforces *who*
   may rule, not that the ruling is fair. The fallback split bounds non-response,
   but a colluding referee can still favour one party.
6. **One item per loan.** There is no partial-return or multi-item accounting.
7. **No fee model.** The referee is not paid on-chain.
8. **Test-network only.** No formal mainnet audit, bug bounty, or emergency
   stop; the contract has never held mainnet value.

---

## 12. Security considerations

Full detail is in [`audit/security-report.md`](audit/security-report.md);
raw tool outputs are in `audit/`. Summary:

| Control | Implementation |
| --- | --- |
| Per-loan authorization | every phase function checks `msg.sender` against the loan record; cross-loan role swapping verified by T-110 |
| Reentrancy | pull payments isolated in `PullPaymentVault`, CEI ordering in `withdraw`, plus `nonReentrant` |
| Duplicate settlement | terminal status (`Settled`/`Expired`) written before crediting; every later path reverts |
| Over-allocation & dust | `EscrowMath.computeSplit` caps borrower share at 10 000 bps and assigns lender the exact remainder |
| Input validation | centralized in `EscrowMath.validateOfferTerms` |
| Ether handling | plain transfers rejected (T-109); low-level `call` guarded by success check; failed transfer preserves credit (T-104) |
| Deadline semantics | actions strictly *before* cutoff (`<`), timeouts at or *after* cutoff (`>=`) |
| Accounting | `totalEscrowed` mirrors balance across multi-loan flows (T-107); per-loan `credits + withdrawn == deposit` (T-111) |

Static analysis: Slither 0.11.4 reports **0 high** and **0 medium** issues across
all four production files. The 8 remaining informational/low detector results
(timestamp dependence and low-level call in `PullPaymentVault.withdraw`) are
inherent to the design and documented as accepted risks. Solhint reports
**0 errors and 0 warnings** on all production files (the 5 warnings belong
exclusively to `contracts/mocks/TestReceivers.sol`).

---

## 13. Academic integrity and AI-assisted content

The contract design, modular implementation, test suite, and documentation were
produced for this CSIT5760 individual project. OpenZeppelin's `ReentrancyGuard`
(v5.7.0) is used unmodified as an external library and acknowledged above; the
flattened file in `deployment/EquipmentDepositEscrow_flat.sol` is generated by
`npx hardhat flatten`. No code was copied from another student project.
Generative-AI assistance was used for drafting prose, scaffolding Hardhat
configuration, and structuring modular refactoring/reporting scripts; all
technical decisions, tests, and audit interpretations were verified directly and
can be explained and defended in full.
