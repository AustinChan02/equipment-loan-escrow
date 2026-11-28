# Security Review — `EquipmentDepositEscrow`

**CSIT5760 Blockchain and Smart Contracts — Individual Project**
Author: CHEN, Jieming (21323716)
Date of review: 27 November 2026
Reviewed revision: modular four-file production build deployed and verified on Ethereum Sepolia at `0x3A8F7a30430F14b0A4687709ABD5E1B8Bf091d9F` (compiler 0.8.35, optimizer 200 runs, EVM `cancun`; see `deployment/deployment-info.json`)

---

## 1. Scope and methodology

### 1.1 In scope

| File | Lines | Role | In scope? |
| --- | --- | --- | --- |
| `contracts/EquipmentDepositEscrow.sol` | 314 | Core multi-loan lifecycle state machine | **yes** |
| `contracts/interfaces/IEquipmentDepositEscrow.sol` | 179 | Public types (`Status`, `Loan`), 12 events, 18 errors, external ABI | **yes** |
| `contracts/base/PullPaymentVault.sol` | 71 | Abstract ETH custody, per-loan credit ledger (`_credits`), `totalEscrowed`, `withdraw` | **yes** |
| `contracts/libraries/EscrowMath.sol` | 84 | Pure internal offer validation and dust-free basis-point split math | **yes** |
| `@openzeppelin/contracts/utils/ReentrancyGuard.sol` | v5.7.0 | Single-slot reentrancy lock inherited by `PullPaymentVault` | trusted dependency, reviewed at call site |
| `contracts/mocks/TestReceivers.sol` | 93 | Test-only adversarial helpers (`ReentrantBorrower`, `RejectingReceiver`, `ForcedEtherSender`) | **no** — never deployed |

Total production Solidity source: **648 lines** across four single-responsibility modules, compiling to **one** deployed contract (`EquipmentDepositEscrow`, 6 745 bytes runtime bytecode, no external library links).

Assets at risk: the deposit Ether of every active loan, and the correctness of
the per-loan credit ledger. The contract holds no tokens, no NFTs, and no
privileged administrative role.

### 1.2 Techniques

1. **Automated static analysis** with Slither 0.11.4 over the Hardhat build.
2. **Linting** with Solhint 5.2.0 (`solhint:recommended` + project overrides).
3. **Manual review** against the 13-point checklist in section 5.
4. **Dynamic confirmation** with the 80-test Hardhat suite (100 % statements,
   100 % branches, 100 % functions, 100 % lines across all four production
   contracts), including adversarial tests (reentrancy hook, Ether-rejecting
   claimant, forced Ether, plain-ETH rejection, cross-loan role swapping,
   1 wei dust split, repeated settlement).

### 1.3 Commands and versions

```bash
# static analysis (production scope)
/tmp/slither-venv/bin/slither . --compile-force-framework hardhat \
    --exclude-dependencies --filter-paths "contracts/mocks"

# lint
npx solhint 'contracts/**/*.sol'

# dynamic confirmation
npx hardhat test            # 80 passing
npx hardhat coverage        # 100 % stmts / branches / funcs / lines on all 4 production files
```

Raw output is stored next to this report:

| File | Content |
| --- | --- |
| `slither-production.txt` | initial run before F-01 fix (11 results) |
| `slither-production-retest.txt` | retest after F-01 fix and modular refactor (8 results across 9 analyzed contracts) |
| `slither-full-with-mocks.txt` | full tree including test-only mock contracts |
| `slither-report.json` | machine-readable Slither output (production scope) |
| `solhint-report.txt` | Solhint output (0 errors, 0 warnings on production files) |

---

## 2. Findings summary

