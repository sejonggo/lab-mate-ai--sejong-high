import unittest
from test_grounding import Fake,response,exp,audit,ROWS
from agent import lab_answer
from openui_view import programs

class DiscoveryPatch(unittest.TestCase):
    def water_candidate(self,missing=None):
        return exp(('R0172',),title='한천의 수분 관련 물성 관찰',explanation='한천과 물의 관계를 물성 관찰 관점에서 비교하는 탐구야.',missing=['물'] if missing is None else missing)
    def run_answer(self,f,**opts):
        return lab_answer('한천 관련 물성 탐구 추천',call=f,guided=True,selected_names=['한천'],**opts)
    def test_conditional_water_has_visible_unconfirmed_status(self):
        f=Fake(response(experiments=[self.water_candidate()]),audit((0,True)))
        a,t=self.run_answer(f,allow_water=True)
        self.assertEqual(t['conditional_count'],1);self.assertIn('미확인 준비물',a);self.assertIn('수행 가능 판정 아님',a)
        self.assertEqual(t['cards'][0]['unconfirmed_water'],['물']);self.assertIn('미확인 준비물',programs(t)[0])
        self.assertIn('unconfirmed_water',str(f.requests[1]))
    def test_strict_never_accepts_water_exception(self):
        f=Fake(response(experiments=[self.water_candidate()]),response(experiments=[self.water_candidate()]))
        a,t=self.run_answer(f,strict=True,allow_water=True)
        self.assertFalse(t['cards']);self.assertFalse(t['selection']['allow_water']);self.assertIn('미등록 필수 재료 포함',t['rejections'])
    def test_missing_nonwater_still_rejected(self):
        e=self.water_candidate(['미등록가상물질']);f=Fake(response(experiments=[e]),response(experiments=[e]))
        a,t=self.run_answer(f,allow_water=True);self.assertFalse(t['cards']);self.assertEqual(t['calls'],2)
    def test_water_omitted_in_json_still_marked_pending(self):
        f=Fake(response(experiments=[self.water_candidate([])]),audit((0,True)))
        a,t=self.run_answer(f,allow_water=True);self.assertEqual(t['cards'][0]['unconfirmed_water'],['물'])
    def test_water_does_not_bypass_audit(self):
        e=self.water_candidate();f=Fake(response(experiments=[e]),audit((0,False)),response(experiments=[e]),audit((0,False)))
        a,t=self.run_answer(f,allow_water=True);self.assertFalse(t['cards']);self.assertEqual(t['calls'],4)
    def test_generic_missing_retries_to_conditional(self):
        f=Fake(response('missing',missing_names=['물']),response(experiments=[self.water_candidate()]),audit((0,True)))
        a,t=self.run_answer(f,allow_water=True);self.assertEqual(t['attempts'],2);self.assertEqual(t['conditional_count'],1)
        self.assertIn('조건부 후보',f.requests[1][0][-1]['content'])
    def test_subset_of_selected_materials_can_be_used(self):
        f=Fake(response(experiments=[exp(('R0172',),title='한천 고체 물성 관찰')]),audit((0,True)))
        a,t=lab_answer('물성 탐구 추천',call=f,guided=True,selected_names=['한천','젤라틴'],strict=False,require_all=False)
        self.assertEqual(t['accepted_ids'],['R0172']);self.assertEqual(t['conditional_count'],0)
    def test_specific_experiment_never_enables_water_exception(self):
        f=Fake(response('missing',missing_names=['물'],lookup_ids=['R0172']))
        a,t=lab_answer('특정 탐구 필요 시료 확인',call=f,guided=True,way='실험 → 시료',allow_water=True)
        self.assertFalse(t['selection']['allow_water']);self.assertFalse(t['cards']);self.assertIn('확인하지 못했어',a)
    def test_conditional_never_allows_unselected_required_when_strict(self):
        e=exp(('R0172','R0197'),title='고체 물성 비교');f=Fake(response(experiments=[e]),response(experiments=[e]))
        a,t=self.run_answer(f,strict=True,allow_water=True);self.assertFalse(t['cards']);self.assertIn('선택 시료 조건 위반',t['rejections'])
    def test_restricted_id_still_rejected(self):
        r=next(r for r in ROWS if not r.eligible);e=self.water_candidate();e['ids'].append(r.id)
        f=Fake(response(experiments=[e]),response(experiments=[e]))
        a,t=self.run_answer(f,allow_water=True);self.assertFalse(t['cards']);self.assertIn('미등록 또는 제한 ID 포함',t['rejections'])
