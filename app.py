from pathlib import Path
import json
import difflib
import streamlit as st
from grading import (new_record,update_answer,submit,current_result,can_finish,validate_sets,MAX_CHARS)

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title='국어 서·논술형 학습실',layout='wide',initial_sidebar_state='expanded')
try:
    from data import SETS
    errors,missing=validate_sets(SETS,ROOT)
    if errors: raise ValueError(' / '.join(errors))
    if not SETS: raise ValueError('학습 세트가 없습니다.')
except Exception as exc:
    st.error('교육 콘텐츠를 읽을 수 없습니다. 교사에게 data.py 확인을 요청하세요.')
    st.caption(str(exc)); st.stop()
css=ROOT/'style.css'
try:
    if css.is_file(): st.markdown('<style>'+css.read_text(encoding='utf-8')+'</style>',unsafe_allow_html=True)
except (OSError,UnicodeError): st.warning('디자인 파일을 읽지 못했습니다. 기본 디자인으로 실행합니다.')
if missing: st.warning('일부 자료 이미지가 누락되었습니다. 대체 텍스트를 확인하세요.')
state=st.session_state
if 'records' not in state: state.records={}
if 'quiz' not in state: state.quiz={}
if 'menu' not in state: state.menu='문항 학습'
if 'selected_set' not in state: state.selected_set=SETS[0]['id']
if 'qselect' not in state: state.qselect={}

def record_for(s,q):
    key=s['id']+'/'+q['id']
    if key not in state.records: state.records[key]=new_record(q)
    return state.records[key]

def show_source(s, sid, key):
    src=s['sources'][sid]; st.markdown('**'+src['title']+'**')
    if src.get('source'): st.caption(src['source'])
    if src.get('text'): st.write(src['text'])
    if src.get('image'):
        path=ROOT/src['image']
        if path.is_file():
            try:
                raw=path.read_bytes()
                st.image(raw,use_container_width=True)
                with st.expander('원본 이미지 저장 (확대 열람용)'):
                    st.download_button('원본 이미지 내려받기',raw,file_name=path.name,mime='image/png',key=key+'dl')
            except Exception:
                st.warning('자료 이미지를 읽을 수 없습니다. 교사에게 확인을 요청하세요.')
            if src.get('alt'):
                with st.expander('자료의 문자 정보 (읽기 지원)'): st.write(src['alt'])
        else: st.warning('자료 이미지가 없습니다.'); st.write(src.get('alt','대체 정보 없음'))

def save_widget(rec,fid,wkey):
    update_answer(rec,fid,state[wkey])

def save_self(rec,cid,wkey,review_key):
    rec['self_check'][cid]=state[wkey]; rec['done']=False; rec['reviewed']=False; rec['model_open']=False
    if review_key in state: state[review_key]=False

def save_reflection(rec,wkey):
    rec['reflection']=state[wkey]

def set_review(rec,wkey):
    rec['reviewed']=state[wkey]; rec['done']=False

def show_materials(s,q,prefix):
    st.subheader('제시 자료')
    ids=['context','draft']+q['sources']+[x for x in s['sources'] if x not in q['sources'] ]
    labels={'context':'글쓰기 맥락','draft':'초고',**{k:v['title'].split(']')[0]+']' for k,v in s['sources'].items()}}
    tab=st.selectbox('읽을 자료',ids,format_func=lambda x:labels[x],key=prefix+'source')
    if tab=='context': st.write(s['context'].replace('\n','  \n'))
    elif tab=='draft':
        for n,p in enumerate(s['draft'],1):
            if n in q['related']: st.info(f'{n}. {p}')
            else: st.write(f'{n}. {p}')
    else: show_source(s,tab,prefix+tab)

with st.sidebar:
    st.title('국어 학습실')
    st.caption('답안을 성장시키는 국어 교실')
    sid=st.selectbox('학습 세트',[s['id'] for s in SETS],format_func=lambda v:next(s['title'] for s in SETS if s['id']==v),key='selected_set')
    s=next(s for s in SETS if s['id']==sid)
    qs=s['questions']; records=[record_for(s,q) for q in qs]
    done=sum(r['done'] for r in records)
    st.progress(done/len(qs),text=f'학습 완료 {done}/{len(qs)} 문항')
    menu=st.radio('메뉴',['문항 학습','개념 복습','학습 기록'],key='menu')
    st.caption('이름·학번을 입력하지 마세요. 기록은 접속 세션에만 보관됩니다. 종료 전 학습 기록을 내려받을 수 있습니다.')

