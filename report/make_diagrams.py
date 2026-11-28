"""Generates the architecture and state-machine diagrams used in the report.

The canvases are deliberately narrow (1150 px) so that, when placed at the
6.55 in text width of the report, the 18–21 px labels land at roughly 8 pt and
stay legible in print.

Run with:  python3 report/make_diagrams.py
Outputs:   assets/architecture.png, assets/state-machine.png
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

FONT_DIR = Path("/System/Library/Fonts/Supplemental")
FONT_REGULAR = FONT_DIR / "Arial.ttf"
FONT_BOLD = FONT_DIR / "Arial Bold.ttf"
FONT_ITALIC = FONT_DIR / "Arial Italic.ttf"

INK = (26, 32, 44)
MUTED = (90, 103, 122)
BLUE = (0, 76, 153)
BLUE_SOFT = (234, 242, 248)
BLUE_EDGE = (140, 175, 210)
GREEN = (22, 110, 74)
GREEN_SOFT = (226, 244, 235)
GREEN_EDGE = (140, 200, 172)
AMBER = (150, 92, 12)
AMBER_SOFT = (253, 243, 224)
AMBER_EDGE = (222, 188, 120)
GREY_SOFT = (244, 246, 249)
GREY_EDGE = (205, 212, 222)
GREY = (110, 122, 138)


def font(size, bold=False, italic=False):
    path = FONT_BOLD if bold else (FONT_ITALIC if italic else FONT_REGULAR)
    return ImageFont.truetype(str(path), size)


def rounded(draw, box, radius=10, fill=(255, 255, 255), outline=GREY_EDGE, width=2):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def wrapped(draw, text, box, size, bold=False, color=INK, italic=False, gap=4, align="center"):
    f = font(size, bold, italic)
    max_width = box[2] - box[0] - 14
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        current = ""
        for word in words:
            trial = f"{current} {word}".strip()
            if draw.textlength(trial, font=f) <= max_width or not current:
                current = trial
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)

    metrics = [draw.textbbox((0, 0), line, font=f) for line in lines]
    heights = [m[3] - m[1] for m in metrics]
    total = sum(heights) + gap * (len(lines) - 1)
    y = (box[1] + box[3]) / 2 - total / 2
    for line, m, h in zip(lines, metrics, heights):
        w = draw.textlength(line, font=f)
        x = (box[0] + box[2]) / 2 - w / 2 if align == "center" else box[0] + 7
        draw.text((x, y - m[1]), line, font=f, fill=color)
        y += h + gap
    return y


def left(draw, text, xy, size=17, bold=False, color=INK, italic=False):
    draw.text(xy, text, font=font(size, bold, italic), fill=color)


def right(draw, text, xy_right, size=17, bold=False, color=INK, italic=False):
    f = font(size, bold, italic)
    w = draw.textlength(text, font=f)
    draw.text((xy_right[0] - w, xy_right[1]), text, font=f, fill=color)


def _dash(draw, start, end, color, width, dash=9, space=7):
    x1, y1 = start
    x2, y2 = end
    length = math.hypot(x2 - x1, y2 - y1)
    if not length:
        return
    dx, dy = (x2 - x1) / length, (y2 - y1) / length
    pos = 0.0
    while pos < length:
        seg = min(pos + dash, length)
        draw.line([(x1 + dx * pos, y1 + dy * pos), (x1 + dx * seg, y1 + dy * seg)], fill=color, width=width)
        pos += dash + space


def arrow(draw, start, end, color=BLUE, width=3, head=10, dashed=False):
    if dashed:
        _dash(draw, start, end, color, width)
    else:
        draw.line([start, end], fill=color, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    for sign in (-0.5, 0.5):
        px = end[0] - head * math.cos(angle + sign)
        py = end[1] - head * math.sin(angle + sign)
        draw.line([end, (px, py)], fill=color, width=width)


# ---------------------------------------------------------------------------
def architecture():
    W, H = 1150, 830
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)

    # ---------------- participants -----------------------------------------
    rounded(d, (22, 22, 330, 808), radius=14, fill=GREY_SOFT, outline=GREY_EDGE)
    left(d, "PARTICIPANTS · 3 EOAs", (40, 36), size=16, bold=True, color=MUTED)

    roles = [
        ("Lender", "createOffer · confirmReturn\nopenDispute · withdraw", BLUE_SOFT, BLUE_EDGE),
        ("Borrower", "fundLoan · reportReturn\nwithdraw", BLUE_SOFT, BLUE_EDGE),
        ("Referee", "acceptRefereeRole\nruleDispute", AMBER_SOFT, AMBER_EDGE),
    ]
    y = 66
    for title, sub, fill, edge in roles:
        rounded(d, (40, y, 312, y + 104), radius=9, fill=fill, outline=edge)
        wrapped(d, title, (40, y + 10, 312, y + 44), 21, bold=True)
        wrapped(d, sub, (40, y + 42, 312, y + 96), 16, color=MUTED)
        y += 120

    rounded(d, (40, 452, 312, 786), radius=9, fill=AMBER_SOFT, outline=AMBER_EDGE)
    left(d, "OFF-CHAIN EVIDENCE", (56, 466), size=16, bold=True, color=AMBER)
    for i, line in enumerate(
        ["handover photos", "inspection notes", "damage reports", "chat logs", "",
         "Reviewed by the referee.", "Never written on-chain:",
         "no personal data is published."]
    ):
        left(d, line, (56, 496 + i * 30), size=16, color=MUTED)

    # ---------------- tooling ----------------------------------------------
    rounded(d, (356, 22, 664, 808), radius=14, fill=GREY_SOFT, outline=GREY_EDGE)
    left(d, "TOOLING", (374, 36), size=16, bold=True, color=MUTED)

    tools = [
        ("Remix IDE", "manual calls\nRemix Analysis", 66),
        ("MetaMask", "signs for the\nselected role", 200),
        ("Hardhat 2.29.2", "80 tests · deploy\nverify · demo", 334),
    ]
    for title, sub, y0 in tools:
        rounded(d, (374, y0, 646, y0 + 112), radius=9, fill="white", outline=BLUE_EDGE)
        wrapped(d, title, (374, y0 + 10, 646, y0 + 44), 21, bold=True, color=BLUE)
        wrapped(d, sub, (374, y0 + 46, 646, y0 + 104), 16, color=MUTED)

    rounded(d, (374, 486, 646, 786), radius=9, fill="white", outline=BLUE_EDGE)
    left(d, "BUILD SETTINGS", (390, 500), size=16, bold=True, color=BLUE)
    for i, line in enumerate(
        ["solidity 0.8.35", "optimizer 200 runs", "evmVersion cancun", "OpenZeppelin 5.7.0", "",
         "Identical for the", "deployment and for", "Etherscan verification"]
    ):
        left(d, line, (390, 532 + i * 30), size=16, color=MUTED)

    # ---------------- chain -------------------------------------------------
    rounded(d, (690, 22, 1128, 508), radius=14, fill=BLUE_SOFT, outline=BLUE_EDGE)
    left(d, "SEPOLIA · chain id 11155111", (708, 36), size=16, bold=True, color=BLUE)

    rounded(d, (708, 66, 1110, 472), radius=10, fill="white", outline=BLUE, width=3)
    wrapped(d, "EquipmentDepositEscrow.sol", (708, 76, 1110, 112), 23, bold=True, color=BLUE)
    left(d, "1 deployed contract · 4 source modules · no admin", (726, 118), size=14.5, italic=True, color=MUTED)
    d.line([(726, 144), (1092, 144)], fill=BLUE_EDGE, width=2)

    rows = [
        ("Modules", ["IEquipmentDepositEscrow (ABI/errors)", "EscrowMath (validation + split)", "PullPaymentVault (ETH + nonReentrant)"]),
        ("State", ["3 roles + deposit + 4 cutoffs (4 slots)", "loanId → account → credit ledger"]),
        ("Rules", ["actions: ts < cutoff · timeouts: ts ≥ cutoff", "payouts: pull only (no push)"]),
    ]
    y = 156
    for head, body in rows:
        left(d, head, (726, y), size=16, bold=True)
        for i, line in enumerate(body):
            left(d, line, (812, y + i * 22), size=14.5, color=MUTED)
        y += 22 * len(body) + 14

    wrapped(d, "finalizeTimeout is permissionless: any account can settle a loan whose party went silent",
            (726, 396, 1092, 452), 15, italic=True, color=MUTED)

    # ---------------- public evidence --------------------------------------
    rounded(d, (690, 530, 1128, 808), radius=14, fill=GREEN_SOFT, outline=GREEN_EDGE)
    left(d, "PUBLIC EVIDENCE · Etherscan", (708, 544), size=16, bold=True, color=GREEN)
    for i, line in enumerate(
        ["verified source at the address", "every transition emits an event",
         "receipts prove each payout", "anyone can recompute the credits"]
    ):
        left(d, "•", (708, 580 + i * 32), size=17, color=GREEN)
        left(d, line, (728, 580 + i * 32), size=16)
    rounded(d, (726, 726, 1104, 780), radius=8, fill="white", outline=GREEN_EDGE)
    wrapped(d, "balance == totalEscrowed in every tested scenario", (726, 726, 1104, 780), 16, bold=True, color=GREEN)

    # ---------------- arrows ------------------------------------------------
    for yy in (118, 250, 382):
        d.line([(312, yy), (346, yy)], fill=BLUE, width=3)
    d.line([(346, 118), (346, 382)], fill=BLUE, width=3)
    arrow(d, (346, 250), (374, 250), color=BLUE)

    arrow(d, (255, 452), (255, 410), color=AMBER, dashed=True, head=9)
    right(d, "reviews", (243, 422), size=15, italic=True, color=AMBER)

    for yy in (122, 256, 390):
        arrow(d, (646, yy), (708, yy), color=BLUE)

    arrow(d, (902, 472), (902, 530), color=GREEN)
    right(d, "events", (890, 486), size=15, color=GREEN)

    img.save(ASSETS / "architecture.png")
    print("wrote", ASSETS / "architecture.png")


# ---------------------------------------------------------------------------
def state_machine():
    W, H = 1150, 700
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)

    bw, bh, top = 190, 74, 34
    xs = {"offered": 16, "funded": 288, "reported": 560, "disputed": 832}

    def state(key, label, fill, edge, color=INK):
        x = xs[key]
        rounded(d, (x, top, x + bw, top + bh), radius=12, fill=fill, outline=edge, width=3)
        wrapped(d, label, (x, top, x + bw, top + bh), 20, bold=True, color=color)

    state("offered", "Offered", BLUE_SOFT, BLUE_EDGE)
    state("funded", "Funded", BLUE_SOFT, BLUE_EDGE)
    state("reported", "Return reported", BLUE_SOFT, BLUE_EDGE)
    state("disputed", "Disputed", AMBER_SOFT, AMBER_EDGE)

    mid = top + bh / 2

    def gap_label(left_key, right_key, text, color):
        centre = (xs[left_key] + bw + xs[right_key]) / 2
        f = font(15, True)
        w = d.textlength(text, font=f)
        d.text((centre - w / 2, 4), text, font=f, fill=color)

    gap_l = xs["offered"] + bw
    arrow(d, (gap_l, mid), (xs["funded"], mid), color=BLUE)
    gap_label("offered", "funded", "fundLoan()", BLUE)

    gap_l = xs["funded"] + bw
    arrow(d, (gap_l, mid), (xs["reported"], mid), color=BLUE)
    gap_label("funded", "reported", "reportReturn()", BLUE)

    gap_l = xs["reported"] + bw
    arrow(d, (gap_l, mid), (xs["disputed"], mid), color=AMBER)
    gap_label("reported", "disputed", "openDispute()", AMBER)

    settled = (300, 400, 1128, 490)
    rounded(d, settled, radius=12, fill=GREEN_SOFT, outline=GREEN_EDGE, width=3)
    wrapped(d, "Settled", (300, 402, 1128, 436), 21, bold=True, color=GREEN)
    wrapped(d, "credits assigned — each party pulls its own share with withdraw(loanId)",
            (300, 434, 1128, 480), 16, color=MUTED)

    expired = (16, 400, 212, 474)
    rounded(d, expired, radius=12, fill=GREY_SOFT, outline=GREY_EDGE, width=3)
    wrapped(d, "Expired", expired, 20, bold=True, color=MUTED)
    wrapped(d, "no credit is ever created", (16, 480, 240, 508), 15, italic=True, color=MUTED)

    bottom = settled[1]

    x_o = xs["offered"] + bw / 2
    arrow(d, (x_o, top + bh), (x_o, expired[1]), color=GREY, dashed=True)
    left(d, "timeout", (x_o + 10, 250), size=15, bold=True, color=MUTED)
    left(d, "at fundBy", (x_o + 10, 272), size=15, color=MUTED)

    x_f = xs["funded"] + bw / 2
    arrow(d, (x_f, top + bh), (x_f, bottom), color=GREEN, dashed=True)
    left(d, "timeout", (x_f + 10, 200), size=15, bold=True, color=GREEN)
    left(d, "at reportBy", (x_f + 10, 222), size=15, color=GREEN)
    left(d, "lender keeps", (x_f + 10, 250), size=14, color=MUTED)
    left(d, "the deposit", (x_f + 10, 268), size=14, color=MUTED)

    x_r1 = xs["reported"] + 58
    arrow(d, (x_r1, top + bh), (x_r1, bottom), color=BLUE)
    right(d, "confirmReturn()", (x_r1 - 10, 150), size=15, bold=True, color=BLUE)
    right(d, "refund to borrower", (x_r1 - 10, 172), size=14, color=MUTED)

    x_r2 = xs["reported"] + 146
    arrow(d, (x_r2, top + bh), (x_r2, bottom), color=GREEN, dashed=True)
    left(d, "timeout", (x_r2 + 8, 250), size=15, bold=True, color=GREEN)
    left(d, "at challengeBy", (x_r2 + 8, 272), size=15, color=GREEN)

    x_d1 = xs["disputed"] + 58
    arrow(d, (x_d1, top + bh), (x_d1, bottom), color=AMBER)
    right(d, "ruleDispute()", (x_d1 - 10, 150), size=15, bold=True, color=AMBER)
    right(d, "split", (x_d1 - 10, 172), size=14, color=MUTED)

    x_d2 = xs["disputed"] + 146
    arrow(d, (x_d2, top + bh), (x_d2, bottom), color=GREEN, dashed=True)
    left(d, "timeout", (x_d2 + 8, 250), size=15, bold=True, color=GREEN)
    left(d, "at ruleBy", (x_d2 + 8, 272), size=15, color=GREEN)
    left(d, "fallback split", (x_d2 + 8, 296), size=14, color=MUTED)

    # legend
    rounded(d, (16, 540, 556, 682), radius=10, fill=GREY_SOFT, outline=GREY_EDGE)
    left(d, "Deadline grammar", (34, 552), size=17, bold=True)
    for i, line in enumerate([
        "fundBy < reportBy < challengeBy < ruleBy",
        "each gap ≥ MIN_PHASE_INTERVAL (1 hour)",
        "actions: block.timestamp < cutoff",
        "timeouts: block.timestamp ≥ cutoff",
    ]):
        left(d, line, (34, 584 + i * 26), size=16, color=MUTED)

    rounded(d, (576, 540, 1128, 682), radius=10, fill=GREEN_SOFT, outline=GREEN_EDGE)
    left(d, "Why every loan can always finish", (594, 552), size=17, bold=True, color=GREEN)
    for i, line in enumerate([
        "The terminal status is written before any credit,",
        "so a loan can settle only once.",
        "The timeout rules are fixed at creation and need",
        "no action from the party that went silent.",
    ]):
        left(d, line, (594, 584 + i * 26), size=16, color=MUTED)

    img.save(ASSETS / "state-machine.png")
    print("wrote", ASSETS / "state-machine.png")


# ---------------------------------------------------------------------------
def sequence_dispute():
    """Generates a sequence diagram showing a disputed loan through pull withdrawals."""
    W, H = 1150, 760
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)

    actors = [
        ("Lender", 125, BLUE_SOFT, BLUE_EDGE, BLUE),
        ("Borrower", 375, BLUE_SOFT, BLUE_EDGE, BLUE),
        ("Referee", 625, AMBER_SOFT, AMBER_EDGE, AMBER),
        ("Escrow + Vault", 915, GREEN_SOFT, GREEN_EDGE, GREEN),
    ]

    top_y = 26
    box_h = 56
    box_w = 186
    end_y = 720

    for name, cx, fill, edge, col in actors:
        w = 240 if "Escrow" in name else box_w
        rounded(d, (cx - w / 2, top_y, cx + w / 2, top_y + box_h), radius=10, fill=fill, outline=edge, width=2)
        wrapped(d, name, (cx - w / 2, top_y, cx + w / 2, top_y + box_h), 19, bold=True, color=col)
        _dash(d, (cx, top_y + box_h), (cx, end_y), GREY_EDGE, 2, dash=8, space=6)

    def msg(y, x1, x2, label, sub="", color=BLUE, dashed=False):
        arrow(d, (x1, y), (x2, y), color=color, width=3, head=10, dashed=dashed)
        mid_x = (x1 + x2) / 2
        f = font(15, bold=True)
        tw = d.textlength(label, font=f)
        d.text((mid_x - tw / 2, y - 24), label, font=f, fill=color)
        if sub:
            fs = font(13.5, italic=True)
            sw = d.textlength(sub, font=fs)
            d.text((mid_x - sw / 2, y + 6), sub, font=fs, fill=MUTED)

    lx, bx, rx, ex = 125, 375, 625, 915

    msg(135, lx, ex, "1. createOffer(itemId, borrower, referee, deposit, 4 cutoffs, fallbackBps)",
        "EscrowMath.validateOfferTerms() → Status.Offered", BLUE)
    msg(200, rx, ex, "2. acceptRefereeRole(loanId)  [ts < fundBy]",
        "refereeAccepted = true", AMBER)
    msg(265, bx, ex, "3. fundLoan(loanId)  {value: deposit}  [ts < fundBy]",
        "totalEscrowed += deposit → Status.Funded", BLUE)
    msg(330, bx, ex, "4. reportReturn(loanId)  [ts < reportBy]",
        "Status.ReturnReported", BLUE)
    msg(395, lx, ex, "5. openDispute(loanId)  [ts < challengeBy]",
        "Status.Disputed (off-chain evidence reviewed by referee)", AMBER)

    # Branch box for ruling vs fallback timeout
    rounded(d, (35, 442, 1115, 575), radius=10, fill=GREY_SOFT, outline=GREY_EDGE, width=2)
    left(d, "SETTLEMENT BRANCH (exactly one executes → Status.Settled)", (52, 450), size=14.5, bold=True, color=MUTED)
    msg(500, rx, ex, "6a. ruleDispute(loanId, bps)  [ts < ruleBy]",
        "EscrowMath.computeSplit() → credits borrower & lender", AMBER)
    msg(552, lx, ex, "6b. OR any account: finalizeTimeout(loanId)  [ts ≥ ruleBy]",
        "applies pre-agreed fallbackBps split", GREEN, dashed=True)

    # Pull withdrawals
    msg(630, bx, ex, "7. withdraw(loanId)  [CEI + nonReentrant]",
        "PullPaymentVault transfers borrower credit via call{value}", GREEN)
    msg(690, lx, ex, "8. withdraw(loanId)  [CEI + nonReentrant]",
        "PullPaymentVault transfers lender credit; totalEscrowed → 0", GREEN)

    img.save(ASSETS / "sequence-dispute.png")
    print("wrote", ASSETS / "sequence-dispute.png")


if __name__ == "__main__":
    architecture()
    state_machine()
    sequence_dispute()
