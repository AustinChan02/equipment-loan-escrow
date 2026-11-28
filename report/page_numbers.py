"""Reads a rendered report PDF and writes report/page-map.json.

python-docx cannot compute page numbers, so the report is rendered once with
placeholder numbers, the rendered PDF is scanned for each heading, and the
resulting map is fed back into a second build. Because both builds contain the
same number of TOC lines, the pagination does not move between passes.

Usage:  python3 report/page_numbers.py /tmp/pass1.pdf
"""
import json
import re
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))


# ---------------------------------------------------------------------------
# Minimal PDF text extraction. The PDF is produced by LibreOffice, which subsets
# every font and writes glyph indices instead of characters, so each glyph must
# be translated through the font's ToUnicode CMap.
# ---------------------------------------------------------------------------
def _objects(data: bytes):
    objs = {}
    for m in re.finditer(rb"(\d+)\s+0\s+obj\b", data):
        num = int(m.group(1))
        end = data.find(b"endobj", m.end())
        objs[num] = data[m.end():end if end != -1 else len(data)]
    return objs


def _stream_bytes(obj: bytes) -> bytes:
    m = re.search(rb"stream\r?\n", obj)
    if not m:
        return b""
    end = obj.find(b"endstream", m.end())
    raw = obj[m.end():end]
    try:
        return zlib.decompress(raw)
    except Exception:
        return raw


def _parse_cmap(text: str):
    cmap = {}
    for block in re.findall(r"beginbfchar(.*?)endbfchar", text, re.S):
        for src, dst in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block):
            cmap[int(src, 16)] = "".join(
                chr(int(dst[i:i + 4], 16)) for i in range(0, len(dst), 4)
            )
    for block in re.findall(r"beginbfrange(.*?)endbfrange", text, re.S):
        for lo, hi, dst in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block):
            lo_i, hi_i, base = int(lo, 16), int(hi, 16), int(dst, 16)
            for code in range(lo_i, hi_i + 1):
                cmap[code] = chr(base + (code - lo_i))
    return cmap


def _font_cmaps(data: bytes):
    objs = _objects(data)
    to_unicode = {}
    for num, body in objs.items():
        m = re.search(rb"/ToUnicode\s+(\d+)\s+0\s+R", body)
        if m:
            to_unicode[num] = int(m.group(1))

    cmaps = {}
    for num, target in to_unicode.items():
        if target in objs:
            cmaps[num] = _parse_cmap(_stream_bytes(objs[target]).decode("latin-1"))

    by_name = {}
    for m in re.finditer(rb"/(F\d+)\s+(\d+)\s+0\s+R", data):
        name = m.group(1).decode()
        font_obj = int(m.group(2))
        if name not in by_name and font_obj in cmaps:
            by_name[name] = cmaps[font_obj]
    return by_name


def _decode(raw: bytes, cmap) -> str:
    if not cmap:
        return raw.decode("latin-1")
    out = []
    for byte in raw:
        if byte in cmap:
            out.append(cmap[byte])
        elif len(raw) >= 2:
            pass
    return "".join(out)


