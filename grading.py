"""Conservative evidence checks, never semantic grading or numerical scoring."""
import re
import unicodedata
from copy import deepcopy

MAX_CHARS=50000

def normalize(value):
    if not isinstance(value,str):
        raise ValueError('답안은 문자열이어야 합니다.')
    if len(value)>MAX_CHARS:
        raise ValueError('기술적 입력 한도를 초과했습니다. 답안을 별도 파일에 보존하고 줄여 입력하세요.')
    s=unicodedata.normalize('NFKC',value).strip()
    s=re.sub(r'퍼센트\s*포인트','%p',s)
    s=s.replace('퍼센트','%')
    return re.sub(r'%\s*[pP]','%p',s)

def check_answer(answer, criteria):
    s=normalize(answer)
    results=[]
    meaningless=not re.search(r'[가-힣A-Za-z]',s)
    for c in criteria:
        evidence=[]; warning=[]
        if s and not meaningless:
            evidence=[m.group(0)[:100] for p in c.get('patterns',[]) if (m:=re.search(p,s))]
            warning=[m.group(0)[:100] for p in c.get('warnings',[]) if (m:=re.search(p,s))]
        if not s: status='미작성'; feedback='답안을 먼저 작성해 보세요.'
        elif meaningless: status='추가 확인 필요'; feedback='의미 있는 답안을 작성해 보세요.'
        elif warning: status='오류 가능성 · 다시 확인'; feedback='자료 또는 표현의 관계를 다시 확인해 보세요. '+c['standard']
        elif evidence and len(evidence)==len(c.get('patterns',[])): status='관련 표현 확인'; feedback='관련 표현을 찾았습니다. 의미가 정확한지는 직접 확인하세요. '+c['standard']
        else: status='추가 확인 필요'; feedback='다양한 표현을 자동으로 판정하기 어렵습니다. '+c['standard']
        results.append(dict(id=c['id'],title=c['title'],status=status,feedback=feedback,evidence=evidence,warnings=warning))
    return results

def check_question(question, answers):
    return {f['id']:check_answer(answers.get(f['id'],''),f['criteria']) for f in question['fields']}

def current_result(record):
    history=record.get('history',[])
    return history[-1] if history and history[-1]['answers']==record['answers'] and history[-1].get('revision')==record.get('revision') else None

def submit(question, record):
    if not any(normalize(v) for v in record['answers'].values()):
        raise ValueError('답안을 하나 이상 작성하세요.')
    result=check_question(question,record['answers'])
    snap=dict(answers=deepcopy(record['answers']),results=result,revision=record['revision'])
    record['history'].append(snap)
    record['self_check']={}; record['reviewed']=False; record['done']=False; record['model_open']=False
    return snap

def update_answer(record, field, value):
    if record['answers'].get(field)!=value:
        record['answers'][field]=value
        record['revision']+=1
        record['done']=False; record['reviewed']=False; record['self_check']={}; record['model_open']=False

def new_record(question):
    return dict(answers={f['id']:'' for f in question['fields']},history=[],revision=0,self_check={},reviewed=False,done=False,model_open=False,reflection='',hints={})

def can_finish(question,record):
    ids={c['id'] for f in question['fields'] for c in f['criteria']}
    return bool(current_result(record) and all(v.strip() for v in record['answers'].values()) and record['reviewed'] and ids <= set(record['self_check']) and all(record['self_check'][i] in ('충족했다고 생각함','더 보완하고 싶음','판단이 어려움') for i in ids))

def validate_sets(sets,root):
    errors=[]; missing=[]; seen=set()
    for s in sets:
        if s['id'] in seen: errors.append('중복 세트 ID: '+s['id'])
        seen.add(s['id']); qids=set()
        if not s['questions']: errors.append('문항 없음: '+s['id'])
        for src in s['sources'].values():
            if src.get('image') and not (root/src['image']).is_file(): missing.append(src['image'])
        for q in s['questions']:
            if q['id'] in qids: errors.append('중복 문항 ID: '+q['id'])
            qids.add(q['id']); fids=set(); cids=set()
            if not q['fields']: errors.append('답안 입력 항목 없음: '+q['id'])
            if sum(f['points'] for f in q['fields'])!=q['points']: errors.append('배점 불일치: '+q['id'])
            for src in q['sources']:
                if src not in s['sources']: errors.append('자료 ID 누락: '+src)
            for f in q['fields']:
                if f['id'] in fids: errors.append('중복 답안 ID: '+f['id'])
                fids.add(f['id'])
                if not f['criteria']: errors.append('평가요소 없음: '+f['id'])
                for c in f['criteria']:
                    if c['id'] in cids: errors.append('중복 평가요소 ID: '+c['id'])
                    cids.add(c['id'])
                    for p in c.get('patterns',[])+c.get('warnings',[]):
                        try: re.compile(p)
                        except re.error: errors.append('정규식 오류: '+c['id'])
    return errors,missing
