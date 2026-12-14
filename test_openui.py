import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_grounding import Fake,response,exp,audit
from agent import lab_answer
from inventory import load
from openui_view import programs,html_document

class Selection(unittest.TestCase):
    def test_strict_rejects_unselected(self):
        f=Fake(response(experiments=[exp()]),response(experiments=[exp(('R0010',),title='고체 외관 비교')]),audit((0,True)))
        a,t=lab_answer('실험 추천',call=f,selected_names=['탄산칼슘'],strict=True,guided=True)
        self.assertEqual(t['accepted_ids'],['R0010']);self.assertEqual(t['attempts'],2)
        self.assertIn('선택 시료 조건 위반',f.requests[1][0][-1]['content'])
    def test_non_strict_requires_selected(self):
        f=Fake(response(experiments=[exp(('R0023',))]),response(experiments=[exp(('R0023',))]))
        a,t=lab_answer('실험 추천',call=f,selected_names=['탄산칼슘'],guided=True)
        self.assertFalse(t['cards'])
    def test_empty_strict(self):
        a,t=lab_answer('실험 추천',call=Fake(),strict=True,guided=True);self.assertEqual(t['calls'],0)
    def test_invalid_selection(self):
        a,t=lab_answer('실험 추천',call=Fake(),selected_names=['없는 시료'],guided=True);self.assertEqual(t['calls'],0)
    def test_guided_cannot_skip_to_concept(self):
        f=Fake(response('concept',answer='개념'),response(experiments=[exp()]),audit((0,True)))
        a,t=lab_answer('실험 추천',call=f,guided=True);self.assertEqual(t['attempts'],2);self.assertTrue(t['cards'])
    def test_program_uses_validated_ids(self):
        f=Fake(response(experiments=[exp()]),audit((0,True)))
        a,t=lab_answer('실험 추천',call=f,guided=True)
        p=programs(t);self.assertEqual(len(p),1);self.assertTrue(p[0].startswith('root = Card('));self.assertNotIn('위치:',p[0]);self.assertIn('탄산칼슘',p[0])
        t['accepted_ids']=[];self.assertEqual(programs(t),[])
    def test_script_escaping(self):
        h=html_document('root = Card([TextContent("</script><script>bad()</script>")])','<img src=x>')
        self.assertNotIn('</script><script>bad()',h);self.assertIn('&lt;img',h);self.assertIn('window.__OpenUI',h)
    def test_field_and_harness(self):
        f=Fake(response(experiments=[exp()]),audit((0,True)))
        a,t=lab_answer('뇌과학 관련 탐구',call=f,guided=True,field='뇌과학')
        self.assertIn('뇌과학',f.requests[0][0][0]['content']);self.assertIn('selection_rules.md',f.requests[0][0][0]['content'])
    def test_all_selected_rejects_partial_then_retries(self):
        f=Fake(response(experiments=[exp(('R0010',),title='고체 외관 비교')]),response(experiments=[exp()]),audit((0,True)))
        a,t=lab_answer('두 시료의 탐구 추천',call=f,selected_names=['탄산칼슘','탄산수소나트륨'],strict=True,guided=True,require_all=True)
        self.assertEqual(t['attempts'],2);self.assertEqual(set(t['accepted_ids']),{'R0010','R0023'})
        self.assertIn('선택 시료 조건 위반',f.requests[1][0][-1]['content'])
    def test_followup_preserves_selected_scope(self):
        f=Fake(response(experiments=[exp()]),response(experiments=[exp(('R0010',),title='고체 외관 비교')]),audit((0,True)))
        h=[{'role':'user','content':'외관 중심으로 탐구해 줘'},{'role':'assistant','content':'가짜 위치 SECRET-999'}]
        a,t=lab_answer('다른 주제도 추천해 줘',history=h,call=f,selected_names=['탄산칼슘'],strict=True,guided=True,require_all=True)
        self.assertEqual(t['accepted_ids'],['R0010']);self.assertIn('외관 중심으로',str(f.requests));self.assertNotIn('SECRET-999',str(f.requests))
    def test_experiment_to_materials_partial(self):
        f=Fake(response('missing',lookup_ids=['R0175','R9999'],missing_names=['증류수']))
        a,t=lab_answer('하이드로젤 탐구 필요 시료',call=f,guided=True,way='실험 → 시료')
        self.assertEqual(t['matched_requirement_ids'],['R0175']);self.assertIn('적합성 미검증',a);self.assertIn('증류수',a);self.assertNotIn('R9999',a)
    def test_audit_receives_scope(self):
        f=Fake(response(experiments=[exp()]),audit((0,True)))
        a,t=lab_answer('물성 비교',call=f,selected_names=['탄산칼슘','탄산수소나트륨'],strict=True,guided=True,require_all=True)
        self.assertIn('서버 선택 조건',str(f.requests[1]));self.assertIn('require_all',str(f.requests[1]))
if __name__=='__main__': unittest.main()
