"""일반 기안문 초안의 구조 및 표기 검사. 외부 통신 없이 실행한다."""
from __future__ import annotations
import argparse
import datetime as dt
import re
from dataclasses import dataclass, asdict
from pathlib import Path
import json

FIELDS = ("수신", "경유", "제목", "발신", "수신자", "기안자", "검토자", "협조자", "결재권자",
          "시행", "접수", "우편번호", "주소", "홈페이지", "전화", "팩스", "전자우편", "공개구분")
CLOSING = set(FIELDS[3:])
FIELD = re.compile(r"^(" + "|".join(FIELDS) + r")(?:[ \t]{2,}|:\s*)(.*)$")
DATE = re.compile(r"(?<!\d)(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.(?!\d)")
TIME = re.compile(r"(?<![\d:])(\d{1,2}):(\d{2})(?![\d:])")
AMOUNT = re.compile(r"(?:금\s*)?(\d[\d,]*)원(?:\(([가-힣]+)원\))?")
MARKERS = [
    re.compile(r"^(\d+)\.\s"), re.compile(r"^([가-힣])\.\s"),
    re.compile(r"^(\d+)\)\s"), re.compile(r"^([가-힣])\)\s"),
    re.compile(r"^\((\d+)\)\s"), re.compile(r"^\(([가-힣])\)\s"),
    re.compile(r"^([①-⑳])\s"), re.compile(r"^([㉮-㉻])\s")]
HANGUL_ORDER = "가나다라마바사아자차카타파하"

@dataclass(frozen=True)
class Issue:
    level: str
    code: str
    line: int
    message: str

def korean_amount(n: int) -> str:
    """양의 정수 원 단위의 관용적 한글 독음."""
    if n == 0: return "영"
    if not 0 <= n < 10**20: raise ValueError("지원 범위 0~10^20 미만")
    digits, large = "영일이삼사오육칠팔구", ("", "만", "억", "조", "경")
    result = []
    for group in range(5):
        n, part = divmod(n, 10000)
        if part:
            chars = []
            for place, unit in zip((1000, 100, 10, 1), "천백십 "):
                d, part = divmod(part, place)
                if d:
                    chars.append(("" if d == 1 and place > 1 else digits[d]) + unit.strip())
            result.insert(0, "".join(chars) + large[group])
    return "".join(result)

def records(text: str):
    """역할, 원래 텍스트, 행 번호: Markdown은 첫 기관명에만 #을 허용한다."""
    state = "head"
    for i, raw in enumerate(text.splitlines(), 1):
        if not raw.strip(): continue
        if raw.startswith("# "):
            yield "institution", raw[2:].strip(), i
            continue
        m = FIELD.match(raw)
        if m:
            key, value = m.groups()
            if key == "제목": state = "body"
            elif key in CLOSING: state = "closing"
            yield key, value.strip(), i
        else:
            yield state, raw.rstrip(), i

