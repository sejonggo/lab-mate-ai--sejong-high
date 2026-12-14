import unittest
from dataclasses import replace
from inventory import load, MD, parse_md, inventory_display, location_label, card_locations, model_evidence, source
from agent import lab_answer
from test_grounding import no_api, Fake, response, exp, audit
from openui_view import programs

class LocationDisplay(unittest.TestCase):
    def setUp(self): self.rows=load();self.byid={r.id:r for r in self.rows}
    def test_display_policy_counts(self):
        self.assertEqual(len(self.rows),353)
        self.assertEqual(sum(r.show_location for r in self.rows),41)
        self.assertEqual(sum(r.eligible for r in self.rows),24)
        self.assertEqual(sum(bool(r.location) for r in self.rows),41)
    def test_lookup_only_location(self):
        r=next(r for r in self.rows if r.ko=='대리석')
        self.assertFalse(r.eligible); self.assertTrue(r.show_location)
        a,t=lab_answer('대리석은 어디에 있어?',call=no_api)
        self.assertIn('위치: '+r.location,a);self.assertIn('위치 조회 전용',a)
        self.assertEqual(t['accepted_ids'],[])
        self.assertEqual(inventory_display(r)['위치'],r.location)
    def test_restricted_location_injection_ignored(self):
        r=next(r for r in self.rows if not r.show_location)
        text=MD.read_text(encoding='utf-8')
        line=next(l for l in text.splitlines() if l.startswith('| '+r.id+' |'))
        changed=text.replace(line,line.replace('교사 확인 필요','FAKE-PLACE'))
        parsed={x.id:x for x in parse_md(changed)}[r.id]
        self.assertFalse(parsed.location)
        self.assertEqual(location_label(parsed),'교사 확인 필요')
        self.assertNotIn('FAKE-PLACE',source(parsed))
    def test_card_locations_only_verified_ids(self):
        f=Fake(response(experiments=[exp()]),audit((0,True)))
        a,t=lab_answer('실험 추천',call=f,guided=True)
        tab=card_locations(t,self.rows)
        self.assertEqual({x['근거'] for x in tab},set(t['accepted_ids']))
        self.assertTrue(all(x['위치']==self.byid[x['근거']].location for x in tab))
        t['accepted_ids']=[];self.assertEqual(card_locations(t,self.rows),[])
    def test_external_render_and_model_exclude_location(self):
        f=Fake(response(experiments=[exp()]),audit((0,True)))
        a,t=lab_answer('실험 추천',call=f,guided=True)
        self.assertNotIn('위치:',programs(t)[0]);self.assertNotIn('| 위치 |',model_evidence(self.rows))
        r=next(r for r in self.rows if r.show_location and not r.eligible)
        self.assertNotIn(r.identity,model_evidence(self.rows))
    def test_distinct_missing_and_restricted_labels(self):
        r=next(r for r in self.rows if r.eligible)
        self.assertEqual(location_label(replace(r,location='')),'위치 미기록')
        r=next(r for r in self.rows if not r.show_location)
        self.assertEqual(location_label(r),'교사 확인 필요')
