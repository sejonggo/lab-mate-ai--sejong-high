import streamlit as st
from inventory import MD, parse_md, digest, search, inventory_display, card_locations, trace_locations
from agent import lab_answer, free_answer, api_call, APIError, FormatError, model_name, FILES
import os,re
from openui_view import programs,html_document
import streamlit.components.v1 as components

st.set_page_config(page_title='LabMate AI V16.3 · Claude · OpenUI',page_icon='🧪',layout='wide')
st.title('🧪 LabMate AI V16.3 · Claude · OpenUI')
st.caption('Markdown 지식 · 에이전트 하네스 · 재고 근거 검증')
# Cloud root-level TOML secrets are exposed as env vars; explicit fallback.
for secret_name in ('ANTHROPIC_API_KEY','CLAUDE_MODEL'):
    if not os.getenv(secret_name):
        try:
            if st.secrets.get(secret_name): os.environ[secret_name]=str(st.secrets[secret_name]).strip()
        except Exception: pass
st.sidebar.caption('Claude API · '+model_name())
try:
    text=MD.read_text(encoding='utf-8');rows=parse_md(text)
except Exception:
    st.error('knowledge/inventory.md가 없거나 형식이 잘못되었습니다. 전체 배포 파일을 확인해 주세요.');st.stop()
rev=digest(text)
st.sidebar.caption('위치 표시 패치 V16.3')
st.sidebar.caption(f'위치 표시 가능 {sum(bool(r.location) for r in rows if r.show_location)}건 / {len(rows)}건')
if sum(bool(r.location) for r in rows if r.show_location)<41:
    st.warning('위치 데이터가 부족합니다. 최신 knowledge/inventory.md를 함께 업로드했는지 확인하세요.')
def render_locations(trace):
    table=trace_locations(trace,rows)
    if table:
        st.caption('MD에서 직접 조회한 보관 위치')
        st.dataframe(table,hide_index=True)

if st.session_state.get('rev')!=rev:
    st.session_state['rev']=rev;st.session_state['free']=[];st.session_state['lab']=[]
page=st.sidebar.radio('메뉴',['홈','시료 검색','AI 실험 도우미','맞춤 실험 탐색'],index=2)
st.sidebar.caption(f'MD 재고 {len(rows)}건 · 버전 {rev}')
if page=='홈':
    a,b=st.columns(2);a.metric('원본 등록 기록',len(rows));b.metric('일반 추천 후보 물질명',len({r.identity for r in rows if r.eligible}))
    st.write('재고 등록은 실제 잔량이나 실험 가능성을 의미하지 않습니다. 일반 시료와 위치 조회 전용 항목은 원본 위치를 표시합니다. 나머지 위치는 교사에게 확인하세요.')
    st.caption('지식 파일: knowledge/inventory.md / 원본 전체 목록 시트')
elif page=='시료 검색':
    q=st.text_input('국문명 또는 영문명으로 검색')
    if q.strip():
        found=search(rows,q);st.write(f'{len(found)}건')
        st.dataframe([inventory_display(r) for r in found],hide_index=True)
    else: st.info('시료 이름을 입력하면 등록 여부를 검색합니다.')