def lint(text: str) -> list[Issue]:
    findings = []
    def add(level, code, i, msg): findings.append(Issue(level, code, i, msg))
    rows = list(records(text))
    if not rows or rows[0][0] != "institution":
        add("error", "HEAD001", 1, "첫 행에 # 기관명을 입력하세요.")
    seen = {}
    for role, value, i in rows:
        if role in FIELDS or role == "institution":
            if role in seen: add("error", "FIELD_DUP", i, f"{role} 중복")
            seen[role] = i
            if not value and role not in {"경유", "접수", "협조자"}:
                add("warning", "FIELD_EMPTY", i, f"{role} 값 확인")
        if role == "head": add("error", "HEAD002", i, "제목 앞에 불명확한 텍스트가 있습니다.")
        if role == "closing": add("warning", "CLOSE002", i, "결문 형식과 항목을 확인하세요.")
        if re.search(r"\{\{.*?\}\}|\[확인 필요\]", value):
            add("warning", "UNRESOLVED", i, "미확정 값: 실제 결재 전 확인")
        if re.search(r"\d{4}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일|\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b", value):
            add("warning", "DATE001", i, "날짜는 2027. 1. 4. 형식 권장(예외 사유 확인)")
        for m in DATE.finditer(value):
            y, mo, day = map(int, m.groups())
            try: dt.date(y, mo, day)
            except ValueError: add("error", "DATE002", i, "존재하지 않는 날짜")
            if m.group() != f"{y}. {mo}. {day}.":
                add("warning", "DATE003", i, "날짜의 온점 뒤 띄어쓰기를 확인하세요.")
        if re.search(r"(오전|오후)\s*\d{1,2}:\d{2}|\d{1,2}\s*시\s*\d{1,2}\s*분", value):
            add("warning","TIME001",i,"24시간제 HH:MM 표기 확인")
        for m in TIME.finditer(value):
            h, mi = map(int, m.groups())
            if len(m.group(1)) != 2: add("warning","TIME003",i,"한 자리 시각은 07:09처럼 0을 붙여 표시")
            if h > 23 or mi > 59:
                add("error", "TIME002", i, "시각 범위 오류")
        if role == "body":
            for m in AMOUNT.finditer(value):
                try: expected = korean_amount(int(m.group(1).replace(",", "")))
                except ValueError: continue
                if m.group(2) is None:
                    add("warning", "MONEY001", i, "금액 한글 병기 확인(표·통계 등 예외 검토)")
                elif m.group(2).removeprefix("금") not in {expected, "일"+expected}:
                    add("warning", "MONEY002", i, f"금액과 한글 병기 대조: {expected}원")
    internal = any(r=="수신" and v=="내부결재" for r,v,_ in rows)
    for key in ("수신","제목") if internal else ("수신","제목","발신"):
        if key not in seen: add("error", "REQUIRED", 1, f"{key} 필드 누락")
    if internal and "발신" in seen: add("warning","INTERNAL_SENDER",seen["발신"],"발신할 필요 없는 내부결재에는 발신 명의 생략")
    if "수신" in seen and "제목" in seen and seen["수신"] >= seen["제목"]: add("error","ORDER",1,"수신란은 제목 앞에 위치해야 합니다.")
    if all(k in seen for k in ("수신","제목","발신")) and not seen["수신"] < seen["제목"] < seen["발신"]:
        add("error", "ORDER", 1, "두문 → 본문 → 결문 순서 확인")
    if any(r=="수신" and v=="수신자 참조" for r,v,_ in rows) and "수신자" not in seen:
        add("error","RECIPIENTS",seen["수신"],"결문에 수신자 목록 필요")
    body = [(v,i) for r,v,i in rows if r=="body"]
    if not body: add("error","BODY001",1,"본문 내용이 없습니다.")
    else:
        last, i = body[-1]
        if not re.search(r"  끝\.$",last):
            add("warning","END001",i,"일반 텍스트 본문/붙임의 마지막은 두 칸 띄고 끝. 표시(표 종료 등은 수동 확인)")
        for value, i in body[:-1]:
            if re.search(r"  끝\.$",value):
                add("error","END002",i,"끝. 뒤에 본문 또는 붙임이 이어집니다.")
    # 번호 수준과 같은 수준의 연속성. 표, 특수기호, 번호 없는 문단은 수동 검토.
    counters = {}
    attachments = False
    for value,i in body:
        content = value.lstrip()
        if content.startswith("붙임"):
            counters.clear()
            attachments = True
            content = content[2:].lstrip()
        if attachments:
            if not re.search(r"(\d+\s*(부|매|개|건|식))",content):
                add("warning","ATTACH001",i,"붙임에 첨부물 명칭과 수량을 표시하세요.")
        for level, pattern in enumerate(MARKERS):
            m = pattern.match(content)
            if not m: continue
            token = m.group(1)
            number = int(token) if token.isdigit() else (HANGUL_ORDER.index(token)+1 if token in HANGUL_ORDER else ord(token)-ord("①")+1 if "①"<=token<="⑳" else ord(token)-ord("㉮")+1 if "㉮"<=token<="㉻" else 0)
            if level and level-1 not in counters:
                add("warning","LIST001",i,"상위 항목 없이 하위 항목이 시작됨")
            if number and number != counters.get(level,0)+1:
                add("warning","LIST002",i,"같은 수준의 항목 번호 순서 확인")
            counters[level] = number
            for k in list(counters):
                if k>level: del counters[k]
            if level and not attachments and len(value)-len(content) != level*2:
                add("warning","LIST003",i,"하위 항목 들여쓰기: 단계마다 공백 두 칸(본 템플릿 규칙)")
            break
    for key in ("기안자","결재권자","공개구분"):
        if key not in seen: add("warning","CLOSE001",1,f"{key}는 기관 전자결재 시스템에서 확인")
    return findings

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input",type=Path); ap.add_argument("--json",action="store_true")
    ap.add_argument("--strict",action="store_true",help="경고도 실패로 처리")
    a=ap.parse_args()
    issues=lint(a.input.read_text(encoding="utf-8-sig"))
    if a.json: print(json.dumps([asdict(x) for x in issues],ensure_ascii=False,indent=2))
    else:
        for x in issues: print(f"{x.level.upper()} {x.code} {x.line}행: {x.message}")
        if not issues: print("자동 표기 검사 통과 (수동 결재 검토 필요)")
    return int(any(x.level=="error" or a.strict for x in issues))
if __name__=="__main__": raise SystemExit(main())
