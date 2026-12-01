"""Optional integration checks: requires Streamlit and its testing API."""
import importlib.util
import unittest
from pathlib import Path

@unittest.skipUnless(importlib.util.find_spec('streamlit'), 'Streamlit 미설치: 화면 통합 테스트 미실행')
class TestApp(unittest.TestCase):
    def test_page_and_submit(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=30).run()
        self.assertFalse(app.exception)
        app.text_area[0].set_value('2008년의 폴더폰 자료이다.').run()
        self.assertFalse(app.exception)
        app.text_area[1].set_value('교육부의 중학생 스마트폰 사용과 학습 집중력 조사 자료').run()
        next(b for b in app.button if b.label=='답안 점검하기').click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any('평가요소별 답안 점검' in h.value for h in app.header))
        app.text_area[0].set_value('수정한 답안').run()
        self.assertFalse(app.exception)
        self.assertTrue(any('이전 점검 결과' in w.value for w in app.warning))
        self.assertFalse(any('평가요소별 답안 점검' in h.value for h in app.header))

if __name__=='__main__': unittest.main()