st.title('국어 서·논술형 학습실')
st.caption(s['subtitle'])
if menu=='문항 학습':
    st.caption('자료 확인 → 답안 작성 → 점검 → 수정 → 성찰')
    def label(q):
        r=record_for(s,q); status='학습 완료' if r['done'] else '점검 완료' if current_result(r) else '작성 중' if any(r['answers'].values()) else '미학습'
        return f'{qs.index(q)+1}. {q["title"]} · {status}'
    qkey='select_'+sid
    if qkey not in state: state[qkey]=qs[0]['id']
    qid=st.selectbox('문항 선택',[q['id'] for q in qs],format_func=lambda v:label(next(q for q in qs if q['id']==v)),key=qkey)
    q=next(q for q in qs if q['id']==qid); rec=record_for(s,q); prefix=sid+'/'+qid+'/'
    step='학습 완료' if rec['done'] else '성찰' if rec['reviewed'] else '점검' if current_result(rec) else '수정' if rec['history'] else '답안 작성' if any(rec['answers'].values()) else '자료 확인'
    st.caption('현재 단계: '+step)
    left,right=st.columns([0.45,0.55],gap='large')
    with left:
        with st.container(border=True): show_materials(s,q,prefix)
    with right:
        st.subheader(q['title']); st.write(q['prompt'])
        with st.container(border=True):
            st.markdown('**답안 작성 조건**')
            for c in q['conditions']: st.write('• '+c)
            if q.get('frame'): st.caption('문장 틀'); st.write(q['frame'])
        for f in q['fields']:
            fid=f['id']; wk=prefix+'answer_'+fid
            if wk not in state: state[wk]=rec['answers'][fid]
            st.text_area(f['label'],key=wk,height=140 if len(q['fields'])>1 else 230,on_change=save_widget,args=(rec,fid,wk),max_chars=MAX_CHARS)
            st.caption(f'{len(rec["answers"][fid])}자 · 평가 분량 제한 없음')
        if rec['history'] and not current_result(rec): st.warning('답안이 수정되었습니다. 이전 점검 결과는 현재 답안에 적용되지 않습니다.')
        if st.button('다시 점검하기' if rec['history'] else '답안 점검하기',type='primary',key=prefix+'submit',disabled=not any(v.strip() for v in rec['answers'].values()),use_container_width=True):
            try: submit(q,rec); st.rerun()
            except (ValueError,TypeError) as exc: st.error(str(exc))
        if rec['history']:
            with st.expander('최초 답안 보기'):
                for f in q['fields']: st.text(f['label']+'\n'+rec['history'][0]['answers'][f['id']])
    snap=current_result(rec)
    if snap:
        st.divider(); st.header('평가요소별 답안 점검')
        st.caption(f'{len(rec["history"])}차 제출 · 외부 AI 없이 표현 단서를 점검합니다. 관련 표현 확인은 정답 또는 의미 충족을 보장하지 않습니다.')
        for f in q['fields']:
            st.subheader(f['label'])
            for c,r in zip(f['criteria'],snap['results'][f['id']]):
                cid=c['id']; status=r['status']
                with st.container(border=True):
                    st.markdown('**'+c['title']+'**')
                    if status.startswith('오류'): st.warning('⚠ '+status)
                    elif status=='관련 표현 확인': st.info('✓ '+status+' (표현 단서)')
                    else: st.caption('? '+status)
                    st.write(r['feedback'])
                    if r['evidence']: st.text('발견된 표현: '+', '.join(r['evidence']))
                    if r['warnings']: st.text('다시 확인할 표현: '+', '.join(r['warnings']))
                    hk=prefix+'hint_'+cid
                    with st.expander('단계별 사고 도움말'):
                        n=rec['hints'].get(cid,1)
                        for i,h in enumerate(c['hints'][:n],1): st.write(f'{i}단계. {h}')
                        if n<len(c['hints']) and st.button('다음 도움말',key=hk): rec['hints'][cid]=n+1; st.rerun()
                    # Versioned widget keys prevent a previous submission's self-check being reused.
                    wk=prefix+f'self_{len(rec["history"])}_'+cid
                    opts=['충족했다고 생각함','더 보완하고 싶음','판단이 어려움']
                    st.radio('나의 자기 점검',opts,index=opts.index(rec['self_check'][cid]) if cid in rec['self_check'] else None,key=wk,on_change=save_self,args=(rec,cid,wk,prefix+f'review_{len(rec["history"])}'),horizontal=True)
        st.caption('수정하려면 위 답안 입력란에서 편집하고 다시 점검하세요. 수정 횟수에 제한은 없습니다.')
        ids={c['id'] for f in q['fields'] for c in f['criteria']}
        ready=ids<=set(rec['self_check']) and all(v.strip() for v in rec['answers'].values())
        rw=prefix+f'review_{len(rec["history"])}'
        st.checkbox('자료와 작성 조건을 다시 읽고 자기 점검을 마쳤습니다.',value=rec['reviewed'],disabled=not ready,key=rw,on_change=set_review,args=(rec,rw))
        st.subheader('답안 비교 및 성찰')
        if ready and rec['reviewed']:
            if st.button('모범 답안 확인하기',key=prefix+'model'): rec['model_open']=True
            if rec['model_open']:
                for f in q['fields']:
                    st.markdown('**'+f['label']+'**')
                    a,b=st.columns(2)
                    with a:
                        st.caption('최초 답안'); st.text(rec['history'][0]['answers'][f['id']]); st.caption('나의 현재 답안'); st.text(rec['answers'][f['id']])
                    with b: st.caption('모범 답안'); st.write(f['model'])
                    with st.expander('다른 허용 답안'):
                        for ans in f['accepted']: st.write(ans)
                st.caption('모범 답안과 표현이 같을 필요는 없습니다. 작성 조건과 의미를 비교하세요.')
        else: st.caption('모든 입력 항목 작성 및 자기 점검 후 모범 답안을 열 수 있습니다.')
        reflection_key=prefix+'reflection'
        if reflection_key not in state: state[reflection_key]=rec['reflection']
        st.text_area('배운 점 (선택)',key=reflection_key,on_change=save_reflection,args=(rec,reflection_key),max_chars=MAX_CHARS)
        if st.button('학습 마무리하기',type='primary',disabled=not can_finish(q,rec),key=prefix+'finish'):
            rec['done']=True; st.rerun()
        if rec['done']: st.success('학습 완료 · 자기 점검과 성찰을 마쳤습니다.')
