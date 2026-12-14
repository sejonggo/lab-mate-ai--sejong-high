"""Excel -> Markdown inventory; individual records preserved, restricted metadata withheld."""
from pathlib import Path
from dataclasses import dataclass
import re, unicodedata, hashlib

BASE = Path(__file__).resolve().parent
MD = BASE / 'knowledge' / 'inventory.md'
HEADER = ('위치','화학물질(영문)','화학물질(국문)','규격','입고일','비고(수기/특이사항)')
# Identity aliases, never experimental recipes. Unrecognized identities default restricted.
GROUPS = {
 '탄산칼슘': ('탄산칼슘','calcium carbonate'),
 '탄산수소나트륨': ('탄산수소나트륨','sodium bicarbonate','베이킹소다'),
 '알긴산나트륨': ('알긴산나트륨','sodium alginate','alginic acid, sodium salt','알긴산소듐'),
 '염화칼슘 무수물': ('염화칼슘 무수물','calcium chloride, anhydrous'),
 '염화칼슘': ('염화칼슘','calcium chloride'),
 '염화나트륨': ('염화나트륨','sodium chloride','소금'),
 '염화나트륨 수용액 1mol/L': ('염화나트륨 수용액 1mol/L','sodium chloride solution 1mol/L'),
 '한천': ('한천','한천가루','agar','agar powder'),
 '젤라틴': ('젤라틴','gelatin'),
 '포도당': ('포도당','glucose','dextrose'),
 '전분': ('전분','녹말','starch'),
 '녹말 용액': ('녹말 용액','starch solution'),
 '글리세린': ('글리세린','glycerin','glycerol','글리세롤'),
 '무수구연산': ('무수구연산','시트르산 무수물','citric acid, anhydrous, 99.0%','citric acid, anhydrous, 99.5%'),
 '활성탄': ('활성탄','activated carbon','activated carbon granule'),
 '증류수': ('증류수','distilled water'),
 '물': ('물','water','수돗물'),
 '설탕': ('설탕','sucrose','자당'),
}
def norm(x): return re.sub(r'\s+','',unicodedata.normalize('NFKC',str(x)).casefold())
ALIASES={norm(a): k for k,v in GROUPS.items() for a in v}

# Location visibility is separate from recommendation eligibility. Exact
# source-name pairs only; no substring rules and no user-editable flag.
LOCATION_ONLY_PAIRS = frozenset((norm(ko), norm(en)) for ko,en in (
    ('알루미늄판','aluminium plate'), ('알루미늄 조각','aluminum plate'),
    ('구리 조각','copper plate'), ('구리판','copper plate'),
    ('철 조각','iron plate'), ('대리석','marble'),
    ('아가로스(전기영동용 한천)','ultraspec-agarose'),
    ('','methyl cellulose solution 3%'), ('녹말 수용액 1%',''),
    ('활성과립효모','yeast granule, activity'),
    ('아스코르브산','ascorbic acid, 99.5%'),
))

def location_allowed(ko, en, eligible):
    return eligible or (norm(ko), norm(en)) in LOCATION_ONLY_PAIRS

def cell(x):
    return str(x if x is not None else '').strip().replace('|','｜').replace('\n',' ').replace('\r',' ')

@dataclass(frozen=True)
class Record:
    id: str
    ko: str
    en: str
    identity: str
    eligible: bool
    location: str
    row: int
    @property
    def show_location(self): return location_allowed(self.ko,self.en,self.eligible)
    @property
    def name(self): return self.ko or self.en
    @property
    def names(self):
        return tuple(dict.fromkeys(n for n in (self.ko,self.en,self.identity,*GROUPS.get(self.identity,())) if n and not n.isdecimal()))

def from_values(values):
    result=[]
    for row, vals in enumerate(values,6):
        loc,en,ko,spec,date,note=(cell(x) for x in vals)
        if not (ko or en): continue
        # Both meaningful names must agree or be explicitly recognized. Numeric placeholder is not an identity.
        keys=[norm(x) for x in (ko,en) if x and not x.isdecimal()]
        identities={ALIASES[k] for k in keys if k in ALIASES}
        eligible=bool(keys) and len(identities)==1 and all(k in ALIASES for k in keys)
        identity=next(iter(identities)) if eligible else (ko or en)
        result.append(Record(f'R{row:04d}',ko,en,identity,eligible,loc if location_allowed(ko,en,eligible) else '',row))
    return result

def excel_records(path):
    from openpyxl import load_workbook
    wb=load_workbook(path,read_only=True,data_only=True)
    try:
        s=wb['전체 목록']
        if tuple(next(s.iter_rows(min_row=5,max_row=5,min_col=2,max_col=7,values_only=True)))!=HEADER: raise ValueError('엑셀 제목 행이 일치하지 않습니다.')
        return from_values(s.iter_rows(min_row=6,min_col=2,max_col=7,values_only=True))
    finally: wb.close()

def markdown(rows):
    out=['# 과학실 재고 지식 문서', '', f'원본: 화학물질 재고 목록.xlsx / 전체 목록 / 총 {len(rows)}건. 각 행은 등록 기록이며 실제 잔량은 미확인.', '일반 추천 여부와 위치 공개 범위는 별도 정책으로 관리. 위치 조회 전용 기록은 추천 후보가 아님. 제한 기록 위치는 제외.', '', '| ID | 국문명 | 영문명 | 검색용 대표명 | 구분 | 위치 | 원본 행 |','|---|---|---|---|---|---|---|']
    for r in rows:
        out.append('| '+' | '.join([r.id,r.ko,r.en,r.identity,'일반 후보' if r.eligible else '제한/미분류',location_label(r),str(r.row)])+' |')
    return '\n'.join(out)+'\n'