elif page=='맞춤 실험 탐색':
    st.header('보유 시료 기반 탐구 탐색')
    st.caption('일반 추천 허용 시료만 선택할 수 있으며, 등록과 실제 잔량은 다릅니다.')
    way=st.radio('탐색 방식',['시료 → 탐구','실험 → 시료','관심 분야 → 탐구'],horizontal=True)
    names=sorted({r.identity for r in rows if r.eligible})
    chosen=st.multiselect('사용할 등록 시료',names,key='v16_selected') if way=='시료 → 탐구' else []
    if chosen:
        st.caption('선택한 시료의 원본 엑셀 위치')
        st.dataframe([inventory_display(r) for r in rows if r.eligible and r.identity in chosen],hide_index=True)
    strict=st.checkbox('선택한 시료만 사용',value=False,help='켜면 선택 외 시료 및 미확인 준비물을 사용하는 후보는 제외합니다.') if way=='시료 → 탐구' else False
    require_all=st.checkbox('모든 선택 시료를 각 후보에 포함',value=False,help='끄면 선택한 시료 중 일부를 활용한 후보도 추천합니다.') if way=='시료 → 탐구' else False
    allow_water=st.checkbox('물·증류수 확보가 필요한 조건부 후보도 표시',value=True,help='물은 MD에서 등록 확인되지 않았으므로 조건부 후보로만 표시합니다. 선택한 시료만 사용 모드에서는 허용되지 않습니다.') if not strict and way!='실험 → 시료' else False
    field=st.selectbox('관심 분야',['전체','화학','생명과학','물리학','뇌과학','융합과학'])
    query=st.text_area('탐구 조건 또는 원하는 실험',placeholder='예: 고체의 외관과 물성 차이 비교',max_chars=1000)
    n=st.slider('추천 개수 상한',1,5,3)
    use_ui=st.checkbox('OpenUI 카드 렌더링 (외부 CDN 사용)',value=False,help='외부 라이브러리 로딩이 승인된 환경에서만 사용하세요. 미선택 시 일반 텍스트로 표시합니다.')
    scope=(rev,way,tuple(chosen),strict,require_all,field,n,allow_water)
    if st.session_state.get('v16_scope')!=scope:
        st.session_state['v16_scope']=scope; st.session_state['v16_history']=[];st.session_state.pop('v16_result',None)
    if st.button('탐색 대화 초기화'):
        st.session_state['v16_history']=[];st.session_state.pop('v16_result',None)
    guided_history=st.session_state['v16_history']
    if guided_history: st.caption('이전 질문을 유지하면서 같은 시료 조건으로 추가 질문할 수 있어요.')
    if st.button('AI 맞춤 탐구 탐색',type='primary',disabled=(way=='시료 → 탐구' and not chosen) or (way=='실험 → 시료' and not query.strip())):
        st.session_state.pop('v16_result',None)
        try:
            with st.spinner('MD 조회 및 실험 후보 검증 중...'):
                task={'시료 → 탐구':'선택한 등록 시료를 활용하는 저위험 관찰·비교 탐구 추천','실험 → 시료':'입력한 특정 실험에 필요한 시료의 등록 여부 확인. 다른 실험으로 대체하지 말 것','관심 분야 → 탐구':'관심 분야의 저위험 관찰·비교 탐구 추천'}[way]
                q=f'{task}. 관심 분야: {field}. 조건: {query.strip()}'
                answer,trace=lab_answer(q,history=guided_history,md_text=text,limit=n,selected_names=chosen,strict=strict,guided=True,field=field,require_all=require_all,way=way,allow_water=allow_water)
            guided_history.extend([{'role':'user','content':q},{'role':'assistant','content':answer,'trace':trace}])
            st.session_state['v16_result']=(answer,trace,scope)
        except (APIError,FormatError) as e: st.error(str(e))
    result=st.session_state.get('v16_result')
    if result and result[2]==scope:
        answer,trace,_=result
        if trace.get('cards'):
            conditional=trace.get('conditional_count',0)
            st.success(f'등록 시료 조건 충족 후보 {len(trace["cards"])-conditional}개 · 추가 준비물 확인 필요 후보 {conditional}개')
        elif trace.get('rejections'):
            st.warning('조건을 만족하는 후보가 검증되지 않았습니다. 선택 시료만 사용 또는 모두 포함 조건을 확인하고, 필요하면 관심 분야를 전체로 변경하세요.')
        if use_ui and trace.get('cards'):
            for code,card in zip(programs(trace),trace.get('cards',[])):
                fallback=card['title']+'\n'+card.get('status','')+'\n'+card['explanation']+'\n등록 시료: '+', '.join(r['name'] for r in card['materials'])
                if card.get('unconfirmed_water'): fallback+='\n미확인 준비물: '+', '.join(card['unconfirmed_water'])
                components.html(html_document(code,fallback),height=260,scrolling=True)
        location_table=trace_locations(trace,rows)
        if location_table:
            st.caption('추천 시료의 원본 엑셀 위치 (OpenUI 외부 렌더러에는 전송하지 않음)')
            st.dataframe(location_table,hide_index=True)
        st.markdown(answer)
        with st.expander('검증 근거 및 선택 조건'):
            st.json({k:trace[k] for k in ('md_rows','md_digest','calls','attempts','accepted_ids','selection','rejections','conditional_count')})
