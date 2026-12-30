"""Kinsus public issuer image-only consolidated income statements.

Exact public source identity, physical page, native TOC, independently rendered
OCR resolution and numeric row agreement. No report values are used to produce
excerpts. OCR errors never become assertions; genuine original EPS notes remain
separately attached. This module does not contact a model or a network.
"""
from collections import Counter
from functools import lru_cache
import re
from .kinsus_scanned_context import _assets,_ocr_pix,sha,require

# Public original issuer PDFs only. Physical page and money-column count.
SOURCES={
'kinsus-3189-official-2024fy': ('b79c21a97582d9c7aeae56ac8a3196548114ac083cc08525d1cfca50db7dc431',11,2),
'kinsus-3189-official-2024q1': ('58647fd1e78a07238bb1040e44687537497f8d2d5bb4f2e23060a03eaa1fbb9c',7,2),
'kinsus-3189-official-2024q2': ('d05421367aa3fa9e8a3c8d8648d2b37e6ed6d3714370db019bc9227ea48e5d59',7,4),
'kinsus-3189-official-2024q3': ('a094be85f401980343a78784396640a0e2c04f281d5169dd06974ba794f077db',7,4),
'kinsus-3189-official-2025fy': ('17052635b1460d283adf9978e5f703c187355e0c1143439e1a741691bd6a4a35',10,2),
'kinsus-3189-official-2025q1': ('ef9208b4ac690c1779b469fbf92a4dcf1c91873f29a6e7804672a8aeffbbae9e',7,2),
'kinsus-3189-official-2025q2': ('982711ccd369d7a7958c6cac2a75d0c3a100fab95976897287fecc3212ae920b',7,4),
'kinsus-3189-official-2025q3': ('8a8e4d7a0d1bf2d94f945d0b4477fdf80366bba02fdb13b64f086c23ac90360a',7,4),
'kinsus-3189-official-2026q1': ('e4148dc384acf221c38e2835559dffbcfe011e3b6383eff45842ead3d55bb57f',7,2),
'kinsus-3189-official-2026q2': ('0c80388061bc3a127ce8e3a0f86bbb14e450092e3ccd79a792e7da5dad0fa0da',7,4),
'kinsus-3189-official-2026q3': ('9f7e4bd8f13791388bfc2b998ddd4a4634288d3f7681b6fa14901087a40181ec',7,4),
}
ROWS={'4000':'Revenue','5900':'Gross profit','6900':'Operating income/loss','7900':'Profit/loss before tax','7950':'Income tax expense/benefit','8200':'Consolidated net income/loss','8610':'Parent-attributable net income/loss','8620':'Non-controlling net income/loss','NONOP':'Total non-operating income and expense'}
REQUIRED=('4000','5900','6900','7900','8200','8610','8620')
NUM=re.compile(r'\(?\d{1,3}(?:[,.]\d{3})+\)?')

def period_columns(sid):
    suffix=sid.rsplit('-',1)[1]; year=int(suffix[:4]); kind=suffix[4:].upper()
    if kind=='FY' or kind=='Q1':return [f'{year}{kind}',f'{year-1}{kind}']
    cumulative='YTDQ2' if kind=='Q2' else 'YTDQ3'
    return [f'{year}{kind}',f'{year-1}{kind}',f'{year}{cumulative}',f'{year-1}{cumulative}']

def _amounts(line):
    return tuple(int(n.replace(',','').replace('.','').replace('(','-').replace(')','')) for n in NUM.findall(line))

def agree_rows(sid,reads):
    """Require two distinct independent raster scales for the same numeric row."""
    require(sid in SOURCES,'KINSUS_INCOME_IDENTITY'); n=SOURCES[sid][2]
    require(all(type(dpi) is int for dpi in reads) and set(reads) in ({300,400},{300,400,500}),'KINSUS_INCOME_DPI_COVERAGE')
    require(all(isinstance(x[1],str) and re.fullmatch(r'[0-9a-f]{64}',x[1]) for x in reads.values()) and len({x[1] for x in reads.values()})==len(reads),'KINSUS_INCOME_INDEPENDENT_IMAGES')
    agreed={}
    for code,label in ROWS.items():
        sightings=[]
        for dpi,(lines,img) in reads.items():
            matching=[l for l in lines if ('營業外收入及支出合計' in l.replace(' ',''))] if code=='NONOP' else [l for l in lines if re.match(r'^'+code+r'\b',l)]
            if len(matching)==1 and len(amounts:=_amounts(matching[0]))==n:
                sightings.append((dpi,amounts,matching[0],img))
        common=[v for v,count in Counter(x[1] for x in sightings).items() if count>=2]
        require(len(common)<=1,'KINSUS_INCOME_OCR_AMBIGUOUS')
        if common:
            chosen=common[0]; proof=[x for x in sightings if x[1]==chosen]
            agreed[code]={'label':label,'amounts':chosen,'observations':proof}
    require(all(code in agreed for code in REQUIRED),'KINSUS_INCOME_OCR_REQUIRED_ROW')
    a=lambda code:agreed[code]['amounts']
    require(all(parent+nci==net for parent,nci,net in zip(a('8610'),a('8620'),a('8200'))),'KINSUS_INCOME_PARENT_BRIDGE_AMOUNT')
    for code,left,right in (('NONOP','7900','6900'),('7950','8200','7900')):
        derived=tuple(l-r for l,r in zip(a(left),a(right)))
        if code in agreed:
            require(agreed[code]['amounts']==derived,'KINSUS_INCOME_STATUTORY_BRIDGE_AMOUNT')
        else:
            # Only derived when both referenced original statutory rows have
            # independent dual-resolution agreement. Never reclassify or guess.
            agreed[code]={'label':ROWS[code],'amounts':derived,'observations':[],'derivedFrom':f'{left}-{right}'}
    return agreed

