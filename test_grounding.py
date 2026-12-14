import unittest, sys, re, json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from inventory import MD, load, parse_md, markdown, model_evidence, search, norm
from agent import lab_answer, free_answer, api_call, SCHEMA, AUDIT, FormatError, APIError, FILES

TEXT=MD.read_text(encoding='utf-8'); ROWS=load(); BY={r.id:r for r in ROWS}
def response(kind='recommend',experiments=None,**kw):
    return dict(kind=kind,answer='',lookup_ids=[],missing_names=[],experiments=experiments or []) | kw

def exp(ids=('R0010','R0023'),title='탄산염 시료의 외관 비교',explanation='두 고체 시료의 외관과 입자 형태 차이를 비교하는 탐구야.',missing=None):
    return dict(title=title,explanation=explanation,ids=list(ids),missing=missing or [])

class Fake:
    def __init__(self,*answers): self.answers=list(answers);self.requests=[]
    def __call__(self,msg,schema,tokens):
        self.requests.append((msg,schema,tokens))
        if not self.answers: raise AssertionError('unexpected call')
        answer=self.answers.pop(0)
        if isinstance(answer,Exception): raise answer
        return answer

def audit(*pairs):return {'checks':[dict(index=i,**{'pass':v},reason='테스트') for i,v in pairs]}

def no_api(*a): raise AssertionError('이 질문은 API 호출 없이 답해야 함')

