import unittest
from inventory import load, trace_locations, norm
from agent import lab_answer
from test_grounding import no_api, Fake, response, exp, audit

class LocationPatch(unittest.TestCase):
    def test_short_aliases(self):
        rows=load()
        for name in ('한천','전분','녹말'):
            for suffix in (' 위치','은 어디에 있어?'):
                a,t=lab_answer(name+suffix,call=no_api)
                tab=trace_locations(t,rows)
                self.assertTrue(tab, name+suffix)
                self.assertIn('위치:',a)
                self.assertEqual(t['calls'],0)
                self.assertTrue(all(x['위치'] not in ('교사 확인 필요','위치 미기록') for x in tab))
    def test_lookup_only_table(self):
        a,t=lab_answer('대리석 위치',call=no_api)
        self.assertTrue(trace_locations(t,load()))
        self.assertEqual(t['accepted_ids'],[])
    def test_table_ignores_restricted_ids(self):
        r=next(r for r in load() if not r.show_location)
        self.assertEqual(trace_locations({'accepted_ids':[r.id],'location_ids':[r.id]},load()),[])
    def test_recommend_table(self):
        a,t=lab_answer('탐구 추천',call=Fake(response(experiments=[exp()]),audit((0,True))))
        self.assertTrue(trace_locations(t,load()))
    def test_missing_requirement_table(self):
        a,t=lab_answer('실험 준비물',call=Fake(response('missing',lookup_ids=['R0010'],missing_names=['증류수'])))
        self.assertTrue(trace_locations(t,load()))