| ID | Severity | Title | Status |
| --- | --- | --- | --- |
| F-01 | Low / Informational | Uninitialised local credit variables in `finalizeTimeout` | **Fixed**, retested |
| F-02 | Informational (by design) | Block-timestamp dependence in phase deadline comparisons | Accepted risk |
| F-03 | Low (by design) | Low-level `call` used to pay out Ether in `PullPaymentVault.withdraw` | Accepted risk |
| F-04 | Informational | Two Solidity pragma ranges in the compilation unit | Accepted risk |
| F-05 | Not applicable | `reentrancy-benign` reported in the test-only reentrancy mock | Not applicable |
| F-06 | Not applicable | `selfdestruct` deprecation warning in the test-only forced-send mock | Not applicable |
| F-07 | Low / Informational | Unbounded permissionless offer creation (state bloat, log pollution) | Accepted risk |
| F-08 | Informational | Last-second `reportReturn` can pre-empt the lender's reporting timeout | Accepted risk (by design) |
| F-09 | Informational | No pause, no upgrade path, no recovery of stranded Ether | Accepted risk (deliberate) |

No **high** or **medium** severity issue was found.

---

## 3. Findings in detail

### F-01 — Uninitialised local credit variables · Low / Informational · **Fixed**

**Detector** `uninitialized-local` (Slither 0.11.4).

**Location** `EquipmentDepositEscrow.finalizeTimeout`, declarations of
`borrowerCredit` and `lenderCredit`.

**Description.** The two credit amounts were originally declared without an
initialiser and assigned in only some of the timeout branches. Although Solidity
zero-initialises local variables, relying on an implicit zero value together
with `_credit` ignoring `0` made future maintenance error-prone.

**Impact.** No exploitable impact, but implicit initialisation obscures intent
and weakens code auditability.

**Remediation.** Both variables are explicitly initialised to `0` with a comment
explaining that single-recipient timeout paths leave the other credit at zero.

```solidity
uint256 deposit = loan.deposit;
// Both credits are initialised explicitly: a timeout rule that assigns
// the whole deposit to one party leaves the other credit at zero, and
// {_credit} treats a zero amount as "no credit" rather than paying 0 wei.
uint256 borrowerCredit = 0;
uint256 lenderCredit = 0;
```

**Retest.** `slither-production-retest.txt` no longer reports
`uninitialized-local` (initial 11 results → 8 results in the final modular
build). All **80 tests** pass, including T-91, T-92, and T-93 asserting exact
timeout credits.

---

### F-02 — Block-timestamp dependence · Informational · **Accepted**

**Detector** `timestamp` (10 comparisons across 7 functions in
`EquipmentDepositEscrow.sol`, plus the creation-time check passed into
`EscrowMath.validateOfferTerms`).

**Description.** Every phase cutoff is compared against `block.timestamp`. A
validator proposing a block controls the timestamp within small protocol bounds
(~12 s on Ethereum).

**Why it is accepted.** A deadline-driven escrow is inherently defined by time
windows. The risk is strictly bounded:

* `MIN_PHASE_INTERVAL = 1 hours` guarantees every actor a window three orders of
  magnitude wider than feasible validator drift.
* Comparisons are asymmetric and disjoint: participant actions require
  `block.timestamp < cutoff`, whereas timeouts require
  `block.timestamp >= cutoff`. At every instant, exactly one path is valid
  (verified by T-50..T-80 at `t − 1`, `t`, and `t + 1`).
* Timestamp drift cannot alter payout totals or create funds: every settlement
  path allocates a fixed deposit exactly once.

---

### F-03 — Low-level call in `withdraw` · Low · **Accepted**

**Detector** `low-level-calls`.

**Location** `PullPaymentVault.withdraw(uint256)` (`contracts/base/PullPaymentVault.sol`).

**Description.** `withdraw` transfers Ether with
`payable(msg.sender).call{value: amount}("")` instead of `transfer` or `send`.

**Why it is the safer choice here.** `transfer`/`send` forward a 2 300-gas
stipend that breaks smart-contract wallets and multisigs. Low-level `call`
forwards sufficient gas while every associated hazard is mitigated:

| Risk | Control |
| --- | --- |
| Reentrancy | State zeroed **before** the call (CEI) **and** guarded by `nonReentrant` |
| Silent failure | Return flag `success` is checked; failure reverts with `TransferFailed()` |
| Gas griefing | Caller pays its own gas and can affect only its own withdrawal |
| Blocked payouts | Failed transfer reverts cleanly, preserving the credit without affecting other claimants |

Dynamic evidence: T-104 (Ether-rejecting claimant), T-105 (reentrant receiver).

