"""Small helper layer over python-docx used to build the final report.

The document is created from the official CSIT5760 report template so that the
course's page setup, heading colours, header and footer are preserved.
"""
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor, Emu

BLUE = RGBColor(0x00, 0x4C, 0x99)
INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x5A, 0x67, 0x7A)
GREEN = RGBColor(0x16, 0x6E, 0x4A)
AMBER = RGBColor(0x96, 0x5C, 0x0C)

FILL_HEADER = "004C99"
FILL_BAND = "EAF2F8"
FILL_ALT = "F7F9FC"
FILL_CODE = "F5F7FA"
FILL_PASS = "E2F4EB"


def shade(cell_or_paragraph, hex_fill):
    """Applies a solid background fill to a table cell or a paragraph."""
    if hasattr(cell_or_paragraph, "_tc"):
        target = cell_or_paragraph._tc.get_or_add_tcPr()
    else:
        target = cell_or_paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    target.append(shd)


def set_cell_margins(table, top=50, bottom=50, left=90, right=90):
    tbl_pr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        node = OxmlElement(f"w:{tag}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        mar.append(node)
    tbl_pr.append(mar)


def fix_table_layout(table, widths_inches):
    """Forces a fixed layout so LibreOffice/Word honour the requested widths."""
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    for existing in tbl_pr.findall(qn("w:tblLayout")):
        tbl_pr.remove(existing)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)
    for i, width in enumerate(widths_inches):
        table.columns[i].width = Inches(width)
    for row in table.rows:
        for i, width in enumerate(widths_inches):
            row.cells[i].width = Inches(width)


def set_repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