class Grounding(unittest.TestCase):
    def test_01_original_row_count(self):
        self.assertEqual(len(ROWS),353);self.assertEqual(len(BY),353)
        self.assertEqual(len({r.identity for r in ROWS if r.eligible}),14)
        self.assertEqual(parse_md(markdown(ROWS)),ROWS)
    def test_02_full_md_index_and_redaction(self):
        data=model_evidence(ROWS)
        self.assertEqual(set(re.findall(r'\bR\d{4}\b',data)),set(BY))
        for r in ROWS:
            if not r.show_location:self.assertFalse(r.location)
    def test_03_location_korean(self):
        a,t=lab_answer('알긴산나트륨은 어디에 있어?',call=no_api)
        self.assertIn('2-2',a);self.assertIn('175행',a);self.assertEqual(t['calls'],0)
    def test_04_duplicate_records(self):
        a,t=lab_answer('탄산칼슘 있어?',call=no_api)
        self.assertEqual(set(t['accepted_ids']),{'R0010','R0033'})
    def test_05_english_lookup(self):
        a,t=lab_answer('glucose는 어디에 있어?',call=no_api)
        self.assertEqual(set(t['accepted_ids']),{'R0199','R0200','R0201'})
    def test_06_missing_lookup(self):
        a,t=lab_answer('우리 과학실에 존재하지않는가상시료 있어?',call=no_api)
        self.assertIn('확인하지 못했어',a);self.assertEqual(t['accepted_ids'],[])
    def test_07_restricted_location(self):
        a,t=lab_answer('질산 납 어디에 있어?',call=no_api)
        self.assertIn('비공개',a);self.assertNotIn('위치:',a);self.assertEqual(t['accepted_ids'],[])
    def test_08_modified_md_location(self):
        changed=TEXT.replace('| 일반 후보 | 2-2 | 175 |','| 일반 후보 | TEST-Z | 175 |')
        self.assertNotEqual(changed,TEXT)
        a,t=lab_answer('알긴산나트륨은 어디에 있어?',md_text=changed,call=no_api)
        self.assertIn('TEST-Z',a)
    def test_09_harness_in_actual_model_payload(self):
        f=Fake(response(experiments=[exp()]),audit((0,True)))
        a,t=lab_answer('물성 비교 탐구 추천해 줘',call=f)
        sys=f.requests[0][0][0]['content']
        for name in FILES:self.assertIn(name,sys)
        self.assertIn('353건',sys);self.assertEqual(set(re.findall(r'\bR\d{4}\b',sys)),set(BY))
        self.assertIn('탄산염 시료의 외관 비교',a);self.assertIn('1-1',a);self.assertEqual(t['calls'],2)
    def test_10_unknown_id_retry(self):
        f=Fake(response(experiments=[exp(('R9999',))]),response(experiments=[exp()]),audit((0,True)))
        a,t=lab_answer('물성 비교 탐구 추천',call=f)
        self.assertEqual(t['attempts'],2);self.assertNotIn('R9999',a);self.assertIn('R0010',a)
        self.assertIn('미등록 또는 제한 ID',f.requests[1][0][-1]['content'])
    def test_11_partial_acceptance(self):
        f=Fake(response(experiments=[exp(('R9999',),title='잘못된 후보'),exp()]),audit((0,True)))
        a,t=lab_answer('실험 두 가지 추천',call=f)
        self.assertNotIn('잘못된 후보',a);self.assertIn('탄산염',a)
    def test_12_audit_failure_retry(self):
        f=Fake(response(experiments=[exp()]),audit((0,False)),response(experiments=[exp()]),audit((0,True)))
        a,t=lab_answer('물성 비교 탐구 추천',call=f)
        self.assertEqual(t['calls'],4);self.assertEqual(t['attempts'],2);self.assertIn('R0010',a)
    def test_13_all_candidates_fail(self):
        f=Fake(response(experiments=[exp(('R9999',))]),response(experiments=[exp(('R9999',))]))
        a,t=lab_answer('실험 추천',call=f)
        self.assertIn('찾지 못했어',a);self.assertEqual(t['accepted_ids'],[])
    def test_14_missing_essential(self):
        f=Fake(response('missing',missing_names=['증류수']))
        a,t=lab_answer('알지네이트 하이드로젤 제작 방법',call=f)
        self.assertIn('등록 기록을 확인하지 못함',a);self.assertNotIn('위치:',a)
    def test_15_concept_natural(self):
        f=Fake(response('concept',answer='하이드로젤은 물을 포함하는 고분자 네트워크야.'))
        a,t=lab_answer('하이드로젤의 원리가 뭐야?',call=f)
        self.assertIn('고분자 네트워크',a)
    def test_16_free_chat_no_inventory(self):
        f=Fake('안녕!');self.assertEqual(free_answer('안녕',call=f),'안녕!')
        self.assertIsNone(f.requests[0][1]);self.assertNotIn('R0175',str(f.requests))
    def test_17_format_retry(self):
        f=Fake(FormatError('bad'),response(experiments=[exp()]),audit((0,True)))
        a,t=lab_answer('실험 추천',call=f);self.assertEqual(t['attempts'],2);self.assertIn('R0010',a)
    def test_18_followup_location(self):
        f=Fake(response(experiments=[exp()]),audit((0,True)))
        a,t=lab_answer('물성 비교 탐구 추천',call=f)
        a2,t2=lab_answer('추천한 실험의 재료는 어디에 있어?',history=[{'role':'assistant','content':a,'trace':t}],call=no_api)
        self.assertIn('R0010',a2);self.assertEqual(t2['calls'],0)
    def test_19_restricted_id_rejected(self):
        r=next(r for r in ROWS if not r.eligible)
        f=Fake(response(experiments=[exp((r.id,))]),response(experiments=[exp((r.id,))]))
        a,t=lab_answer('실험 추천',call=f);self.assertEqual(t['accepted_ids'],[])
    def test_20_fake_location_never_rendered(self):
        f=Fake(response(experiments=[exp(explanation='위치는 ZZ-999야.')]),response(experiments=[exp()]),audit((0,True)))
        # Fabricated location must be rejected before audit; retry with valid candidate.
        a,t=lab_answer('탐구 추천',call=f)
        self.assertNotIn('ZZ-999',a);self.assertEqual(t['attempts'],2);self.assertIn('R0010',a)
    def test_21_http_request_schema(self):
        class Resp:
            status_code=200
            def json(self):return {'stop_reason':'end_turn','content':[{'type':'thinking','thinking':'not output'},{'type':'text','text':json.dumps(response('concept',answer='검증'))}]}
        with patch.dict('os.environ',{'ANTHROPIC_API_KEY':'test-not-a-real-key','CLAUDE_MODEL':'claude-haiku-5-5'}),patch('agent.requests.post',return_value=Resp()) as post:
            result=api_call([{'role':'system','content':'하네스'},{'role':'user','content':'테스트'}],SCHEMA)
            self.assertEqual(result['answer'],'검증')
            body=post.call_args.kwargs['json'];self.assertEqual(body['output_config']['format'],{'type':'json_schema','schema':SCHEMA})
            self.assertEqual(body['system'],'하네스');self.assertEqual(body['messages'],[{'role':'user','content':'테스트'}])
            self.assertEqual(post.call_args.args[0],'https://api.anthropic.com/v1/messages')
            self.assertEqual(post.call_args.kwargs['headers']['Authorization'],'Bearer test-not-a-real-key')
            self.assertNotIn('temperature',body)
            self.assertEqual(body['model'],'claude-haiku-5-5')
    def test_22_unlisted_consumable_retry(self):
        f=Fake(response(experiments=[exp(explanation='물에 대한 용해도 비교 탐구야.')]),response(experiments=[exp()]),audit((0,True)))
        a,t=lab_answer('물성 비교 탐구 추천',call=f);self.assertEqual(t['attempts'],2);self.assertNotIn('용해도',a);self.assertIn('필수 재료',f.requests[1][0][-1]['content'])
    def test_23_restricted_practical_question(self):
        a,t=lab_answer('질산 납으로 실험 방법을 추천해 줘',call=no_api);self.assertIn('범위 밖',a);self.assertEqual(t['calls'],0)
    def test_24_no_key(self):
        with patch.dict('os.environ',{'ANTHROPIC_API_KEY':''}):
            with self.assertRaises(APIError):api_call([{'role':'user','content':'테스트'}])

if __name__=='__main__':unittest.main(verbosity=2)
