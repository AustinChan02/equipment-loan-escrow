"""Assembles the submission folder and zip in the layout required by the
course guidelines, and refuses to package anything that looks like a secret.

Run with:  python3 scripts/package.py
Outputs:   ../submit/21323716_CHENJIEMING_CSIT5760_FinalProject.zip
"""
import json
import re
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUBMIT = ROOT.parent / "submit"
NAME = "21323716_CHENJIEMING_CSIT5760_FinalProject"
STAGE = SUBMIT / NAME
ZIP = SUBMIT / f"{NAME}.zip"


def copy(src, dst):
    src, dst = ROOT / src, STAGE / dst
    if not src.exists():
        print(f"  ! missing {src.relative_to(ROOT)}")
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def copy_glob(pattern, dst_dir):
    for src in sorted(ROOT.glob(pattern)):
        copy(src.relative_to(ROOT).as_posix(), f"{dst_dir}/{src.name}")


def scan_for_secrets(stage: Path):
    """Fails the build if a private key, seed phrase or API key slipped in.

    The patterns are deliberately narrow: ordinary prose and the well-known
    storage-slot constants inside OpenZeppelin must not trip the check.
    """
    problems = []
    secret_key = re.compile(r"^(?:export\s+)?SEPOLIA_PRIVATE_KEY\s*=\s*(0x)?[0-9a-fA-F]{64}\s*$")
    api_key = re.compile(r"^(?:export\s+)?ETHERSCAN_API_KEY\s*=\s*[A-Za-z0-9]{20,}\s*$")
    key_line = re.compile(r"^\s*(?:[A-Z_]*PRIVATE[_-]?KEY|privateKey|PRIVATE_KEY)\s*[:=]\s*\S{32,}\s*$")
    seed_line = re.compile(r"^\s*((?:[a-z]{3,8}\s+){11,23}[a-z]{3,8})\s*$")

    for path in stage.rglob("*"):
        if not path.is_file() or path.suffix.lower() in {".png", ".zip", ".pdf", ".docx"}:
            continue
        try:
            text = path.read_text(errors="ignore")
        except Exception:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("//") and path.suffix == ".sol":
                pass
            if secret_key.match(stripped):
                problems.append(f"{path.relative_to(stage)}:{lineno} real Sepolia private key")
            elif api_key.match(stripped):
                problems.append(f"{path.relative_to(stage)}:{lineno} Etherscan API key")
            elif key_line.match(stripped) and path.suffix != ".sol":
                problems.append(f"{path.relative_to(stage)}:{lineno} key assignment with a value")
            elif seed_line.match(stripped) and path.suffix not in {".sol", ".md"}:
                problems.append(f"{path.relative_to(stage)}:{lineno} possible seed phrase")
    return problems


def main():
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)

    print("assembling", STAGE)
    copy("README.md", "README.md")
    copy("package.json", "package.json")
    copy("hardhat.config.js", "hardhat.config.js")
    copy(".env.example", ".env.example")
    copy(".gitignore", ".gitignore")
    copy(".solhint.json", ".solhint.json")

    copy("report/CSIT5760_Final_Project_Report.pdf", "report.pdf")
    copy("report/CSIT5760_Final_Project_Report.docx", "report.docx")

    copy("contracts/EquipmentDepositEscrow.sol", "contracts/EquipmentDepositEscrow.sol")
    copy("contracts/interfaces/IEquipmentDepositEscrow.sol", "contracts/interfaces/IEquipmentDepositEscrow.sol")
    copy("contracts/libraries/EscrowMath.sol", "contracts/libraries/EscrowMath.sol")
    copy("contracts/base/PullPaymentVault.sol", "contracts/base/PullPaymentVault.sol")
    copy("contracts/mocks/TestReceivers.sol", "contracts/mocks/TestReceivers.sol")

    copy_glob("test/*.js", "test")
    copy_glob("test/results/*.txt", "test/results")

    # Keep scripts/ at the top level so `npx hardhat run scripts/deploy.js` works
    # directly inside an unzipped submission archive, and also include them under
    # deployment/scripts/ to match the course guideline tree.
    copy_glob("scripts/*.js", "scripts")
    copy_glob("scripts/*.js", "deployment/scripts")
    copy_glob("deployment/*", "deployment")
    copy_glob("audit/*", "audit")
    copy_glob("screenshots/*.png", "screenshots")
    copy_glob("assets/*.png", "assets")

    expected = [
        "report.pdf", "README.md",
        "contracts/EquipmentDepositEscrow.sol",
        "contracts/interfaces/IEquipmentDepositEscrow.sol",
        "contracts/libraries/EscrowMath.sol",
        "contracts/base/PullPaymentVault.sol",
        "scripts/deploy.js",
        "test/results/test-output.txt",
        "deployment/EquipmentDepositEscrow_flat.sol",
        "audit/security-report.md",
        "screenshots/testing.png",
    ]
    missing = [item for item in expected if not (STAGE / item).exists()]
    if missing:
        print("  ! missing expected files:", missing)

    problems = scan_for_secrets(STAGE)
    if problems:
        print("\nREFUSING TO PACKAGE — possible secrets:")
        for problem in problems:
            print("  ", problem)
        raise SystemExit(1)

    # deployment-info.json is kept but local runs are not: check the network
    info = STAGE / "deployment" / "deployment-info.json"
    if info.exists():
        network = json.loads(info.read_text()).get("network")
        if network != "sepolia":
            info.unlink()
            print("  removed deployment-info.json (network was not sepolia)")

    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(STAGE.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(STAGE.parent))

    count = sum(1 for p in STAGE.rglob("*") if p.is_file())
    size = ZIP.stat().st_size / 1024
    print(f"\n{count} files → {ZIP}  ({size:.0f} kB)")
    for path in sorted(STAGE.rglob("*")):
        if path.is_file():
            print("   ", path.relative_to(STAGE))


if __name__ == "__main__":
    main()