class ReportBuilder:
    def __init__(self, template_path, header_text):
        self.doc = Document(str(template_path))
        self._clear_body()
        self._set_header(header_text)
        self.headings = []  # (level, text, bookmark)

    # ------------------------------------------------------------------ setup
    def _clear_body(self):
        body = self.doc.element.body
        for child in list(body.iterchildren()):
            if child.tag == qn("w:sectPr"):
                continue
            body.remove(child)

    def _set_header(self, text):
        section = self.doc.sections[0]
        header = section.header
        for para in header.paragraphs:
            for run in list(para.runs):
                run._element.getparent().remove(run._element)
        para = header.paragraphs[0]
        run = para.add_run(text)
        run.font.size = Pt(9)
        run.font.color.rgb = BLUE
        run.bold = True
        para.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    # -------------------------------------------------------------- primitives
    @property
    def content_width(self):
        section = self.doc.sections[0]
        return section.page_width - section.left_margin - section.right_margin

    def para(self, text="", size=None, bold=False, italic=False, color=None,
             space_before=0, space_after=6, align=None, style=None, indent=None, keep_with_next=False):
        p = self.doc.add_paragraph(style=style)
        if text:
            run = p.add_run(text)
            if size:
                run.font.size = Pt(size)
            run.bold = bold
            run.italic = italic
            if color is not None:
                run.font.color.rgb = color
        fmt = p.paragraph_format
        fmt.space_before = Pt(space_before)
        fmt.space_after = Pt(space_after)
        if align is not None:
            p.alignment = align
        if indent is not None:
            fmt.left_indent = Inches(indent)
        fmt.keep_with_next = keep_with_next
        return p

    def rich(self, chunks, size=None, space_before=0, space_after=6, align=None, indent=None):
        """chunks: list of (text, bold) or (text, bold, color) tuples."""
        p = self.doc.add_paragraph()
        for chunk in chunks:
            text, bold = chunk[0], chunk[1]
            color = chunk[2] if len(chunk) > 2 else None
            run = p.add_run(text)
            run.bold = bold
            if size:
                run.font.size = Pt(size)
            if color is not None:
                run.font.color.rgb = color
        fmt = p.paragraph_format
        fmt.space_before = Pt(space_before)
        fmt.space_after = Pt(space_after)
        if align is not None:
            p.alignment = align
        if indent is not None:
            fmt.left_indent = Inches(indent)
        return p

    def h1(self, text):
        p = self.doc.add_paragraph(text, style="Heading 1")
        p.paragraph_format.space_before = Pt(18)
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.keep_with_next = True
        self.headings.append((1, text))
        return p

    def h2(self, text):
        p = self.doc.add_paragraph(text, style="Heading 2")
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        self.headings.append((2, text))
        return p

    def h3(self, text):
        p = self.doc.add_paragraph(text, style="Heading 3")
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        self.headings.append((3, text))
        return p

    def bullets(self, items, size=None, indent=0.22):
        for item in items:
            p = self.doc.add_paragraph(style="List Bullet")
            if isinstance(item, tuple):
                run = p.add_run(item[0])
                run.bold = True
                if size:
                    run.font.size = Pt(size)
                run2 = p.add_run(item[1])
                if size:
                    run2.font.size = Pt(size)
            else:
                run = p.add_run(item)
                if size:
                    run.font.size = Pt(size)
            fmt = p.paragraph_format
            fmt.space_before = Pt(0)
            fmt.space_after = Pt(2)
            fmt.left_indent = Inches(indent + 0.18)
            fmt.first_line_indent = Inches(-0.18)

    def numbered(self, items, size=None):
        for i, item in enumerate(items, start=1):
            p = self.doc.add_paragraph()
            run = p.add_run(f"{i}.  {item}")
            if size:
                run.font.size = Pt(size)
            fmt = p.paragraph_format
            fmt.space_before = Pt(0)
            fmt.space_after = Pt(2)
            fmt.left_indent = Inches(0.42)
            fmt.first_line_indent = Inches(-0.22)

    def caption(self, text, space_before=2, space_after=10):
        p = self.doc.add_paragraph(text, style="Caption")
        fmt = p.paragraph_format
        fmt.space_before = Pt(space_before)
        fmt.space_after = Pt(space_after)
        return p

    def page_break(self):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.add_run().add_break(WD_BREAK.PAGE)

    def figure(self, path, width_in, caption):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(path), width=Inches(width_in))
        self.caption(caption, space_before=4, space_after=12)

    # ------------------------------------------------------------------ tables
    def table(self, headers, rows, widths, caption=None, size=8.5, header_size=8.5,
              first_col_bold=False, status_column=None, align_center=None, band=True):
        if caption:
            self.caption(caption, space_before=8, space_after=3)
        table = self.doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_cell_margins(table)

        hdr = table.rows[0]
        set_repeat_header(hdr)
        for i, text in enumerate(headers):
            cell = hdr.cells[i]
            cell.width = Inches(widths[i])
            shade(cell, FILL_HEADER)
            para = cell.paragraphs[0]
            para.paragraph_format.space_before = Pt(1)
            para.paragraph_format.space_after = Pt(1)
            run = para.add_run(text)
            run.bold = True
            run.font.size = Pt(header_size)
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

        for r_idx, row in enumerate(rows):
            cells = table.add_row().cells
            for c_idx, value in enumerate(row):
                cell = cells[c_idx]
                cell.width = Inches(widths[c_idx])
                if band and r_idx % 2 == 1:
                    shade(cell, FILL_ALT)
                para = cell.paragraphs[0]
                para.paragraph_format.space_before = Pt(1)
                para.paragraph_format.space_after = Pt(1)
                bold = (c_idx == 0 and first_col_bold)
                if status_column is not None and c_idx == status_column:
                    bold = True
                run = para.add_run(str(value))
                run.font.size = Pt(size)
                run.bold = bold
                if status_column is not None and c_idx == status_column and str(value).lower().startswith("pass"):
                    run.font.color.rgb = GREEN
                if align_center and c_idx in align_center:
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        fix_table_layout(table, widths)

        # spacing after table
        self.doc.add_paragraph().paragraph_format.space_after = Pt(0)
        return table

    # -------------------------------------------------------------------- code
    def code(self, text, size=7.4, caption=None):
        if caption:
            self.caption(caption, space_before=8, space_after=3)
        lines = text.rstrip("\n").split("\n")
        for idx, line in enumerate(lines):
            p = self.doc.add_paragraph()
            fmt = p.paragraph_format
            fmt.space_before = Pt(0)
            fmt.space_after = Pt(0)
            fmt.line_spacing = 1.0
            fmt.left_indent = Inches(0.06)
            fmt.right_indent = Inches(0.06)
            run = p.add_run(line if line else " ")
            run.font.name = "Courier New"
            run._element.rPr.rFonts.set(qn("w:eastAsia"), "Courier New")
            run._element.rPr.rFonts.set(qn("w:cs"), "Courier New")
            run.font.size = Pt(size)
            run.font.color.rgb = RGBColor(0x24, 0x29, 0x2E)
            shade(p, FILL_CODE)
        # a little air between the block and whatever follows
        self.doc.paragraphs[-1].paragraph_format.space_after = Pt(8)

    def toc_entries(self, entries, page_numbers=None):
        """entries: list of (level, text). Renders a dotted-leader TOC."""
        for i, (level, text) in enumerate(entries):
            p = self.doc.add_paragraph()
            fmt = p.paragraph_format
            fmt.space_before = Pt(6 if level == 1 and i else 0)
            fmt.space_after = Pt(2)
            fmt.left_indent = Inches(0 if level == 1 else (0.3 if level == 2 else 0.6))
            fmt.tab_stops.add_tab_stop(self.content_width, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            run = p.add_run(text)
            run.font.size = Pt(10.5 if level == 1 else 9.5)
            run.bold = level == 1
            if level == 1:
                run.font.color.rgb = BLUE
            number = page_numbers[i] if page_numbers else "--"
            run2 = p.add_run(f"\t{number}")
            run2.font.size = Pt(10.5 if level == 1 else 9.5)
            run2.bold = level == 1
        self.doc.add_paragraph().paragraph_format.space_after = Pt(0)

    def save(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.doc.save(str(path))
