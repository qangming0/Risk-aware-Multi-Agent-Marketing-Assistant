"""Build the integrated Vietnamese A4 review PDF from versioned Markdown."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from html import escape

import markdown
import pymupdf
from PIL import Image as PILImage, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, PageBreak,
                               Image, LongTable, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'docs/report'
CHAPTERS = ['01_INTRODUCTION.md', '02_RELATED_WORK.md', '03_SYSTEM_ARCHITECTURE.md',
            '04_AGENT_DESIGN_AND_COLLABORATION.md', '05_METHODOLOGY.md',
            '06_RESULTS_DISCUSSION.md', '07_CONCLUSION.md', 'REFERENCES.md']


def chart(font_path):
    rows = json.loads((ROOT / 'evaluation/task_c/summary.json').read_text(encoding='utf-8'))
    selected = {r['run']: r for r in rows}
    image = PILImage.new('RGB', (1300, 470), '#f5f8fc')
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(font_path), 30)
    small = ImageFont.truetype(str(font_path), 24)
    draw.text((35, 25), 'Offline fixtures: COMPLETE / 16 cases', font=font, fill='#15334b')
    for i, name in enumerate(('single', 'static', 'agentic')):
        count = selected['matched-' + name]['COMPLETE']
        y = 95 + i * 90
        draw.text((35, y + 10), name.capitalize(), font=font, fill='#15334b')
        draw.rectangle((220, y, 1180, y + 52), fill='#e0e7ef')
        draw.rectangle((220, y, 220 + count / 16 * 960, y + 52), fill='#24687b')
        draw.text((240 + count / 16 * 960, y + 8), str(count), font=font, fill='#15334b')
    draw.text((35, 395), 'Scripted behavior only. No LLM quality or superiority claim.', font=small, fill='#465568')
    path = SOURCE / 'figures/figure-6-1-offline-outcomes.png'
    image.save(path)


class Report(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ('Chapter', 'Section'):
            level = 0 if flowable.style.name == 'Chapter' else 1
            self.notify('TOCEntry', (level, flowable.getPlainText(), self.page))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'output/pdf/CS311_Report_Review.pdf')
    parser.add_argument('--font-dir', type=Path, default=Path('C:/Windows/Fonts'))
    args = parser.parse_args()
    font_dir = args.font_dir
    regular = font_dir / 'arial.ttf'
    bold = font_dir / 'arialbd.ttf'
    if not regular.exists() or not bold.exists():
        raise SystemExit('Provide --font-dir containing arial.ttf and arialbd.ttf (Vietnamese coverage required)')
    pdfmetrics.registerFont(TTFont('Report', str(regular)))
    pdfmetrics.registerFont(TTFont('ReportBold', str(bold)))
    pdfmetrics.registerFontFamily('Report', normal='Report', bold='ReportBold', italic='Report', boldItalic='ReportBold')
    chart(regular)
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
             Spacer(1, 54), Paragraph('Bản dự thảo • 13/12/2026', center),
             PageBreak(), Paragraph('Tóm tắt', chapter),
             Paragraph('Đồ án xây dựng hệ thống tư vấn marketing tiếng Việt gồm Coordinator, Research, Strategy, Risk &amp; Cost và Creative. Sau 144 lượt kiểm thử mô phỏng, nhóm so sánh ba cấu hình trên sáu tình huống bằng Gemini 3.1 Flash-Lite. Trong 18 lượt chạy, hệ thống trả lời một phần ở 7 lượt, hỏi thêm thông tin ở 9 lượt và trả lời “Không có.” ở 2 lượt. Chưa lượt nào giải quyết trọn vẹn yêu cầu. Static dùng ít token nhất nhưng dừng ở trạng thái chờ trong cả sáu tình huống. Codex đã chấm sơ bộ các phản hồi. Nhóm còn cần điểm độc lập của người chấm để đánh giá chất lượng quyết định.', body),
             Paragraph('Từ khóa: LLM agents; multi-agent; grounding; risk-aware; evaluation.', body),
             PageBreak(), Paragraph('Mục lục', chapter)]
    toc = TableOfContents()
    toc.levelStyles = [ParagraphStyle('TOC0', parent=body, fontName='ReportBold', spaceBefore=8),
                       ParagraphStyle('TOC1', parent=body, fontSize=9, leading=13, leftIndent=14)]
    story += [toc, PageBreak(), Paragraph('Danh mục hình và bảng', chapter)]
    figures = []
    for name in CHAPTERS:
        text = (SOURCE / name).read_text(encoding='utf-8')
        figures.extend(re.findall(r'!\[([^\]]+)\]\([^)]+\)', text))
    for caption in figures:
        story.append(Paragraph(escape(caption), body))
    tables = ['Bảng tại mục 2.4 - Đối chiếu công trình liên quan',
              'Bảng 3.1 - Vai trò và quan hệ thông tin của năm Agent',
              'Bảng 3.2 - Các nhóm dữ liệu dùng trong quá trình thực thi',
              'Bảng 3.3 - Một số giới hạn mặc định của application',
              'Bảng 3.4 - Semantic decisions và deterministic control',
              'Bảng tại mục 4.2 - Vai trò và ranh giới trách nhiệm',
              'Bảng 6.1 - Outcome và tài nguyên logic trong fixtures',
              'Bảng 6.2 - Hai đợt chạy thử với Groq',
              'Bảng 6.3 - So sánh ba cấu hình trên Gemini 3.1 Flash-Lite',
              'Bảng 6.4 - Tổng số token theo từng tình huống',
              'Bảng 6.5 - Điểm đánh giá bổ sung bằng AI']
    for caption in tables:
        story.append(Paragraph(escape(caption), body))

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
        for element in tree:
            tag = element.tag
            if tag in ('h1', 'h2', 'h3', 'h4'):
                if tag == 'h2' and (element.text or '').startswith('6.7.'):
                    story.append(PageBreak())
                story.append(Paragraph(inline(element), {'h1': chapter, 'h2': section}.get(tag, minor)))
            elif tag == 'table':
                data = [[Paragraph(inline(c), cell) for c in row] for row in element.findall('.//tr')]
                widths = [475 / len(data[0])] * len(data[0])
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
                story += [Image(str(path), width=w * scale, height=h * scale), Spacer(1, 8)]
            elif tag not in ('hr',):
                story.append(Paragraph(inline(element), body))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    def footer(canvas, doc):
        if doc.page > 1:
            canvas.setFont('Report', 8)
            canvas.setFillColor(colors.HexColor('#5a6c7c'))
            canvas.drawString(60, 28, 'CS311 | Bản thảo | Đánh giá bằng AI')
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