elif menu=='개념 복습':
    st.header('개념 다시 살펴보기')
    for i,(qid,title,prompt,options,correct,explain) in enumerate(s['concepts']):
        key=sid+'/quiz/'+str(i); r=state.records[sid+'/'+qid]
        recommend=any(v!='충족했다고 생각함' for v in r['self_check'].values()) or any(x['status'].startswith('오류') for rows in (current_result(r) or {}).get('results',{}).values() for x in rows)
        with st.expander(title+(' · 복습 권장' if recommend else '')):
            st.write(prompt); choice=st.radio('선택',list(range(len(options))),format_func=lambda v:options[v],index=state.quiz.get(key,{}).get('choice'),key=key)
            if choice is not None:
                state.quiz[key]=dict(title=title,choice=choice,correct=choice==correct)
                if choice==correct: st.success('개념을 잘 이해했습니다.')
                else: st.info('개념을 다시 확인해 보세요.')
                st.write(explain)
else:
    st.header('나의 학습 기록')
    st.progress(done/len(qs),text=f'{done}/{len(qs)} 문항 완료')
    st.caption('점수나 정답률이 아닌 학습 절차 완료 비율입니다.')
    a,b,c=st.columns(3); a.metric('완료 문항',done); b.metric('재제출 횟수',sum(max(0,len(r['history'])-1) for r in records)); c.metric('복습 개념',sum(k.startswith(sid+'/') for k in state.quiz))
    for q,r in zip(qs,records):
        with st.expander(q['title']+' · '+('학습 완료' if r['done'] else '학습 중')):
            for n,snap in enumerate(r['history'],1):
                st.markdown(f'**{n}차 제출**')
                for f in q['fields']:
                    st.text(f['label']+'\n'+snap['answers'][f['id']])
                    for result in snap['results'][f['id']]: st.caption(result['title']+' — '+result['status'])
            if r['history']:
                for f in q['fields']:
                    first=r['history'][0]['answers'][f['id']]; last=r['answers'][f['id']]
                    st.caption(f['label']+' · 최초 답안과 현재 답안의 문자 비교 (의미 평가 아님)')
                    st.code(' '.join(difflib.ndiff(first.split(),last.split())),language=None)
            st.text('성찰: '+r['reflection'])
    try:
        payload=json.dumps({'set':sid,'records':{k:v for k,v in state.records.items() if k.startswith(sid+'/')},'quiz':{k:v for k,v in state.quiz.items() if k.startswith(sid+'/')}},ensure_ascii=False,indent=2)
        st.download_button('학습 기록 내려받기',payload.encode('utf-8'),file_name='learning_record.json',mime='application/json')
    except (TypeError,ValueError): st.error('기록 파일을 만들지 못했습니다. 현재 기록을 화면에서 복사해 보존하세요.')
    st.caption('기록은 개인 기기에 저장됩니다. 공용 기기에서는 파일을 남기지 않도록 주의하세요.')
