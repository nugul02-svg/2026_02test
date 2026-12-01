"""Export a trace of every educational case and observed evidence status."""
from pathlib import Path
import sys,json,csv
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from data import QUESTIONS
from grading import check_answer
cases=json.loads((ROOT/'tests/test_cases.json').read_text(encoding='utf-8'))
counts=Counter(); review=[]; rows=[]
for case in cases:
    q=next(q for q in QUESTIONS if q['id']==case['question']); f=next(f for f in q['fields'] if f['id']==case['field'])
    results=check_answer(case['answer'],f['criteria'])
    for r in results:
        expected=case['expected'].get(r['id'],'')
        counts[r['status']]+=1
        if expected=='O' and r['warnings']: review.append(case['id']+'/'+r['id'])
        rows.append(dict(case_id=case['id'],criterion=r['id'],educational_expected=expected,observed_status=r['status'],evidence=' | '.join(r['evidence']),warnings=' | '.join(r['warnings']),needs_review='yes' if (expected=='O' and r['warnings']) or (expected in ('X','T','?') and r['status']=='관련 표현 확인') else ''))
with (ROOT/'tests/test_report.csv').open('w',encoding='utf-8-sig',newline='') as out:
    w=csv.DictWriter(out,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print('실행 사례:',len(cases),'평가요소별 결과:',len(rows))
print('상태별 건수:',dict(counts))
print('교육적 충족 요소에 경고 발생:',review)
