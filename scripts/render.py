"""가상/일반 기안문 초안을 HWPX 우선, DOCX 차선으로 출력한다."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
from gongmun import records, lint

BODY_FONT = "휴먼명조"
TITLE_FONT = "HY헤드라인M"
BODY_PT, TITLE_PT = 15, 16
INDENT_PT = 15  # 편람 52쪽: 2타 = 한글 1자(전각 15pt 근사)
ATTACH_INDENT_PT = 45  # 붙임(한글 2자)과 공백 2타 뒤 번호 정렬
INDENT_MM = INDENT_PT * 25.4 / 72
MARGINS = dict(top=20, bottom=10, left=20, right=20)

def layout(text):
    attachments = False
    for role, val, _ in records(text):
        if role=="institution": yield role,val,0
        elif role=="body":
            leading=len(val)-len(val.lstrip())
            if val.startswith("붙임"): attachments = True
            # 항목 번호의 위치는 입력한 단계로, 일반 문장은 첫 줄 두 타.
            numbered=__import__("re").match(r"(?:\d+[.)]|[가-힣][.)]|\([\d가-힣]+\)|[①-⑳㉮-㉻])\s",val.lstrip())
            yield role,val.lstrip(),ATTACH_INDENT_PT if attachments and numbered and not val.startswith("붙임") else leading/2*INDENT_PT if numbered else 0 if attachments else INDENT_PT
        else: yield role,f"{role}  {val}",0

def render_hwpx(text, output):
    from hwpx import HwpxDocument
    doc=HwpxDocument.new()
    try:
        props=doc.sections[0].properties
        unit=lambda mm: round(mm*7200/25.4)
        props.set_page_size(width=unit(210), height=unit(297), orientation="PORTRAIT")
        props.set_page_margins(**{k:unit(v) for k,v in MARGINS.items()},header=0,footer=0,gutter=0)
        for i,(role,val,indent) in enumerate(layout(text)):
            p=doc.paragraphs[0] if i==0 else doc.add_paragraph(val)
            if i==0: p.text=val
            title=role in {"기관명","institution","제목"}
            doc.styles.apply_paragraph_format(paragraph=p,alignment="CENTER" if role in {"institution","발신"} else "LEFT",
                line_spacing=160,indent_left_mm=0,indent_right_mm=0,first_line_indent_mm=indent*25.4/72,
                spacing_before_pt=0,spacing_after_pt=0)
            for run in p.runs:
                if run.text: run.set_format(font=TITLE_FONT if title else BODY_FONT,size=TITLE_PT if title else BODY_PT,letter_spacing=0,ratio=100,bold=title)
        doc.save(output)
    finally: doc.close()

def render_docx(text,output):
    from docx import Document
    from docx.shared import Mm,Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    doc=Document()
    doc.core_properties.author=""
    doc.core_properties.title="공문서 초안"
    doc.core_properties.last_modified_by=""
    sec=doc.sections[0]; sec.page_width=Mm(210); sec.page_height=Mm(297)
    for k,v in MARGINS.items(): setattr(sec,k+"_margin",Mm(v))
    sec.header_distance=Mm(0); sec.footer_distance=Mm(0)
    for role,val,indent in layout(text):
        p=doc.add_paragraph()
        p.alignment=WD_ALIGN_PARAGRAPH.CENTER if role in {"institution","발신"} else WD_ALIGN_PARAGRAPH.LEFT
        fmt=p.paragraph_format; fmt.first_line_indent=Pt(indent); fmt.left_indent=Pt(0);fmt.right_indent=Pt(0)
        fmt.line_spacing=1.6;fmt.space_before=Pt(0);fmt.space_after=Pt(0)
        title=role in {"institution","제목"}
        run=p.add_run(val); run.font.name=TITLE_FONT if title else BODY_FONT; run.font.size=Pt(TITLE_PT if title else BODY_PT);run.bold=title
        pr=run._element.get_or_add_rPr(); fonts=pr.rFonts
        for lang in ("ascii","hAnsi","eastAsia","cs"): fonts.set(qn("w:"+lang),run.font.name)
        spacing=OxmlElement("w:spacing");spacing.set(qn("w:val"),"0");pr.append(spacing)
    doc.save(output)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path);p.add_argument("output",type=Path,help="확장자 생략 시 HWPX 우선");p.add_argument("--format",choices=("auto","hwpx","docx"),default="auto")
    a=p.parse_args(); text=a.input.read_text(encoding="utf-8-sig")
    if any(x.level=="error" for x in lint(text)): p.error("본문 구조 오류: gongmun.py로 검사하세요.")
    mode=a.format if a.format!="auto" else a.output.suffix.lower().lstrip(".") or "auto"
    if mode not in {"auto","hwpx","docx"}: p.error("지원하는 확장자: hwpx/docx")
    a.output.parent.mkdir(parents=True,exist_ok=True)
    if mode in {"auto","hwpx"}:
        out=a.output.with_suffix(".hwpx")
        if out.exists(): p.error(f"기존 파일 보호: {out}")
        try:
            render_hwpx(text,out); print(out); return 0
        except Exception as e:
            # 부분 파일은 성공으로 알리지 않고 실패 시 차선 파일 생성
            if out.exists(): out.unlink()
            if mode=="hwpx": print(f"HWPX 생성 실패: {e}",file=sys.stderr);return 1
            print(f"HWPX 생성 실패, DOCX로 차선 출력: {e}",file=sys.stderr)
    out=a.output.with_suffix(".docx")
    if out.exists(): p.error(f"기존 파일 보호: {out}")
    render_docx(text,out);print(out);return 0
if __name__=="__main__": raise SystemExit(main())
