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
        result.append(Record(f'R{row:04d}',ko,en,identity,eligible,loc if eligible else '',row))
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
    out=['# 과학실 재고 지식 문서', '', f'원본: 화학물질 재고 목록.xlsx / 전체 목록 / 총 {len(rows)}건. 각 행은 등록 기록이며 실제 잔량은 미확인.', '위험·미분류 시약의 상세 정보는 비공개 처리. 일반 후보도 실제 사용 조건 확인 필요.', '', '| ID | 국문명 | 영문명 | 검색용 대표명 | 구분 | 위치 | 원본 행 |','|---|---|---|---|---|---|---|']
    for r in rows:
        out.append('| '+' | '.join([r.id,r.ko,r.en,r.identity,'일반 후보' if r.eligible else '제한/미분류',r.location or '비공개/미기록',str(r.row)])+' |')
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
        rows.append(Record(ident,ko,en,identity,eligible,loc if eligible and loc!='비공개/미기록' else '',int(row)))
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

def source(r):
    name=r.name.replace('`','')
    loc=r.location or '위치 미기록'
    if not r.eligible: return f'- {name} — 등록 기록 있음 (상세 정보 비공개)'
    return f'- **{name}** — 위치: {loc} · [{r.id}, 엑셀 {r.row}행]'

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('xlsx');p.add_argument('--out',default=str(MD)); a=p.parse_args()
    data=excel_records(a.xlsx); dst=Path(a.out); dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(markdown(data),encoding='utf-8')
    print(f'{len(data)} records -> {dst}')
