# 대한민국 공문서 작성 스킬
공무원을 위한 일반 기안문·시행문 초안 작성 보조 도구. Markdown 서식 입력 → 표기 검수 → HWPX 우선 출력(DOCX 차선) → 수치 검수를 지원합니다.

**비공식 오픈소스 프로젝트**입니다. 행정안전부 인증 도구가 아니며, 기관별 업무관리시스템 서식과 최신 법령이 우선합니다. 실제 결재·발송 및 법적 효력은 자동으로 보장하지 않습니다.

## 설치

Python 3.10 이상을 권장합니다.

```bash
git clone https://github.com/dudogeng/korean-official-document.git
cd korean-official-document
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```

AI 도구에서는 저장소 전체를 하나의 스킬 폴더로 가져온 뒤 `SKILL.md`를 사용하세요. 스킬 설치 위치와 지원 여부는 사용하는 도구별 지침을 따릅니다. HWPX는 [python-hwpx](https://pypi.org/project/python-hwpx/), DOCX는 [python-docx](https://pypi.org/project/python-docx/)를 이용합니다. 종속 라이브러리는 각자 라이선스가 적용됩니다.

## 사용 순서

```bash
python scripts/gongmun.py examples/example-letter.md --strict
python scripts/render.py examples/example-letter.md output/example
python scripts/check_format.py output/example.hwpx
python -m unittest discover -s tests -v
```

- `render.py ... output/example`은 확장자 없이 지정하면 HWPX 우선, 실패 시 DOCX 차선을 선택하고 실제 경로를 출력합니다. 차선 출력일 때 검수 경로도 `output/example.docx`로 바꾸세요.
- DOCX 명시 생성: `python scripts/render.py examples/example-letter.md output/example.docx`. HWPX 명시 생성은 `.hwpx`를 사용합니다.
- `gongmun.py --json`은 구조화 결과를 출력합니다. 종료 코드: 정상 0, 오류 1, 잘못된 명령 2. 경고는 기본 0, `--strict`는 1.
- `check_format.py`는 정상 0, 불일치 1, 파일 읽기/검사 실패 2.
- 템플릿은 Markdown 일반 문법 전체를 지원하지 않습니다. 첫 줄 `# 기관명`, 필드는 이름 뒤 공백 두 칸, 본문은 평문과 계층 번호, 결문은 발신 등 필드로 작성하세요. 출력 파일을 덮어쓰지 않습니다.
- 초안 작성자는 한/글/워드의 인쇄 미리보기와 기관 결재 시스템에서 실제 양식을 최종 확인해야 합니다. 이 프로젝트는 실제 개인정보, 기관 내부 공문, 글꼴 파일을 포함하지 않습니다.

## 기본 서식

A4 세로, 여백 위20·아래10·좌우20mm, 휴먼명조 15pt, 제목 HY헤드라인M 16pt, 줄간격 160%, 자간 0%, 문단 앞뒤 0pt, 일반 첫 줄 두 타(한글 1자, 15pt 근사). 최고 수준 번호는 기본선에서 시작하고 하위 항목은 단계마다 2타 들입니다. **용지 및 항목 배치는 편람을 따르고, 글꼴·크기·줄간격 등 수치는 사용자 지정 실무 프로필이며 법령의 모든 기관 공통 의무라고 주장하지 않습니다.**

## 기준 자료

확인일: **2027. 1. 1. (한국시간)**

| 자료 | 확인 사항 |
|---|---|
| [행정안전부 『2025 행정업무운영 편람』](https://www.mois.go.kr/frt/bbs/type001/commonSelectBoardArticle.do?bbsId=BBSMSTR_000000000012&nttId=122878) | 게시일 2026. 1. 2., 최종 PDF(2025. 12. 17.) 및 HWPX 게시 확인. 동일 제목의 최종 PDF 원문(383쪽) 확보, 인쇄 쪽수 49~55, 57~62쪽 및 153쪽 직접 대조. |
| [행정업무의 운영 및 혁신에 관한 규정 제7조](https://www.law.go.kr/LSW/lsLinkCommonInfo.do?lsJoLnkSeq=1019964653) | 2026. 10. 2. 시행(대통령령 제36728호). 작성 언어, 간결성, 숫자·날짜·시간 및 A4 규격. |
| [같은 규정 시행규칙 제2조](https://www.law.go.kr/lsLinkCommonInfo.do?lsJoLnkSeq=1011879717) · [전문](https://www.law.go.kr/LSW/lsInfoP.do?lsiSeq=252189) | 2023. 6. 28. 시행(행정안전부령 제408호). 항목 구분 순서와 금액 표기. |
| [같은 규정 시행규칙 제4조](https://www.law.go.kr/LSW/lsLawLinkInfo.do?chrClsCd=010202&lsJoLnkSeq=900765268) | 두문·본문·결문, 붙임 및 끝 표시. |
| [국립국어원 온라인가나다, 2026. 7. 20. 답변](https://www.korean.go.kr/front/onlineQna/onlineQnaView.do?mn_id=&pageIndex=1&qna_seq=333952) | 편람 59~60쪽의 붙임 목록 마침표 예시 확인. |

법령과 공개 자료는 원문 링크로 참조하며, 글꼴·정부 문서 원문을 이 저장소의 MIT 대상으로 재배포하지 않습니다. 편람 153쪽의 여백 예시는 민원서식 작성 해설이므로 일반 기안문 전체의 법정 의무로 확대하지 않습니다.

## 파일 구성

| 파일 | 역할 |
|---|---|
| SKILL.md | AI용 작성·검수·출력 절차 |
| references/writing-guide.md | 법령 요약 및 실무 가이드 |
| templates/letter.md | 입력용 템플릿 |
| examples/example-letter.md | 가상 기관의 교육 협조 공문 |
| scripts/gongmun.py | 표기·구조 검사 |
| scripts/render.py | HWPX / DOCX 생성 |
| scripts/check_format.py | 저장된 서식 수치 점검 |
| tests/test_gongmun.py | 정상·오류 검출 및 두 형식 생성/재열기 테스트 |
| requirements.txt | 의존성 |
| LICENSE | MIT |

## 검증 범위

Python 3.12, python-hwpx 7.5.0, python-docx 1.2.0으로 예시 문서 생성 및 재열기, HWPX XML 검증, 수치 일치와 잘못된 여백 검출 등 16개 테스트를 실행해 모두 통과했습니다. 한컴오피스/워드 GUI 조판과 기관 전자결재 실제 반입은 검증하지 못했습니다. 표와 첨부 실물, 관인·서명, 업무별 법적 적합성, 글꼴 설치 여부 등은 수동 검수 대상입니다.

## 라이선스

MIT. 독립적으로 작성한 코드 및 템플릿에 적용됩니다.