def _page_text(stream: bytes, cmaps) -> str:
    lines, current = [], []
    i, n = 0, len(stream)
    stack, cmap = [], {}
    while i < n:
        c = stream[i:i + 1]
        if c in b" \t\r\n":
            i += 1
            continue
        if c == b"(":
            depth, j, buf = 1, i + 1, bytearray()
            while j < n and depth:
                ch = stream[j]
                if ch == 0x5C:
                    buf.append(ch)
                    if j + 1 < n:
                        buf.append(stream[j + 1])
                    j += 2
                    continue
                if ch == 0x28:
                    depth += 1
                elif ch == 0x29:
                    depth -= 1
                    if depth == 0:
                        break
                buf.append(ch)
                j += 1
            stack.append(("str", bytes(buf)))
            i = j + 1
            continue
        if c == b"<" and stream[i:i + 2] != b"<<":
            j = stream.find(b">", i)
            try:
                raw = bytes.fromhex(stream[i + 1:j].decode("ascii"))
            except Exception:
                raw = b""
            stack.append(("str", raw))
            i = j + 1
            continue
        if c == b"[":
            j = stream.find(b"]", i)
            arr = stream[i + 1:j]
            parts = []
            for m in re.finditer(rb"<([0-9A-Fa-f\s]*)>|\((?:\\.|[^\\()])*\)|(-?\d+\.?\d*)", arr):
                if m.group(1) is not None:
                    try:
                        parts.append(("str", bytes.fromhex(m.group(1).decode().replace(" ", ""))))
                    except Exception:
                        parts.append(("str", b""))
                elif m.group(2) is not None:
                    parts.append(("num", float(m.group(2))))
                else:
                    token = m.group(0)[1:-1]
                    parts.append(("str", token))
            stack.append(("arr", parts))
            i = j + 1
            continue
        m = re.match(rb"[A-Za-z'\"*]+", stream[i:])
        if m:
            op = m.group(0).decode("latin-1")
            if op == "Tf" and len(stack) >= 2 and stack[-2][0] == "name":
                cmap = cmaps.get(stack[-2][1], {})
            elif op == "TJ" and stack and stack[-1][0] == "arr":
                text = ""
                for kind, value in stack[-1][1]:
                    if kind == "str":
                        text += _decode(value, cmap)
                    elif value < -150:
                        text += " "
                current.append(text)
            elif op == "Tj" and stack and stack[-1][0] == "str":
                current.append(_decode(stack[-1][1], cmap))
            elif op in ("Td", "TD", "T*", "Tm", "'"):
                if current:
                    lines.append("".join(current))
                    current = []
            elif op == "rg" or op == "RG":
                pass
            stack = []
            i += len(m.group(0))
            continue
        m = re.match(rb"/[A-Za-z0-9]+", stream[i:])
        if m:
            stack.append(("name", m.group(0)[1:].decode("latin-1")))
            i += len(m.group(0))
            continue
        m = re.match(rb"-?\d+\.?\d*", stream[i:])
        if m:
            stack.append(("num", float(m.group(0))))
            i += len(m.group(0))
            continue
        i += 1
    if current:
        lines.append("".join(current))
    return "\n".join(lines)


def extract_pages(pdf_path: Path):
    data = pdf_path.read_bytes()
    cmaps = _font_cmaps(data)
    pages = []
    for m in re.finditer(rb"stream\r?\n", data):
        start = m.end()
        end = data.find(b"endstream", start)
        if end == -1:
            continue
        try:
            dec = zlib.decompress(data[start:end])
        except Exception:
            continue
        if b"BT" in dec and (b"TJ" in dec or b"Tj" in dec):
            pages.append(_page_text(dec, cmaps))
    return pages


# ---------------------------------------------------------------------------
def main():
    pdf_path = Path(sys.argv[1])
    pages = extract_pages(pdf_path)
    normal = [re.sub(r"\s+", "", p).lower() for p in pages]

    if "finalprojectreport" not in normal[0]:
        raise SystemExit(f"page 1 does not look like the title page: {normal[0][:80]!r}")

    toc_pages = [i for i, t in enumerate(normal) if "....." in t]
    body_start = (max(toc_pages) + 1) if toc_pages else 1
    print(f"{len(pages)} pages; TOC pages {[p + 1 for p in toc_pages]}; body starts at {body_start + 1}")

    import build_report  # imported late so the path is set up first

    data = build_report.load_data()
    headings = build_report.collect_headings(data)

    # TOC pages repeat every heading, so they are skipped entirely. Headings
    # that sit before the TOC (the abstract) are matched on the earlier pages.
    searchable = [i for i in range(len(normal)) if i not in toc_pages]

    mapping, missing, cursor = {}, [], 0
    for level, text in headings:
        if level > 2:
            continue
        needle = re.sub(r"\s+", "", text).lower()[:34]
        found = None
        for i in searchable:
            if i < cursor:
                continue
            if needle in normal[i]:
                found = i
                break
        if found is None:
            missing.append(text)
            mapping[text] = None
        else:
            mapping[text] = found + 1
            cursor = found

    numbers = [mapping[text] for level, text in headings if level <= 2]
    known = [n for n in numbers if n]
    monotonic = all(a <= b for a, b in zip(known, known[1:]))

    print(f"mapped {len(known)}/{len(numbers)} entries; monotonic={monotonic}")
    if missing:
        print("NOT FOUND:")
        for text in missing:
            print("   ", text)
    if not monotonic:
        print("WARNING: page numbers are not monotonically increasing")

    out = HERE / "page-map.json"
    out.write_text(json.dumps(mapping, indent=2, ensure_ascii=False) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
