"""HWPX/DOCX 일반 초안의 수치 규격 검사. 전자결재 승인 자체를 보장하지 않는다."""
from __future__ import annotations
import argparse
from pathlib import Path
import re
from render import BODY_FONT,TITLE_FONT,BODY_PT,TITLE_PT,INDENT_PT,ATTACH_INDENT_PT,MARGINS
from gongmun import FIELD, MARKERS

def near(x,y,tol=.07):
    return x is not None and abs(x-y)<=tol

def expected(text,index,state):
    if index==0: return TITLE_FONT,TITLE_PT,0,state
    m=FIELD.match(text)
    if m:
        role=m.group(1)
        if role=="제목": state="body"
        elif role not in {"수신","경유"}: state="closing"
        return (TITLE_FONT,TITLE_PT,0,state) if role=="제목" else (BODY_FONT,BODY_PT,0,state)
    if state=="body":
        if text.startswith("붙임"): return BODY_FONT,BODY_PT,0,"attachments"
        for level,pat in enumerate(MARKERS):
            if pat.match(text.lstrip()): return BODY_FONT,BODY_PT,level*INDENT_PT,state
        return BODY_FONT,BODY_PT,INDENT_PT,state
    if state=="attachments": return BODY_FONT,BODY_PT,ATTACH_INDENT_PT if MARKERS[0].match(text.lstrip()) else 0,state
    return BODY_FONT,BODY_PT,0,state

def check_hwpx(path):
    from hwpx import HwpxDocument
    issues=[]; doc=HwpxDocument.open(path)
    try:
        report=doc.validate()
        if not report.ok: issues.extend("XML 검증: "+str(e) for e in report.errors)
        for i,s in enumerate(doc.sections,1):
            props=s.properties; page=props.page_size; margins=props.page_margins
            mm=lambda n:n*25.4/7200
            if not near(mm(page.width),210) or not near(mm(page.height),297): issues.append(f"{i}구역: A4 규격 아님")
            for side,value in MARGINS.items():
                if not near(mm(getattr(margins,side)),value): issues.append(f"{i}구역 {side} 여백: {mm(getattr(margins,side)):.2f}mm (기준 {value}mm)")
        state="head"
        for index,p in enumerate(doc.paragraphs):
            if not p.text.strip(): continue
            font,size,indent,state=expected(p.text,index,state)
            label=f"{index+1}문단"
            if p.line_spacing.type.value!="PERCENT" or p.line_spacing.value!=160: issues.append(label+" 줄간격 160% 아님")
            if not near(p.spacing_before_pt,0) or not near(p.spacing_after_pt,0): issues.append(label+" 문단 간격 0pt 아님")
            if not near(p.first_line_indent_mm,indent*25.4/72): issues.append(label+" 들여쓰기 불일치")
            for r in p.runs:
                if not r.text: continue
                if r.fonts.hangul!=font: issues.append(label+f" 한글 글꼴 {r.fonts.hangul!r} (기준 {font})")
                if not near(r.size,size): issues.append(label+f" 크기 {r.size}pt (기준 {size}pt)")
                if r.letter_spacing!=0: issues.append(label+" 자간 0% 아님")
        if len(doc.tables): issues.append("표 내 서식은 수동 확인 필요")
        if not any(p.text.strip() for p in doc.paragraphs): issues.append("검사할 본문 없음")
    finally: doc.close()
    return issues

def check_docx(path):
    from docx import Document
    from docx.oxml.ns import qn
    issues=[];doc=Document(path)
    for i,s in enumerate(doc.sections,1):
        if not near(s.page_width.mm,210) or not near(s.page_height.mm,297): issues.append(f"{i}구역: A4 규격 아님")
        for key,value in MARGINS.items():
            x=getattr(s,key+"_margin")
            if not near(x.mm if x else None,value): issues.append(f"{i}구역 {key} 여백 불일치 (기준 {value}mm)")
    state="head"
    for index,p in enumerate(doc.paragraphs):
        if not p.text.strip():continue
        font,size,indent,state=expected(p.text,index,state)
        label=f"{index+1}문단";fmt=p.paragraph_format
        pt=lambda v:v.pt if v is not None else None
        if not isinstance(fmt.line_spacing,float) or not near(fmt.line_spacing,1.6,.001): issues.append(label+" 줄간격 160% 아님/직접 값 없음")
        if not near(pt(fmt.space_before),0) or not near(pt(fmt.space_after),0): issues.append(label+" 문단 간격 0pt 아님/직접 값 없음")
        if not near(pt(fmt.first_line_indent),indent): issues.append(label+" 들여쓰기 불일치/직접 값 없음")
        for r in p.runs:
            if not r.text:continue
            pr=r._element.rPr
            face=pr.rFonts.get(qn("w:eastAsia")) if pr is not None and pr.rFonts is not None else None
            if face!=font: issues.append(label+f" 한글 글꼴 {face!r} (기준 {font})")
            if not near(pt(r.font.size),size): issues.append(label+f" 글자 크기 (기준 {size}pt)")
            spacing=pr.find(qn("w:spacing")) if pr is not None else None
            if spacing is None or spacing.get(qn("w:val"))!="0": issues.append(label+" 자간 0pt 직접 값 없음/불일치")
    if doc.tables: issues.append("표 내 서식은 수동 확인 필요")
    if not any(p.text.strip() for p in doc.paragraphs): issues.append("검사할 본문 없음")
    return issues

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input",type=Path);a=p.parse_args()
    try:
        if a.input.suffix.lower()==".hwpx": issues=check_hwpx(a.input)
        elif a.input.suffix.lower()==".docx": issues=check_docx(a.input)
        else:p.error("HWPX 또는 DOCX만 지원")
    except Exception as e: print(f"검사 실패: {e}");return 2
    for issue in issues: print(issue)
    if not issues: print("자동 서식 수치 검사 통과 (렌더링/기관 결재 확인 별도)")
    return int(bool(issues))
if __name__=="__main__":raise SystemExit(main())
