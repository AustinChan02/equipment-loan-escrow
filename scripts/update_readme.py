"""Fills the deployment table in README.md from deployment/deployment-info.json.

Run with:  python3 scripts/update_readme.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
INFO = ROOT / "deployment" / "deployment-info.json"
DEMO = ROOT / "deployment" / "sepolia-demo-log.json"

START, END = "<!-- DEPLOYMENT:START -->", "<!-- DEPLOYMENT:END -->"

PENDING = """<!-- DEPLOYMENT:START -->
_Not deployed yet. Run `npx hardhat run scripts/deploy.js --network sepolia`
and `python3 scripts/update_readme.py` to fill this table from the
deployment record._
<!-- DEPLOYMENT:END -->"""


def render(info, demo):
    rows = [
        ("Network", f"Sepolia (chain ID {info['chainId']})"),
        ("Contract address", f"`{info['address']}`"),
        ("Deployer address", f"`{info['deployer']}`"),
        ("Deployment transaction", f"`{info['transactionHash']}`"),
        ("Deployment block", str(info["blockNumber"])),
        ("Deployment time (UTC)", info["blockTimestamp"].replace("T", " ").replace(".000Z", "")),
        ("Deployment gas used", info["gasUsed"]),
        ("Compiler / optimizer", f"{info['compiler']['version']}, "
                                 f"{info['compiler']['optimizer']['runs']} runs, "
                                 f"{info['compiler']['evmVersion']}"),
        ("Etherscan (verified source)", info["etherscanUrl"] + "#code"),
        ("Etherscan (address)", info["etherscanUrl"]),
    ]
    table = "| Item | Value |\n| --- | --- |\n" + "\n".join(f"| {k} | {v} |" for k, v in rows)

    demo_line = ""
    if demo and demo.get("contract") == info["address"]:
        demo_line = (f"\nThe demonstration logged {len(demo['steps'])} confirmed Sepolia "
                     f"transactions; the full table is in\n"
                     f"[`deployment/sepolia-demo-log.md`](deployment/sepolia-demo-log.md).\n")

    return f"<!-- DEPLOYMENT:START -->\n{table}\n{demo_line}<!-- DEPLOYMENT:END -->"


def main():
    text = README.read_text()
    if START not in text or END not in text:
        raise SystemExit("deployment markers not found in README.md")

    info = json.loads(INFO.read_text()) if INFO.exists() else None
    if not info or info.get("network") != "sepolia":
        block = PENDING
        print("no Sepolia deployment recorded; leaving the table pending")
    else:
        demo = json.loads(DEMO.read_text()) if DEMO.exists() else None
        block = render(info, demo)
        print("filled the deployment table for", info["address"])

    head, _, rest = text.partition(START)
    _, _, tail = rest.partition(END)
    text = head + block + tail

    # the inline example in section 9.1 uses the same address
    address = info["address"] if (info and info.get("network") == "sepolia") else "0xYourContractAddress"
    text = text.replace("{{CONTRACT_ADDRESS}}", address)
    text = re.sub(
        r'getContractAt\("EquipmentDepositEscrow",\s*"(?:0xYourContractAddress|0x[0-9a-fA-F]{40})"\)',
        f'getContractAt("EquipmentDepositEscrow", "{address}")',
        text,
    )
    README.write_text(text)


if __name__ == "__main__":
    main()
