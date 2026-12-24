"""Build the integrated Vietnamese A4 review PDF from versioned Markdown."""
import argparse
import csv
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from html import escape

import markdown
import pymupdf
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, PageBreak,
                               Image, LongTable, TableStyle, KeepTogether, CondPageBreak)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.graphics.shapes import Drawing, Rect, String

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'docs/report'
CHAPTERS = ['01_INTRODUCTION.md', '02_RELATED_WORK.md', '03_SYSTEM_ARCHITECTURE.md',
            '04_AGENT_DESIGN_AND_COLLABORATION.md', '05_METHODOLOGY.md',
            '06_RESULTS_DISCUSSION.md', '07_CONCLUSION.md', 'REFERENCES.md']


def supervisor_chart():
    path = ROOT / 'evaluation/task_c/supervisor-v2/results/comparison.csv'
    with path.open(encoding='utf8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    canvas = Drawing(475, 135)
    colors_by_status = {'COMPLETE': '#086858', 'PARTIAL': '#33658a', 'WAITING': '#935519'}
    for j, (status, fill) in enumerate(colors_by_status.items()):
        canvas.add(Rect(84+124*j, 113, 10, 10, fillColor=colors.HexColor(fill), strokeColor=None))
        canvas.add(String(100+124*j, 114, status, fontName='Report', fontSize=9))
    for i, name in enumerate(('single', 'static', 'agentic')):
        counts = Counter(r['outcome'] for r in rows if r['configuration'] == name)
        if sum(counts.values()) != 6 or counts.keys() - colors_by_status.keys():
            raise ValueError('Review chart categories before building the report')
        y = 81 - i*32
        canvas.add(String(0, y+6, name.capitalize(), fontName='ReportBold', fontSize=10))
        x = 84
        for status, fill in colors_by_status.items():
            n = counts[status]
            if n:
                canvas.add(Rect(x, y, 65*n-1, 21, fillColor=colors.HexColor(fill), strokeColor=None))
                canvas.add(String(x+32.5*n, y+7, str(n), fontName='ReportBold', fontSize=10,
                                  textAnchor='middle', fillColor=colors.white))
                x += 65*n
    return canvas


def hbar_chart(rows, top, label_width=150):
    """Horizontal bars; rows are (label, value, text shown at the end of the bar)."""
    canvas = Drawing(475, 30 * len(rows))
    for i, (label, value, shown) in enumerate(rows):
        y = 30 * (len(rows) - 1 - i) + 5
        width = (475 - label_width - 60) * value / top
        canvas.add(String(0, y + 6, label, fontName='Report', fontSize=9))
        canvas.add(Rect(label_width, y, width, 19, fillColor=colors.HexColor('#33658a'), strokeColor=None))
        canvas.add(String(label_width + width + 6, y + 6, shown, fontName='ReportBold', fontSize=9))
    return canvas


def offline_chart():
    rows = json.loads((ROOT / 'evaluation/task_c/summary.json').read_text(encoding='utf-8'))
    done = {r['run']: r['COMPLETE'] for r in rows}
    return hbar_chart([(name.capitalize(), done['matched-' + name], f"{done['matched-' + name]}/16")
                       for name in ('single', 'static', 'agentic')], 16, 80)


def token_chart():
    path = ROOT / 'evaluation/task_c/supervisor-v2/results/comparison.csv'
    totals = Counter()
    with path.open(encoding='utf8', newline='') as stream:
        for row in csv.DictReader(stream):
            totals[row['configuration']] += int(row['tokens'])
    return hbar_chart([(name.capitalize(), totals[name], f'{totals[name]:,}'.replace(',', '.'))
                       for name in ('single', 'static', 'agentic')], 60000, 80)


def error_chart():
    # Counts from docs/final-integration/evidence-final/experiment-summary.json
    rows = [('Sai quy tắc nội dung', 16), ('Không khớp ngữ cảnh', 3), ('Sai mẫu JSON', 2),
            ('Không chuyển đổi được', 2)]
    return hbar_chart([(label, n, str(n)) for label, n in rows], 16)


def threeway_chart():
    path = ROOT / 'docs/final-integration/evidence-final/threeway-20261224/runs.csv'
    totals = Counter()
    with path.open(encoding='utf8', newline='') as stream:
        for row in csv.DictReader(stream):
            totals[row['case'], row['setup']] += int(row['errors'])
    names = ['1. Đủ dữ liệu', '2. Thiếu báo giá', '3. Ngân sách 0 đồng', '4. Thuê KOL', '5. Giảm giá 25%',
             '6. Dữ liệu trái ngược', '7. Giảm ngân sách', '8. Hai giai đoạn']
    canvas = Drawing(475, 27 * len(names) + 24)
    setups = (('A', 'Một agent', '#33658a'), ('C', 'Năm agent', '#c2703d'))
    for j, (_, label, fill) in enumerate(setups):
        canvas.add(Rect(130 + 100 * j, 27 * len(names) + 8, 10, 10, fillColor=colors.HexColor(fill), strokeColor=None))
        canvas.add(String(146 + 100 * j, 27 * len(names) + 9, label, fontName='Report', fontSize=9))
    for i, name in enumerate(names):
        y = 27 * (len(names) - 1 - i) + 2
        canvas.add(String(0, y + 8, name, fontName='Report', fontSize=9))
        for j, (setup, _, fill) in enumerate(setups):
            value = totals[f'T{i + 1}', setup]
            low = y + 11 * (1 - j)
            canvas.add(Rect(130, low, 20 * value, 10, fillColor=colors.HexColor(fill), strokeColor=None))
            canvas.add(String(135 + 20 * value, low + 2, str(value), fontName='ReportBold', fontSize=8))
    return canvas


CHARTS = {
    'threeway': ('Hình 6.1 — Số lỗi theo tình huống (mỗi cách từ 0 đến 15 lỗi, ít hơn là tốt hơn)', threeway_chart),
    'offline': ('Hình 6.2 — Số tình huống COMPLETE khi chạy giả lập với giới hạn bằng nhau', offline_chart),
    'supervisor': ('Hình 6.3 — Trạng thái của 18 câu trả lời trong đợt Supervisor v2', supervisor_chart),
    'tokens': ('Hình 6.4 — Tổng số token của từng cấu hình trong đợt Supervisor v2', token_chart),
    'errors': ('Hình 6.5 — Các loại lỗi trong 23 kết quả không qua kiểm tra của đợt Supervisor v2', error_chart),
}


class Report(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ('Chapter', 'Section'):
            level = 0 if flowable.style.name == 'Chapter' else 1
            self.notify('TOCEntry', (level, flowable.getPlainText(), self.page))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'output/pdf/CS311_Report_Review.pdf')
    parser.add_argument('--font-dir', type=Path, default=Path('C:/Windows/Fonts') if os.name=='nt' else Path('/usr/share/fonts/truetype/dejavu'))
    args = parser.parse_args()
    font_dir = args.font_dir
    regular = font_dir / 'arial.ttf'
    bold = font_dir / 'arialbd.ttf'
    if not regular.exists() or not bold.exists():
        regular, bold = font_dir / 'DejaVuSans.ttf', font_dir / 'DejaVuSans-Bold.ttf'
    if not regular.exists() or not bold.exists():
        raise SystemExit('Provide --font-dir containing Arial or DejaVu Sans regular/bold fonts with Vietnamese coverage')
    pdfmetrics.registerFont(TTFont('Report', str(regular)))
    pdfmetrics.registerFont(TTFont('ReportBold', str(bold)))
    pdfmetrics.registerFontFamily('Report', normal='Report', bold='ReportBold', italic='Report', boldItalic='ReportBold')
    styles = getSampleStyleSheet()
    body = ParagraphStyle('BodyVI', fontName='Report', fontSize=10, leading=15, spaceAfter=8,
                          textColor=colors.HexColor('#243649'), splitLongWords=True)
    chapter = ParagraphStyle('Chapter', parent=body, fontName='ReportBold', fontSize=19,
                             leading=25, spaceAfter=18, keepWithNext=True, textColor=colors.HexColor('#15556b'))
    section = ParagraphStyle('Section', parent=body, fontName='ReportBold', fontSize=12,
                             leading=18, spaceBefore=12, spaceAfter=8, keepWithNext=True)
    minor = ParagraphStyle('Minor', parent=section, fontSize=10.5, leading=16)
    cell = ParagraphStyle('Cell', parent=body, fontSize=8, leading=11, spaceAfter=0)
    code = ParagraphStyle('Code', parent=body, fontSize=8, leading=11, backColor=colors.HexColor('#eef3f7'), borderPadding=6)
    cover = ParagraphStyle('Cover', parent=chapter, fontSize=28, leading=37, alignment=TA_CENTER)
    center = ParagraphStyle('Center', parent=body, alignment=TA_CENTER)
    story = [Spacer(1, 22),
             Paragraph('ĐẠI HỌC QUỐC GIA THÀNH PHỐ HỒ CHÍ MINH', center),
             Paragraph('<b>TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN (UIT)</b>', center),
             Spacer(1, 52), Paragraph('<b>BÁO CÁO ĐỒ ÁN</b>', center), Spacer(1, 12),
             Paragraph('Risk-aware Multi-Agent<br/>Marketing Assistant', cover),
             Spacer(1, 20), Paragraph('Lớp <b>CS311.R11</b>', center),
             Paragraph('Giảng viên hướng dẫn <b>Đặng Văn Thìn</b>', center),
             Spacer(1, 35), Paragraph('<b>NHÓM 8</b>', center), Spacer(1, 8),
             LongTable([['Thành viên', 'MSSV'],
                        ['Nguyễn Hoàng Minh', '24521065'],
                        ['Nguyễn Quang Minh', '24521072'],
                        ['Huỳnh Nguyễn Duy Linh', '24520955']],
                       colWidths=[210, 110], rowHeights=29, hAlign='CENTER',
                       style=TableStyle([
                           ('FONTNAME', (0, 0), (-1, 0), 'ReportBold'),
                           ('FONTNAME', (0, 1), (-1, -1), 'Report'),
                           ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                           ('ALIGN', (1, 0), (1, -1), 'CENTER'),
                           ('LEFTPADDING', (0, 0), (0, -1), 12),
                           ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#15334b')),
                           ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dcebf0')),
                           ('LINEBELOW', (0, 0), (-1, -1), .4, colors.HexColor('#c7dce4'))])),
             Spacer(1, 54), Paragraph('Thành phố Hồ Chí Minh, tháng 12 năm 2026', center),
             PageBreak(), Paragraph('Tóm tắt', chapter),
             Paragraph('Nhóm xây dựng một trợ lý marketing cho quán cà phê nhỏ, gồm năm AI agent: Coordinator, Research, Strategy, Risk &amp; Cost và Creative. Mục tiêu là tìm hiểu cách các agent chia việc, kiểm tra lẫn nhau và xử lý rủi ro về chi phí. Phần tính tiền và điều phối do Python thực hiện.', body),
             Paragraph('Nhóm chạy giả lập 144 lượt để thử các cơ chế phối hợp, và các cơ chế này hoạt động đúng thiết kế. Với AI thật, nhóm so sánh một agent và năm agent trên 8 tình huống, mỗi tình huống chạy 3 lần, tổng cộng 48 lượt với mô hình gpt-oss-120b. Đề, đáp án và luật so sánh được chốt trước khi chạy. Người chấm không biết câu nào của cách nào.', body),
             Paragraph('Khoảng hai phần ba số câu có trả lời (30/44) chỉ mắc từ 0 đến 2 lỗi trên 5 mục. Tuy vậy, năm agent mắc nhiều lỗi hơn một agent (66 so với 37), một phần đáng kể do 4 lượt không ra được câu trả lời. Năm agent cũng tốn tiền và thời gian gấp khoảng ba lần. Như vậy, trong 8 tình huống này, một agent làm tốt hơn.', body),
             Paragraph('Kết quả chỉ dựa trên 8 tình huống, một mô hình và một người chấm. Báo cáo phân tích các lỗi của cách năm agent, chủ yếu là không ra được câu trả lời, giao việc thiếu và dừng khi chưa xong.', body),
             Paragraph('Từ khóa: AI agent, nhiều agent, kiểm soát ngân sách, quản lý rủi ro, đánh giá LLM.', body),
             PageBreak(), Paragraph('Mục lục', chapter)]
    toc = TableOfContents()
    toc.levelStyles = [ParagraphStyle('TOC0', parent=body, fontName='ReportBold', spaceBefore=8),
                       ParagraphStyle('TOC1', parent=body, fontSize=9, leading=13, leftIndent=14)]
    story += [toc, PageBreak(), Paragraph('Danh mục hình và bảng', chapter)]
    figures = []
    for name in CHAPTERS:
        text = (SOURCE / name).read_text(encoding='utf-8')
        figures.extend(re.findall(r'!\[([^\]]+)\]\([^)]+\)', text))
    listing = ParagraphStyle('FigureListing', parent=body, fontSize=9, leading=12, spaceAfter=4)
    figures += [caption for caption, _ in CHARTS.values()]
    figures.sort(key=lambda caption: tuple(map(int, re.search(r'(\d+)\.(\d+)', caption).groups())))
    for caption in figures:
        story.append(Paragraph(escape(caption), listing))
    tables = []
    for name in CHAPTERS:
        text = (SOURCE / name).read_text(encoding='utf-8')
        tables.extend(caption.rstrip('.') for caption in re.findall(r'^\*\*(Bảng \d+\.\d+\..*?)\*\*$', text, re.M))
    story.append(Spacer(1, 10))
    for caption in tables:
        story.append(Paragraph(escape(caption), listing))

    def inline(element):
        text = escape(element.text or '')
        for child in element:
            inner = inline(child)
            if child.tag in ('strong', 'b'):
                text += '<b>' + inner + '</b>'
            elif child.tag in ('em', 'i'):
                text += '<i>' + inner + '</i>'
            elif child.tag == 'code':
                text += '<font color="#15556b">' + inner + '</font>'
            elif child.tag == 'a' and child.get('href', '').startswith('https://'):
                text += '<link href="' + escape(child.get('href'), quote=True) + '" color="#15556b">' + inner + '</link>'
            elif child.tag == 'br':
                text += '<br/>'
            else:
                text += inner
            text += escape(child.tail or '')
        return text

    for name in CHAPTERS:
        story.append(PageBreak())
        source = (SOURCE / name).read_text(encoding='utf-8')
        # Editorial instructions remain in their source, not the academic chapter.
        source = source.split('## Ghi chú tích hợp dành cho Member')[0]
        tree = ET.fromstring('<root>' + markdown.markdown(source, extensions=['tables', 'fenced_code']) + '</root>')
        elements = list(tree)
        heading = []  # headings held back so they stay on the same page as the figure below them
        for position, element in enumerate(elements):
            tag = element.tag
            following = elements[position + 1] if position + 1 < len(elements) else None
            marker = re.fullmatch(r'\[\[chart:(\w+)\]\]', (element.text or '').strip()) if tag == 'p' else None
            if tag in ('h1', 'h2', 'h3', 'h4'):
                title = Paragraph(inline(element), {'h1': chapter, 'h2': section}.get(tag, minor))
                if following is not None and (following.find('.//img') is not None
                                              or (following.text or '').startswith('[[chart:')):
                    heading.append(title)
                else:
                    if (following is not None and position + 2 < len(elements)
                            and elements[position + 2].tag == 'table'):
                        rows = len(elements[position + 2].findall('.//tr'))
                        story.append(CondPageBreak(min(460, 100 + 28 * rows)))
                    story.append(title)
            elif marker:
                caption, draw = CHARTS[marker[1]]
                story += [KeepTogether(heading + [Paragraph(escape(caption), body), draw()]), Spacer(1, 10)]
                heading = []
            elif tag == 'table':
                data = [[Paragraph(inline(c), cell) for c in row] for row in element.findall('.//tr')]
                lengths = [min(45, max(12, max(len(''.join(c.itertext())) for c in column)))
                           for column in zip(*element.findall('.//tr'))]
                # Longest single word per column, so that no word is split across lines.
                floors = [14 + max(pdfmetrics.stringWidth(word, 'ReportBold', cell.fontSize)
                                   for c in column for word in (''.join(c.itertext()).split() or ['']))
                          for column in zip(*element.findall('.//tr'))]
                spare = max(0, 475 - sum(floors))
                extra = [max(0, 475 * n / sum(lengths) - floor) for n, floor in zip(lengths, floors)]
                widths = [floor + spare * e / (sum(extra) or 1) for floor, e in zip(floors, extra)]
                table = LongTable(data, colWidths=widths, repeatRows=1, hAlign='LEFT')
                table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dcebf0')),
                                           ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                           ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f7fa')]),
                                           ('LINEBELOW', (0, 0), (-1, 0), .6, colors.HexColor('#15556b')),
                                           ('LEFTPADDING', (0, 0), (-1, -1), 6), ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                                           ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6)]))
                story += [table, Spacer(1, 12)]
            elif tag in ('ul', 'ol'):
                for index, item in enumerate(element.findall('li'), 1):
                    story.append(Paragraph(('• ' if tag == 'ul' else f'{index}. ') + inline(item), body))
            elif tag == 'pre':
                text = ''.join(element.itertext())
                story.append(Paragraph(escape(text).replace('\n', '<br/>'), code))
            elif element.find('.//img') is not None:
                img = element.find('.//img')
                path = SOURCE / img.get('src')
                if path.suffix == '.svg':
                    png = args.output.parent / 'rendered-assets' / (path.stem + '.png')
                    png.parent.mkdir(parents=True, exist_ok=True)
                    svg = pymupdf.open(path)
                    svg[0].get_pixmap(matrix=pymupdf.Matrix(2, 2)).save(png)
                    svg.close()
                    path = png
                with PILImage.open(path) as original:
                    w, h = original.size
                scale = min(475 / w, 540 / h)
                caption = Paragraph(escape(img.get('alt', path.stem)), body)
                story += [KeepTogether(heading + [caption, Image(str(path), width=w * scale, height=h * scale)]), Spacer(1, 8)]
                heading = []
            elif tag not in ('hr',):
                if following is not None and following.tag == 'table':
                    # keep the caption with its table (all tables here fit on one page)
                    rows = len(following.findall('.//tr'))
                    story.append(CondPageBreak(min(420, 60 + 28 * rows)))
                story.append(Paragraph(inline(element), body))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    def footer(canvas, doc):
        if doc.page > 1:
            canvas.setFont('Report', 8)
            canvas.setFillColor(colors.HexColor('#5a6c7c'))
            canvas.drawString(60, 28, 'CS311 | Nhóm 8 | Risk-aware Multi-Agent Marketing Assistant')
            canvas.drawRightString(A4[0] - 60, 28, str(doc.page))
    doc = Report(str(args.output), pagesize=A4, leftMargin=60, rightMargin=60,
                 topMargin=48, bottomMargin=48, title='CS311 - Risk-aware Multi-Agent Marketing Assistant',
                 author='CS311 project team')
    doc.multiBuild(story, onFirstPage=footer, onLaterPages=footer)
    with pymupdf.open(args.output) as pdf:
        checks = {'pages': len(pdf), 'pdf_sha256': hashlib.sha256(args.output.read_bytes()).hexdigest(),
                  'source_sha256': {name: hashlib.sha256((SOURCE / name).read_bytes()).hexdigest() for name in CHAPTERS},
                  'empty_pages': [i + 1 for i, p in enumerate(pdf) if not p.get_text().strip()]}
        preview = args.output.parent / 'preview'
        preview.mkdir(exist_ok=True)
        for i, page in enumerate(pdf):
            page.get_pixmap(matrix=pymupdf.Matrix(.8, .8)).save(preview / f'page-{i + 1:02}.png')
        (args.output.parent / 'build-validation.json').write_text(json.dumps(checks, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(checks, indent=2))


if __name__ == '__main__':
    main()
