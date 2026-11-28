"""Builds the final report .docx from the official CSIT5760 template.

Two passes are needed because the table of contents must carry page numbers and
no word processor is available in the loop:

    python3 report/build_report.py --pass 1     # placeholder page numbers
    (convert _pass1.docx to PDF, then extract pages)
    python3 report/build_report.py --pass 2 --pages report/page-map.json

Usage without arguments builds the final document with whatever page map exists
(or placeholder numbers when none does).
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from docx_kit import ReportBuilder  # noqa: E402
import content_front  # noqa: E402
import content_back  # noqa: E402

TEMPLATE = ROOT.parent / "intro" / "CSIT5760_Final_Project_Template_Doc" / "CSIT5760_Final_Project_Report_Template.docx"
ASSETS = ROOT / "assets"
SHOTS = ROOT / "screenshots"
DEPLOYMENT_JSON = ROOT / "deployment" / "deployment-info.json"
DEMO_JSON = ROOT / "deployment" / "sepolia-demo-log.json"
ARTIFACT_JSON = ROOT / "artifacts" / "contracts" / "EquipmentDepositEscrow.sol" / "EquipmentDepositEscrow.json"
OUT_DOCX = HERE / "CSIT5760_Final_Project_Report.docx"
PASS1_DOCX = HERE / "_pass1.docx"

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def _artifact_bytecode_size():
    if ARTIFACT_JSON.exists():
        art = json.loads(ARTIFACT_JSON.read_text())
        code = art.get("deployedBytecode", "")
        if code.startswith("0x") and len(code) > 2:
            return (len(code) - 2) // 2
    return 6745


def _coverage_table():
    p = ROOT / "test" / "results" / "coverage-report.txt"
    if not p.exists():
        return None
    lines = p.read_text().splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith("File")), None)
    if start is None:
        return None
    end = next((i + 2 for i in range(start, len(lines)) if lines[i].startswith("All files")), start + 14)
    # Trim the rightmost empty Uncovered Lines column so the block fits cleanly in margins
    trimmed = []
    for ln in lines[start:end]:
        parts = ln.split("|")
        if len(parts) >= 6:
            trimmed.append("|".join(parts[:5]) + "|")
        else:
            trimmed.append(ln)
    return "\n".join(trimmed)


def load_data():
    default_size = _artifact_bytecode_size()
    data = {
        "deployed": False,
        "address": "pending",
        "deployer": "pending",
        "tx": "pending",
        "block": "pending",
        "time": "pending",
        "gas": "pending",
        "etherscan_url": "https://sepolia.etherscan.io/",
        "etherscan_code": "pending",
        "bytecode_size": default_size,
        "optimizer_runs": 200,
        "evm": "cancun",
        "oz": "5.7.0",
        "hardhat": "2.29.2",
        "demo_steps": [],
        "demo_count": 0,
        "repo_url": "https://github.com/AustinChan02/equipment-loan-escrow",
        "submission_date": f"{date.today().day} {MONTHS[date.today().month - 1]} {date.today().year}",
    }
    if DEPLOYMENT_JSON.exists():
        info = json.loads(DEPLOYMENT_JSON.read_text())
        if info.get("network") == "sepolia":
            data.update(
                deployed=True,
                address=info["address"],
                deployer=info["deployer"],
                tx=info["transactionHash"],
                block=info["blockNumber"],
                time=info["blockTimestamp"].replace("T", " ").replace(".000Z", " UTC"),
                gas=info["gasUsed"],
                etherscan_url=info["etherscanUrl"],
                etherscan_code=info["etherscanUrl"] + "#code",
                bytecode_size=info.get("bytecodeSize", default_size),
                optimizer_runs=info["compiler"]["optimizer"].get("runs", 200),
                evm=info["compiler"].get("evmVersion", "cancun"),
                oz=info.get("openzeppelinVersion", "5.7.0"),
                hardhat=info.get("hardhatVersion", "2.29.2"),
            )
    if DEMO_JSON.exists() and data["deployed"]:
        log = json.loads(DEMO_JSON.read_text())
        if log.get("contract") == data["address"]:
            data["demo_steps"] = log.get("steps", [])
            data["demo_count"] = len(data["demo_steps"])
    return data


def read(path):
    p = ROOT / path
    return p.read_text() if p.exists() else f"/* missing: {path} */"


def build_body(b, data, skip_abstract=False):
    """Emits front matter after the title page plus the whole body."""
    if not skip_abstract:
        content_front.abstract(b, data)
    content_front.chapter1(b, data)
    content_front.chapter2(b, data, ASSETS)
    content_back.chapter3(b, data, None)
    content_back.chapter4(b, data, SHOTS)
    content_back.chapter5(b, data, SHOTS, _coverage_table())
    content_back.chapter6(b, data)
    content_back.chapter7(b, data)
    content_back.references(b)

    b.page_break()
    content_back.appendix_source(
        b,
        read("contracts/interfaces/IEquipmentDepositEscrow.sol"),
        read("contracts/libraries/EscrowMath.sol"),
        read("contracts/base/PullPaymentVault.sol"),
        read("contracts/EquipmentDepositEscrow.sol"),
        read("contracts/mocks/TestReceivers.sol"),
        ROOT / "deployment" / "EquipmentDepositEscrow_flat.sol",
    )
    b.page_break()
    content_back.appendix_scripts(
        b,
        read("scripts/deploy.js"),
        read("scripts/verify.js"),
        read("scripts/demo.js"),
        read("hardhat.config.js"),
        read("package.json"),
    )
    b.page_break()
    content_back.appendix_tests(
        b,
        read("test/helpers.js"),
        read("test/03-boundaries.test.js"),
        read("test/results/test-output.txt"),
        read("test/results/coverage-report.txt"),
        read("test/results/gas-report.txt"),
    )
    b.page_break()
    content_back.appendix_audit(
        b,
        read("audit/slither-production-retest.txt"),
        read("audit/solhint-report.txt"),
    )
    b.page_break()
    content_back.appendix_evidence(b, data)
    b.page_break()
    content_back.appendix_diagrams_metadata(b, ASSETS)
    b.page_break()
    content_back.checklist(b, data)


def collect_headings(data):
    probe = ReportBuilder(TEMPLATE, "CSIT5760 | Final Project Report")
    build_body(probe, data)
    return probe.headings


def render(data, headings, page_numbers=None, out=PASS1_DOCX):
    b = ReportBuilder(TEMPLATE, "CSIT5760 | Final Project Report")
    content_front.title_page(b, data)
    content_front.abstract(b, data)
    b.h1("Table of Contents")
    b.headings.pop()  # the TOC heading itself is not an entry
    toc = [(lvl, text) for lvl, text in headings if lvl <= 2]
    b.toc_entries(toc, page_numbers)
    b.page_break()
    build_body(b, data, skip_abstract=True)
    b.save(out)
    return toc


def extract_page_map(pdf_text_pages, headings):
    """Finds the first body page on which each heading appears."""
    normal = [re.sub(r"\s+", "", t).lower() for t in pdf_text_pages]
    toc_pages = [i for i, t in enumerate(normal) if "....." in t]
    body_start = (max(toc_pages) + 1) if toc_pages else 1

    mapping = {}
    missing = []
    cursor = body_start
    for level, text in headings:
        if level > 2:
            continue
        needle = re.sub(r"\s+", "", text).lower()[:34]
        found = None
        for i in range(cursor, len(normal)):
            if needle in normal[i]:
                found = i
                break
        if found is None:
            missing.append(text)
            mapping[text] = None
        else:
            mapping[text] = found + 1
            cursor = found
    return mapping, missing, body_start, len(normal)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pass", dest="pass_", type=int, default=2)
    ap.add_argument("--pages", default=str(HERE / "page-map.json"))
    ap.add_argument("--out", default=str(OUT_DOCX))
    ap.add_argument("--print-headings", action="store_true")
    args = ap.parse_args()

    data = load_data()
    headings = collect_headings(data)

    if args.print_headings:
        for lvl, text in headings:
            print(lvl, text)
        return

    pages_path = Path(args.pages)
    numbers = None
    if args.pass_ == 2 and pages_path.exists():
        mapping = json.loads(pages_path.read_text())
        toc = [(lvl, text) for lvl, text in headings if lvl <= 2]
        numbers = [mapping.get(text) or "--" for lvl, text in toc]

    out = PASS1_DOCX if args.pass_ == 1 else Path(args.out)
    toc = render(data, headings, numbers, out)

    print(f"wrote {out}  ({len(toc)} TOC entries, deployed={data['deployed']})")
    if numbers:
        print("page numbers:", ", ".join(str(n) for n in numbers[:12]), "…")


if __name__ == "__main__":
    main()
