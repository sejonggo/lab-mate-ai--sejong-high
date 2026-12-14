import unittest
from test_grounding import Fake,response,exp,audit,ROWS
from agent import missing_text,lab_answer

class MissingRegression(unittest.TestCase):
    def test_screenshot_labels_not_exact_names(self):
        a=missing_text(['산화제 및 환원제 역할의 등록된 일반 시료','산화환원 반응 확인용 지시약','물(용매)'],ROWS)
        self.assertIn('역할 이름은 시료명이 아니야',a)
        self.assertIn('없는 것으로 단정하지 않아',a)
        self.assertNotIn('정확히 일치하는 등록 기록',a)
    def test_discovery_retries(self):
        f=Fake(response('missing',missing_names=['일반 시료']),response(experiments=[exp()]),audit((0,True)))
        a,t=lab_answer('물성 비교 탐구 추천',call=f)
        self.assertIn('탄산염 시료의 외관 비교',a); self.assertEqual(t['attempts'],2)
    def test_specific_request_not_substituted(self):
        f=Fake(response('missing',missing_names=['물(용매)'],lookup_ids=['R0175']))
        a,t=lab_answer('알지네이트 하이드로젤 제작에 필요한 재료가 있어?',call=f)
        self.assertIn('실제 확보 여부',a);self.assertIn('R0175',a);self.assertEqual(t['calls'],1)
    def test_failed_retry_stays_uncertain(self):
        f=Fake(response('missing',missing_names=['물']),response(experiments=[exp(('R9999',))]))
        a,t=lab_answer('실험 추천',call=f)
        self.assertIn('검증하지 못했어',a);self.assertEqual(t['accepted_ids'],[])
if __name__=='__main__':unittest.main()