else:
    mode=st.sidebar.radio('AI 대화 모드',['자유 대화','과학실 실험 지원'],index=1)
    hist=st.session_state['lab' if mode=='과학실 실험 지원' else 'free']
    if st.sidebar.button('새 대화 시작'): hist.clear();st.rerun()
    if st.sidebar.button('AI 연결 확인'):
        try:
            answer=api_call([{'role':'user','content':'한국어로 연결 정상이라고 짧게 답해 줘.'}],None,256);st.sidebar.success(answer)
        except (APIError,FormatError) as e: st.sidebar.error(str(e))
    if st.sidebar.button('MD 기반 실제 AI 테스트'):
        from verify_live import run_live
        with st.spinner('실제 API와 MD 검색을 검증하고 있습니다...'):
            st.session_state['live_results']=run_live()
    if st.session_state.get('live_results'):
        with st.expander('실제 AI 테스트 결과',expanded=True):
            rr=st.session_state['live_results'];st.write(f"{sum(r['결과']=='통과' for r in rr)}/{len(rr)} 통과")
            st.dataframe([{k:v for k,v in r.items() if k!='답변'} for r in rr],hide_index=True)
            for r in rr:
                st.markdown('**'+r['검사']+'**');st.markdown(r['답변'])
    if mode=='과학실 실험 지원':
        st.caption('MD 전체 기록을 로컬 검색하고 일반 시료의 근거만 외부 모델에 전달합니다. 위치는 실제 MD에서 직접 읽습니다.')
    for turn in hist:
        with st.chat_message(turn['role']):
            st.markdown(turn['content'])
            if turn.get('trace'):
                render_locations(turn['trace'])
                with st.expander('재고 근거 검증 정보'):
                    tr=turn['trace'];st.write(f"MD {tr['md_rows']}건 / 버전 {tr['md_digest']} / API 호출 {tr['calls']}회 / 처리 {tr['route']}")
                    st.write('검증된 일반 시료 ID:',', '.join(tr['accepted_ids']) or '없음')
                    if tr['route']=='model': st.caption('하네스: '+', '.join(tr['harness_files']))
    q=st.chat_input('과학실 재고, 탐구 주제 또는 개념을 질문하세요' if mode=='과학실 실험 지원' else '무엇이든 질문해 보세요',max_chars=1500)
    if q and q.strip():
        with st.chat_message('user'):st.write(q)
        with st.chat_message('assistant'):
            try:
                with st.spinner('답변 생성 중...'):
                    if mode=='과학실 실험 지원':
                        m=re.search(r'(\d+)\s*(?:개|가지|종)',q);limit=min(8,max(1,int(m.group(1)))) if m else 5
                        answer,trace=lab_answer(q,hist,text,limit=limit)
                    else: answer=free_answer(q,hist);trace=None
                st.markdown(answer)
                if trace:
                    render_locations(trace)
                    with st.expander('재고 근거 검증 정보'):
                        st.write(f"MD {trace['md_rows']}건 / 버전 {trace['md_digest']} / API 호출 {trace['calls']}회 / 처리 {trace['route']}")
                        st.write('검증된 일반 시료 ID:',', '.join(trace['accepted_ids']) or '없음')
                hist.extend([{'role':'user','content':q},{'role':'assistant','content':answer,'trace':trace}])
            except (APIError,FormatError) as e:st.error(str(e))
            except (ValueError,FileNotFoundError) as e:st.error('지식 파일 또는 응답 형식을 확인해 주세요. '+str(e))