def parse_md(text):
    rows=[]; seen=set()
    for line in text.splitlines():
        if not re.match(r'^\| R\d{4,} \|',line): continue
        parts=[x.strip() for x in line.strip('|').split('|')]
        if len(parts)!=7: raise ValueError('MD 레코드 형식 오류')
        ident,ko,en,identity,flag,loc,row=parts
        if ident in seen or ident!=f'R{int(row):04d}' or flag not in ('일반 후보','제한/미분류') or not (ko or en): raise ValueError('MD ID/상태 오류')
        seen.add(ident)
        # Revalidate identity against the policy rather than trusting an edited MD flag.
        keys=[norm(x) for x in (ko,en) if x and not x.isdecimal()]
        eligible=flag=='일반 후보' and bool(keys) and all(ALIASES.get(k)==identity for k in keys)
        rows.append(Record(ident,ko,en,identity,eligible,loc if location_allowed(ko,en,eligible) and loc not in ('비공개/미기록','위치 미기록','교사 확인 필요') else '',int(row)))
    if not rows: raise ValueError('MD에 등록 기록이 없습니다.')
    expected=re.search(r'총 (\d+)건',text)
    if not expected or int(expected.group(1))!=len(rows): raise ValueError('MD 레코드 수 불일치')
    return rows

def load(path=MD): return parse_md(Path(path).read_text(encoding='utf-8'))

def digest(text): return hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]

def model_evidence(rows):
    # Every row is accounted for, but restricted identities and all locations
    # remain local. Compact ID list reduces input tokens.
    eligible=[r for r in rows if r.eligible]
    restricted=[r.id for r in rows if not r.eligible]
    lines=['# 재고 MD 근거 (학생용 API 문맥)',f'원본 기록: {len(rows)}건 / 일반 후보 {len(eligible)}건 / 제한·미분류 {len(restricted)}건.',
           '제한·미분류 ID (실험 후보 아님): '+', '.join(restricted),
           '| ID | 국문명 | 영문명 | 대표명 | 구분 |','|---|---|---|---|---|']
    for r in eligible:
        lines.append('| '+' | '.join([r.id,r.ko,r.en,r.identity,'일반 후보'])+' |')
    return '\n'.join(lines)

def search(rows,q):
    k=norm(q)
    return [r for r in rows if not k or any(k in norm(n) for n in r.names)]

def question_matches(rows,q):
    qn=norm(q); matched=[]
    for r in rows:
        names=list(r.names)
        # Generic names without an oxidation-state suffix are search aliases
        # for restricted records only; never merge chemical identities.
        if not r.eligible:
            names.extend(re.sub(r'\s*\([IVX]+\)\s*','',n,flags=re.I) for n in r.names)
        for name in names:
            k=norm(name)
            if len(k)>=3 and k in qn: matched.append((r,k))
    # Keep specific names, but not substring hits inside a longer chemical name.
    return list(dict.fromkeys(r for r,k in matched if not any(k!=other and k in other for _,other in matched)))

def location_label(r):
    if not r.show_location: return '교사 확인 필요'
    return r.location or '위치 미기록'

def inventory_display(r):
    return {'국문명':r.ko,'영문명':r.en,
            '구분':'일반 후보' if r.eligible else ('위치 조회 전용' if r.show_location else '교사 확인 필요'),
            '위치':location_label(r),'근거':r.id if r.show_location else '등록 기록'}

def trace_locations(trace, rows):
    # Only locally resolved, authorized records; no model-generated location.
    if not isinstance(trace, dict): return []
    ids=dict.fromkeys(i for field in ('location_ids','accepted_ids','matched_requirement_ids') for i in trace.get(field,[]) if isinstance(i,str))
    byid={r.id:r for r in rows if r.show_location}
    return [inventory_display(byid[i]) for i in ids if i in byid]

def card_locations(trace, rows):
    # The native Streamlit table resolves accepted IDs to local records; no
    # location values are embedded in the external-CDN OpenUI iframe.
    accepted=set(trace.get('accepted_ids',[]))
    byid={r.id:r for r in rows if r.eligible}
    ids=dict.fromkeys(m.get('id') for c in trace.get('cards',[]) for m in c.get('materials',[]) if isinstance(m,dict) and isinstance(m.get('id'),str))
    return [inventory_display(byid[i]) for i in ids if i in accepted and i in byid]

def source(r):
    name=r.name.replace('`','')
    loc=r.location or '위치 미기록'
    if not r.show_location: return f'- {name} — 등록 기록 있음 (위치 비공개, 교사 확인 필요)'
    if not r.eligible: return f'- **{name}** — 위치: {loc} · [{r.id}, 엑셀 {r.row}행] (위치 조회 전용, 실험 추천 제외)'
    return f'- **{name}** — 위치: {loc} · [{r.id}, 엑셀 {r.row}행]'

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('xlsx');p.add_argument('--out',default=str(MD)); a=p.parse_args()
    data=excel_records(a.xlsx); dst=Path(a.out); dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(markdown(data),encoding='utf-8')
    print(f'{len(data)} records -> {dst}')