@lru_cache(maxsize=12)
def _extract(sid,raw,tessdata):
    import pymupdf
    digest,pno,n=SOURCES[sid];require(sha(raw)==digest,'KINSUS_INCOME_RAW_HASH')
    with pymupdf.open(stream=raw,filetype='pdf') as doc:
        require(len(doc)>=pno and not doc[pno-1].get_text().strip(),'KINSUS_INCOME_PAGE_TYPE')
        cover=doc[0].get_text();toc=doc[1].get_text()
        require('景碩科技股份有限公司及子公司' in cover and re.search(r'合併綜合損益表\s*'+str(pno)+r'\b',toc),'KINSUS_INCOME_TOC')
        reads={dpi:_ocr_pix(doc[pno-1].get_pixmap(dpi=dpi,alpha=False),dpi,tessdata) for dpi in (300,400,500)}
    return agree_rows(sid,reads)

def scanned_income_statement(sid,raw,tessdata=None):
    require(sid in SOURCES,'KINSUS_INCOME_IDENTITY'); digest,pno,_=SOURCES[sid]
    require(sha(raw)==digest,'KINSUS_INCOME_RAW_HASH')
    rows=_extract(sid,raw,_assets(tessdata)); cols=period_columns(sid)
    # Numeric normalization (grouping marks/parentheses) is separate from native
    # OCR lines. Labels denote statutory line IDs, not a reinterpretation.
    # Actuals.netIncome is parent-attributable, not statutory line 8200.
    parts=[f'[Page {pno}] Original scanned consolidated income statement; TWD thousands. Columns: '+','.join(cols)+'. Dual-DPI OCR normalized values by statutory row code (not native text). Statutory 7950 is the signed tax adjustment to pretax profit; canonical incomeTax is the opposite sign (positive tax expense, negative tax benefit), so 7900 - canonical incomeTax = 8200. All other monetary rows retain the original signed amounts.']
    for code,record in rows.items():
        parts.append(code+' '+record['label']+': '+','.join(str(x) for x in record['amounts'])+((' (derived from dual-DPI statutory rows '+record['derivedFrom']+')') if 'derivedFrom' in record else ''))
    return '\n'.join(parts),pno,{period:{code:row['amounts'][i] for code,row in rows.items()} for i,period in enumerate(cols)}
def check_financial_projection(package,statements):
    """Check every actual/bridge period against its own cited official column.

    This is a source-coverage and accounting-basis preflight, not an independent
    review or a signature. User tolerance is inclusive one percent for a
    like-for-like monetary value; zero and sign contradictions fail closed.
    """
    from decimal import Decimal
    require(package['company']['slug']=='kinsus-3189' and str(package['company']['ticker'])=='3189','KINSUS_INCOME_ISSUER')
    sources={s['id']:s for s in package['sources']}
    require(set(statements)==set(SOURCES) and all(set(statements[sid])==set(period_columns(sid))==set(sources[sid]['coveredPeriods']) for sid in statements),'KINSUS_INCOME_SOURCE_PERIODS')
    mapping_actual={'revenue':'4000','grossProfit':'5900','operatingIncome':'6900','netIncome':'8610'}
    mapping_eq={'revenue':'4000','operatingIncome':'6900','nonOperatingNet':'NONOP','pretaxIncome':'7900','incomeTax':'7950','netIncomeAttributable':'8610'}
    checks=[]
    for kind,rows,fields in (('actual',package['actuals'],mapping_actual),('bridge',package['earningsQuality']['periods'],mapping_eq)):
        for row in rows:
            period=row['period'];require(row['currency']=='TWD' and row['scale']=='million','KINSUS_INCOME_UNITS'); matched=[sid for sid in row['sourceIds'] if period in statements.get(sid,{})]
            require(bool(matched),'KINSUS_INCOME_PERIOD_UNBOUND')
            for sid in matched:
                vals=statements[sid][period]
                for field,code in fields.items():
                    original=Decimal(vals[code])*(-1 if field=='incomeTax' else 1);reported=Decimal(str(row[field]))*1000
                    require(reported.is_finite() and (reported==original or (reported*original>0 and abs(reported-original)/abs(original)<=Decimal('0.01'))),'KINSUS_INCOME_ACTUAL_AMOUNT_MISMATCH')
                    checks.append({'kind':kind,'period':period,'sourceId':sid,'field':field,'statutoryRow':code,'originalTwdThousands':str(original),'reportedTwdThousands':str(reported),'exact':reported==original})
    return checks