---

### F-04 — Two pragma ranges in the compilation unit · Informational · **Accepted**

**Detector** `pragma`.

All four project Solidity files pin `pragma solidity 0.8.35;`, while
OpenZeppelin v5.7.0 (`ReentrancyGuard.sol` and `StorageSlot.sol`) declares
`pragma solidity ^0.8.20;`. Hardhat compiles the entire unit with a single
compiler (`0.8.35`), so no mismatch can occur.

---

### F-05 — `reentrancy-benign` in the test mock · Not applicable

Reported in `ReentrantBorrower` (`contracts/mocks/TestReceivers.sol`), which
exists solely to test reentrancy resistance and is never deployed.

---

### F-06 — `selfdestruct` deprecation warning in the test mock · Not applicable

`ForcedEtherSender` (`contracts/mocks/TestReceivers.sol`) deliberately models
forced Ether delivery for test T-108 under EIP-6780 (Cancun). Never deployed.

---

### F-07 — Unbounded permissionless offer creation · Low / Informational · **Accepted**

`createOffer` is permissionless so any two student societies can use the
deployment without a central gatekeeper. Creating an offer locks no funds and
cannot bind a borrower unless the referee consents and the borrower explicitly
funds the exact deposit. Spam is economically bounded by storage gas (~126 k gas
per offer). Off-chain clients should filter offers by known counterparties.

---

### F-08 — Last-second return report · Informational · **Accepted (by design)**

The borrower may call `reportReturn` at `reportBy − 1`, preventing the lender's
non-return timeout and opening the `challengeBy` window. Because a return report
never settles funds on its own and the lender retains a full ≥ 1 hour inspection
window to dispute, this asymmetry protects honest borrowers without exposing the
lender to unilateral loss (covered by T-60, T-70, T-92).

---

### F-09 — No pause, no upgrade path, no recovery of stranded Ether · Informational · **Accepted (deliberate)**

There is no `Ownable`, `Pausable`, proxy, or `sweep()`. Adding an admin key
would reintroduce the exact trusted-third-party custody risk the escrow removes.
Forced Ether cannot affect per-loan credits because `PullPaymentVault.withdraw`
reads only `_credits[loanId][msg.sender]`, never `address(this).balance` (T-108).

---

## 4. Solhint results

```
5 problems (0 errors, 5 warnings)

contracts/mocks/TestReceivers.sol
   2:1   warning  Found more than One contract per file. 3 contracts found!    one-contract-per-file
   9:5   warning  Immutable variables name ... capitalized SNAKE_CASE          immutable-vars-naming
  41:41  warning  Code contains empty blocks                                    no-empty-blocks
  52:5   warning  Immutable variables name ... capitalized SNAKE_CASE          immutable-vars-naming
  88:27  warning  Code contains empty blocks                                    no-empty-blocks
```

**0 errors and 0 warnings across all four production Solidity files.** All five
warnings originate solely from `contracts/mocks/TestReceivers.sol`.

---

## 5. Manual security review

### 5.1 Checks-effects-interactions

The only external call in the entire codebase is `PullPaymentVault.withdraw`.
It strictly checks the credit, zeroes `_credits[loanId][msg.sender]` and
decrements `totalEscrowed`, and only then executes the low-level Ether call. All
lifecycle settlement functions in `EquipmentDepositEscrow` update storage and
emit events without calling any external address.

### 5.2 Reentrancy protection

Protected by two independent layers: CEI ordering and OpenZeppelin v5.7.0
`ReentrancyGuard` (`nonReentrant`) in `PullPaymentVault`. Verified empirically by
T-105, where `ReentrantBorrower.receive()` attempts a nested `withdraw` call and
reverts while the outer call pays out exactly once.

### 5.3 Access control

Authorization is strictly per-loan rather than global:

| Function | Required caller |
| --- | --- |
| `acceptRefereeRole` | `loan.referee` |
| `fundLoan`, `reportReturn` | `loan.borrower` |
| `confirmReturn`, `openDispute` | `loan.lender` |
| `ruleDispute` | `loan.referee` |
| `finalizeTimeout` | anyone (permissionless by design) |
| `withdraw` | anyone, paying only `msg.sender`'s own credit |

