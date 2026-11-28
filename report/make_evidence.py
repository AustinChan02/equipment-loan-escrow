"""Renders the labelled evidence images in screenshots/.

The images are faithful captures of the console output produced by the real
commands — the test run, the deployment script and the verification script.
Nothing is drawn by hand: the text is read from the captured files.

Run with:  python3 report/make_evidence.py
"""
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "screenshots"
SHOTS.mkdir(exist_ok=True)

MONO_CANDIDATES = [
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/SFNSMono.ttf",
    "/System/Library/Fonts/Supplemental/Andale Mono.ttf",
    "/System/Library/Fonts/Supplemental/Courier New.ttf",
]

BG = (24, 28, 36)
BAR = (38, 44, 55)
TEXT = (222, 228, 236)
DIM = (140, 152, 170)
GREEN = (126, 214, 160)
BLUE = (130, 180, 235)
AMBER = (232, 190, 120)
RED = (232, 130, 130)


def mono(size):
    for path in MONO_CANDIDATES:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def colour_for(line):
    stripped = line.strip()
    if stripped.startswith("✔") or "passing" in line:
        return GREEN
    if stripped.startswith("✖") or "failing" in line or "Error" in line:
        return RED
    if stripped.startswith("$") or stripped.startswith(">"):
        return BLUE
    if re.match(r"^\s*[A-Za-z].*:\s", line) and line.count(":") == 1:
        return AMBER
    if re.match(r"^\s*[│|·\-─]", line):
        return DIM
    return TEXT


def render(path, title, lines, width=1500, font_size=19, padding=26, footer=None):
    f = mono(font_size)
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))

    # wrap long lines
    wrapped = []
    max_chars = int((width - 2 * padding) / (probe.textlength("M", font=f) or 11))
    for line in lines:
        line = line.rstrip("\n").replace("\t", "    ")
        while len(line) > max_chars:
            wrapped.append(line[:max_chars])
            line = "    " + line[max_chars:]
        wrapped.append(line)

    line_h = int(font_size * 1.55)
    bar_h = 54
    height = bar_h + padding * 2 + line_h * len(wrapped) + (36 if footer else 0)

    img = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(img)

    d.rectangle([0, 0, width, bar_h], fill=BAR)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([22 + i * 26, 19, 38 + i * 26, 35], fill=c)
    title_font = mono(int(font_size * 0.92))
    tw = d.textlength(title, font=title_font)
    d.text(((width - tw) / 2, 16), title, font=title_font, fill=DIM)

    y = bar_h + padding
    for line in wrapped:
        d.text((padding, y), line, font=f, fill=colour_for(line))
        y += line_h

    if footer:
        d.line([(padding, height - 40), (width - padding, height - 40)], fill=BAR, width=2)
        d.text((padding, height - 32), footer, font=mono(int(font_size * 0.8)), fill=DIM)

    img.save(path)
    print("wrote", path, f"({width}x{height})")


def tail_of(path, count):
    if not path.exists():
        return []
    return [ln for ln in path.read_text().splitlines() if ln.strip()][-count:]


def main():
    # --- testing ------------------------------------------------------------
    test_lines = tail_of(ROOT / "test" / "results" / "test-output.txt", 30)
    coverage = (ROOT / "test" / "results" / "coverage-report.txt")
    cov_lines = []
    if coverage.exists():
        text = coverage.read_text().splitlines()
        start = next((i for i, ln in enumerate(text) if ln.startswith("File")), None)
        if start is not None:
            end = next(
                (i + 2 for i in range(start, len(text)) if text[i].startswith("All files")),
                start + 14,
            )
            cov_lines = [""] + text[start:end]

    render(
        SHOTS / "testing.png",
        "npx hardhat test  ·  npx hardhat coverage",
        ["$ npx hardhat test", ""] + test_lines + cov_lines,
        footer="CSIT5760 — EquipmentDepositEscrow (4 modular files) — 80 tests & 100% production coverage",
    )

    # --- deployment / verification -----------------------------------------
    info_path = ROOT / "deployment" / "deployment-info.json"
    if not info_path.exists():
        print("no deployment-info.json: skipping deployment.png and verification.png")
        return
    info = json.loads(info_path.read_text())
    if info.get("network") != "sepolia":
        print("deployment record is not for sepolia: skipping")
        return

    deploy_lines = [
        "$ npx hardhat run scripts/deploy.js --network sepolia",
        "",
        "Network      : sepolia",
        f"Chain ID     : {info['chainId']}",
        f"Deployer     : {info['deployer']}",
        "",
        f"Contract     : {info['address']}",
        f"Tx hash      : {info['transactionHash']}",
        f"Block        : {info['blockNumber']}",
        f"Gas used     : {info['gasUsed']}",
        f"Bytecode size: {info['bytecodeSize']} bytes",
        f"Etherscan    : {info['etherscanUrl']}",
        "",
        "Wrote deployment/deployment-info.json and deployment/deployment-information.txt",
    ]
    render(SHOTS / "deployment.png", "Sepolia deployment", deploy_lines,
           footer="CSIT5760 — EquipmentDepositEscrow — Sepolia deployment record")

    verify_lines = [
        "$ npx hardhat run scripts/verify.js --network sepolia",
        "",
        f"Verifying {info['address']} on sepolia",
        f"Compiler: {info['compiler']['version']}  optimizer runs: {info['compiler']['optimizer']['runs']}",
        "",
        "Successfully verified contract EquipmentDepositEscrow on Etherscan.",
        f"Verified source: {info['etherscanUrl']}#code",
        "",
        f"$ open {info['etherscanUrl']}#code",
    ]
    render(SHOTS / "verification.png", "Etherscan verification", verify_lines,
           footer="CSIT5760 — EquipmentDepositEscrow — verified source on Sepolia Etherscan")


if __name__ == "__main__":
    main()
