"""Soo gelinta iyo dejinta PDF iyo Word."""
import os
import re
from pathlib import Path


def reflow(text):
    """PDF-ku sadarrada wuu kala jaraa; isu keen jumladaha."""
    text = re.sub(r"-\n(?=[a-z])", "", text)
    return re.sub(r"(?<![.!?؟۔:\n])\n(?!\n)", " ", text)


def read_file(path):
    ext = Path(path).suffix.lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        text = "\n".join(reflow(p.extract_text() or "") for p in PdfReader(path).pages)
    elif ext == ".docx":
        from docx import Document
        from docx.table import Table
        lines = []
        for block in Document(path).iter_inner_content():
            if isinstance(block, Table):
                lines += [" | ".join(c.text for c in row.cells) for row in block.rows]
            else:
                lines.append(block.text)
        text = "\n".join(lines)
    else:
        text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    if not text.strip():
        raise ValueError("Faylka qoraal lagama helin (sawir/scan ma la akhrin karo)")
    return text.strip()


def save_docx(path, text, rtl=False):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    doc = Document()
    for line in text.split("\n"):
        p = doc.add_paragraph()
        run = p.add_run(line)
        if rtl:
            p.paragraph_format.element.get_or_add_pPr().insert(0, p._p.makeelement(qn("w:bidi"), {}))
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT  # bidi: "left" = midig
            run.font.rtl = True
    doc.save(path)


def _font():
    for f in (os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "arial.ttf"),
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f):
            return f
    raise FileNotFoundError("Far PDF lama helin")


def save_pdf(path, text, rtl=False):
    import arabic_reshaper
    from bidi.algorithm import get_display
    from reportlab.lib.utils import simpleSplit
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas
    pdfmetrics.registerFont(TTFont("F", _font()))
    c = canvas.Canvas(str(path), pagesize=(595, 842))
    c.setFont("F", 12)
    y = 790
    for para in text.split("\n"):
        for line in simpleSplit(para, "F", 12, 485) or [""]:
            if y < 50:
                c.showPage()
                c.setFont("F", 12)
                y = 790
            if rtl:
                c.drawRightString(540, y, get_display(arabic_reshaper.reshape(line), base_dir="R"))
            else:
                c.drawString(55, y, line)
            y -= 18
    c.save()