`EscrowMath.validateOfferTerms` enforces three pairwise distinct, non-zero
addresses. T-21, T-27, T-30, T-32, T-35, and T-40 verify single-loan role
enforcement, and **T-110** explicitly verifies cross-loan role isolation when
the same accounts hold swapped roles across concurrent loans.

### 5.4 Input validation

Centralised in `EscrowMath.validateOfferTerms` (called by `createOffer`):
non-zero `itemId`, non-zero and pairwise distinct participants, `deposit > 0`,
`fallbackBps ≤ 10 000`, `fundBy > block.timestamp`, strictly increasing
deadlines, and at least `MIN_PHASE_INTERVAL` (1 hour) between consecutive
cutoffs. `fundLoan` validates exact `msg.value` and prior referee consent;
`ruleDispute` re-validates `borrowerShareBps ≤ 10 000`. Covered by T-04..T-13,
T-25, T-26, and T-40.

### 5.5 Prevention of repeated execution

Terminal status (`Settled` or `Expired`) is written before crediting, and every
phase transition requires a single exact source state. Duplicate funding (T-28),
reporting (T-29), disputing (T-34), timeout (T-94), cross-path double settlement
(T-106), and repeated withdrawal (T-101) all revert.

### 5.6 Secure Ether handling

Intake accepts Ether only via `fundLoan` with exact `msg.value == loan.deposit`.
Absence of `receive()`/`fallback()` rejects accidental plain Ether transfers
(**T-109**). Payout uses pull-only `withdraw` with `call` + success check.
`totalEscrowed` tracks the exact escrowed liability across multi-loan flows
(T-107), per-loan `credits + withdrawn == deposit` holds cleanly (**T-111**),
and forced Ether via `selfdestruct` cannot corrupt credits (T-108).

### 5.7 State-transition validation

Six states (`None` sentinel + four transient + two terminal). No function
accepts more than one source state; illegal transitions revert with
`InvalidLoanState` (T-23, T-33, T-36, T-41).

### 5.8 Denial of service

Zero unbounded loops. A reverting receiver blocks only its own withdrawal
(T-104). Every non-responsive participant (borrower, lender, or referee) is
bypassed cleanly by `finalizeTimeout`.

### 5.9 Timestamp limitations

See F-02. One-hour minimum phase spacing and disjoint `<` / `>=` inequalities
eliminate practical drift and boundary ambiguity.

### 5.10 Token and NFT safety

Not applicable — native Ether custody only; zero ERC-20/ERC-721 surface.

### 5.11 Integer arithmetic

Solidity 0.8.35 checked arithmetic throughout, with no `unchecked` blocks.
`EscrowMath.computeSplit` computes `borrowerCredit = (deposit * bps) / 10_000`
and `lenderCredit = deposit - borrowerCredit`. Because `deposit < 2^96` and
`bps ≤ 10_000`, multiplication cannot overflow (`< 2^110`), and the remainder
formula guarantees zero wei dust (T-39 for 999 wei at 3 333 bps; **T-111** for
1 wei at 5 000 bps).

### 5.12 On-chain privacy

Only a synthetic `bytes32` equipment hash, three addresses, deposit amount, and
timestamps are stored on-chain. Student names, IDs, equipment descriptions, and
damage photos remain strictly off-chain.

### 5.13 Emergency controls

Deliberately omitted (F-09) to preserve trust-minimized escrow semantics on the
Sepolia test network.

---

## 6. Summary and residual risk

By isolating Ether custody and pull payments in `PullPaymentVault`, pure math
and term validation in `EscrowMath`, and the external ABI in
`IEquipmentDepositEscrow`, the core state machine in `EquipmentDepositEscrow`
stays compact (314 lines) with a single external call path (`withdraw`), no
admin role, and no loops. Residual risks are social (referee bias or borrower
failing to inspect terms before funding) plus the explicitly accepted technical
trade-offs F-02, F-03, F-07, and F-09. The contract is tested and reviewed for
educational testnet deployment and is not claimed to be audited for mainnet
value.
