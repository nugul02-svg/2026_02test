import json
from pathlib import Path
import unittest
from copy import deepcopy
from data import SETS,QUESTIONS
from grading import *
ROOT=Path(__file__).resolve().parents[1]
CASES=json.loads((ROOT/'tests/test_cases.json').read_text(encoding='utf-8'))
class TestGrading(unittest.TestCase):
    def test_all_cases(self):
        self.assertEqual(len(CASES),90)
        for case in CASES:
            with self.subTest(case=case['id']):
                q=next(q for q in QUESTIONS if q['id']==case['question'])
                f=next(f for f in q['fields'] if f['id']==case['field'])
                results=check_answer(case['answer'],f['criteria'])
                self.assertEqual(len(results),len(f['criteria']))
                self.assertEqual({r['id'] for r in results},{c['id'] for c in f['criteria']})
                self.assertTrue(all(r['status'] in {'미작성','관련 표현 확인','추가 확인 필요','오류 가능성 · 다시 확인'} for r in results))
                if case['overall']=='미작성': self.assertTrue(all(r['status']=='미작성' for r in results))
                else: self.assertTrue(all(r['status']!='미작성' for r in results))
    def test_known_traps(self):
        targets={'1A-06':'A1','1A-12':'A1','1B-06':'B2','1B-08':'B2','2-06':'C2','2-17':'C5','3-14':'D1','3-15':'D2','3-16':'D1','3-17':'D2','3-18':'D2','3-19':'D3','3-20':'D1','3-21':'D5'}
        for case in CASES:
            if case['id'] in targets:
                with self.subTest(case=case['id']):
                    q=next(q for q in QUESTIONS if q['id']==case['question']); f=next(f for f in q['fields'] if f['id']==case['field'])
                    r=next(r for r in check_answer(case['answer'],f['criteria']) if r['id']==targets[case['id']])
                    self.assertTrue(r['warnings'])
    def test_state(self):
        q=QUESTIONS[0]; r=new_record(q)
        with self.assertRaises(ValueError): submit(q,r)
        update_answer(r,'a','첫 답안'); first=submit(q,r)
        self.assertIs(current_result(r),first)
        update_answer(r,'a','수정 답안'); self.assertIsNone(current_result(r)); self.assertEqual(first['answers']['a'],'첫 답안')
        update_answer(r,'b','두번째 답안'); submit(q,r); self.assertFalse(can_finish(q,r))
        r['self_check']={c['id']:'판단이 어려움' for f in q['fields'] for c in f['criteria']}; r['reviewed']=True
        self.assertTrue(can_finish(q,r)); r['done']=True
        update_answer(r,'b','새 답안'); self.assertFalse(r['done']); self.assertFalse(can_finish(q,r))
    def test_files(self):
        self.assertEqual(validate_sets(SETS,ROOT),([],[]))
        s=deepcopy(SETS); s[0]['sources']['s2']['image']='missing.png'; self.assertEqual(validate_sets(s,ROOT)[1],['missing.png'])
    def test_normalize(self):
        self.assertEqual(normalize(' 43％P '),'43%p'); self.assertEqual(normalize('43 퍼센트포인트'),'43 %p')
        with self.assertRaises(ValueError): normalize(None)
        with self.assertRaises(ValueError): normalize('x'*(MAX_CHARS+1))
    def test_model_no_definite_grade(self):
        for q in QUESTIONS:
            for f in q['fields']:
                results=check_answer(f['model'],f['criteria'])
                self.assertTrue(any(r['status']=='관련 표현 확인' for r in results))
                self.assertFalse(any(r['warnings'] for r in results),str(results))
if __name__=='__main__': unittest.main()
