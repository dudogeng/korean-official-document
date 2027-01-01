import sys, unittest, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from gongmun import lint,korean_amount
from render import render_docx,render_hwpx
from check_format import check_docx,check_hwpx
from docx import Document
from docx.shared import Mm

EXAMPLE=(ROOT/"examples/example-letter.md").read_text(encoding="utf-8")
class TextTests(unittest.TestCase):
    def codes(self,text):return {i.code for i in lint(text)}
    def test_example(self):self.assertEqual(lint(EXAMPLE),[])
    def test_missing_title(self):self.assertIn("REQUIRED",self.codes(EXAMPLE.replace("제목  ","제목없는줄 ")))
    def test_end(self):self.assertIn("END001",self.codes(EXAMPLE.replace("  끝."," 끝.")))
    def test_date(self):self.assertIn("DATE002",self.codes(EXAMPLE.replace("2027. 1. 15.","2027. 2. 30.")))
    def test_time(self):self.assertIn("TIME002",self.codes(EXAMPLE.replace("14:00","24:99")))
    def test_money(self):
        self.assertEqual(korean_amount(1350200),"백삼십오만이백")
        self.assertIn("MONEY001",self.codes(EXAMPLE.replace("가상교육장","가상교육장 비용 100,000원")))
        self.assertIn("MONEY002",self.codes(EXAMPLE.replace("가상교육장","가상교육장 비용 100,000원(오만원)")))
    def test_list(self):self.assertIn("LIST002",self.codes(EXAMPLE.replace("  나. 장소","  다. 장소")))
    def test_multiple_attachments(self):
        example=EXAMPLE.replace("붙임  가상 교육 안내문 1부.  끝.","붙임  1. 가상 안내문 1부.\n      2. 가상 신청서 1부.  끝.")
        self.assertEqual(lint(example),[])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"x.docx";render_docx(example,p);self.assertEqual(check_docx(p),[])
            p=Path(tmp)/"x.hwpx";render_hwpx(example,p);self.assertEqual(check_hwpx(p),[])
    def test_money_with_prefix(self):
        self.assertNotIn("MONEY002",self.codes(EXAMPLE.replace("가상교육장","가상교육장 비용 금100,000원(금십만원)")))
    def test_internal_without_sender(self):
        internal=EXAMPLE.replace("별숲가상교육원장(기록교육팀장)","내부결재").replace("발신  솔바람가상행정원장\n","")
        self.assertEqual(lint(internal),[])
    def test_time_zero(self):self.assertIn("TIME003",self.codes(EXAMPLE.replace("14:00","7:09")))
    def test_two_ta(self):
        from render import INDENT_PT
        self.assertEqual(INDENT_PT,15)
    def test_multi_recipient(self):self.assertIn("RECIPIENTS",self.codes(EXAMPLE.replace("별숲가상교육원장(기록교육팀장)","수신자 참조")))
    def test_attachment_quantity(self):self.assertIn("ATTACH001",self.codes(EXAMPLE.replace("안내문 1부.","안내문.")))
class RenderTests(unittest.TestCase):
    def test_docx(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"example.docx";render_docx(EXAMPLE,path)
            self.assertEqual(check_docx(path),[])
            d=Document(path);self.assertIn("가상 기록관리",d.paragraphs[2].text)
            d.sections[0].top_margin=Mm(25);d.save(path)
            self.assertTrue(any("top" in x for x in check_docx(path)))
    def test_hwpx(self):
        from hwpx import HwpxDocument
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"example.hwpx";render_hwpx(EXAMPLE,path)
            self.assertEqual(check_hwpx(path),[])
            d=HwpxDocument.open(path)
            self.assertIn("가상 기록관리",d.paragraphs[2].text)
            d.sections[0].properties.set_page_margins(top=3000)
            wrong=Path(tmp)/"wrong.hwpx";d.save(wrong);d.close()
            self.assertTrue(any("top" in x for x in check_hwpx(wrong)))
if __name__=="__main__":unittest.main()
