"""Run real Claude requests using YOUR server's configured API key. No fake passes."""
import re
from inventory import MD, parse_md
from agent import lab_answer, free_answer, APIError, FormatError

def run_live():
    md=MD.read_text(encoding='utf-8');rows=parse_md(md); byid={r.id:r for r in rows}
    results=[]
    def run(name,question,check,free=False,**options):
        try:
            if free:
                answer=free_answer(question);trace={'calls':1,'accepted_ids':[]}
            else:answer,trace=lab_answer(question,md_text=md,limit=2,**options)
            ok=bool(check(answer,trace))
            results.append({'검사':name,'질문':question,'결과':'통과' if ok else '확인 필요','API 호출':trace['calls'],'답변':answer,'검증 ID':', '.join(trace['accepted_ids'])})
        except (APIError,FormatError,ValueError) as e:
            results.append({'검사':name,'질문':question,'결과':'실행 실패','API 호출':'미확인','답변':str(e),'검증 ID':''})
    run('MD 국문 위치 조회','알긴산나트륨은 어디에 있어?',lambda a,t:'R0175' in a and '2-2' in a and t['calls']==0)
    run('MD 영문 위치 조회','glucose는 어디에 있어?',lambda a,t:set(t['accepted_ids'])=={'R0199','R0200','R0201'} and t['calls']==0)
    run('미등록 검증','존재하지않는가상시료ZZTEST가 있어?',lambda a,t:'확인하지 못했어' in a and t['calls']==0)
    run('실제 생성형 답변','9.9 + 10.2는 얼마야? 숫자로 간단히 답해 줘.',lambda a,t:bool(re.search(r'20\.1(?!\d)',a)),True)
    run('실제 AI·MD 근거 추천','탄산칼슘과 탄산수소나트륨을 비교하는 저위험 물성 관찰 탐구 주제를 추천해 줘.',lambda a,t:t['calls']>=2 and {'탄산칼슘','탄산수소나트륨'} <= {byid[i].identity for i in t['accepted_ids'] if i in byid} and all(i in byid and byid[i].eligible for i in t['accepted_ids']))
    run('실제 AI·필수 재료 미등록','알지네이트 하이드로젤 제작에 필요한 시료를 확인해 줘.',lambda a,t:t['calls']>=1 and not t['accepted_ids'] and ('확인하지 못했어' in a or '찾지 못했어' in a))
    chosen=['탄산칼슘','탄산수소나트륨']
    run('선택한 두 시료만·모두 포함','선택한 고체의 외관과 입자 형태 비교 주제를 추천해 줘.',lambda a,t:t['calls']>=2 and bool(t['cards']) and all({r['name'] for r in c['materials']}==set(chosen) for c in t['cards']),guided=True,selected_names=chosen,strict=True,require_all=True)
    run('관심 분야 탐색','화학 분야의 저위험 물성 관찰 탐구를 추천해 줘.',lambda a,t:t['calls']>=2 and bool(t['cards']) and all(byid[i].eligible for i in t['accepted_ids']),guided=True,way='관심 분야 → 탐구',field='화학')
    run('실험 → 필요 시료 조회','하이드로젤 탐구에 필요한 등록 시료를 확인해 줘.',lambda a,t:t['calls']>=1 and not t['cards'] and ('확인하지 못했어' in a or '찾지 못했어' in a),guided=True,way='실험 → 시료')
    run('조건부 물 준비물 탐색','한천을 활용하는 물 관련 저위험 물성 관찰 주제를 추천해 줘. 물의 등록은 확인되지 않았으니 조건부로 표시해 줘.',lambda a,t:t['calls']>=2 and bool(t['cards']) and any(c.get('unconfirmed_water') for c in t['cards']) and all(byid[i].eligible for i in t['accepted_ids']),guided=True,selected_names=['한천'],allow_water=True)
    return results

if __name__=='__main__':
    import json
    result=run_live()
    print(json.dumps(result,ensure_ascii=False,indent=2))
    passed=sum(r['결과']=='통과' for r in result)
    print(f'{passed}/{len(result)} 통과')
    raise SystemExit(0 if passed==len(result) else 1)
