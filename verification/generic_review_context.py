"""Bound the public review context to original cited issuer pages; no broker text transmitted."""
import json,re,hashlib
from html.parser import HTMLParser
from datetime import date
from .locators import load_source_locators
from .gemini_review import GeminiReviewError
from .hashing import sha256_text
from .broker_study import recompute_study



# Exact issuer announcements: only the two verified 5536 quarterly EPS releases.
_ACTER_QUARTER_NEWS={
    'acter-5536-acter-2024q4-news':('2024Q4','https://www.acter.com.tw/news/ojz','2628edb8aa5d00ab11d53fb9e0b69b5ced0104790c9d85300df44c1501939f7a',6.0),
    'acter-5536-acter-2025q4-news':('2025Q4','https://www.acter.com.tw/news/D8Y','bc2d55dd47724f470bdb538cd28735432a81992d34b83689f877d8d58363288a',8.07),
}


def _acter_quarter_news_excerpt(pkg, sid, source, raw, digest, path):
    period,url,pinned_hash,eps=_ACTER_QUARTER_NEWS[sid]
    if (pkg['company']['slug']!='acter-5536' or pkg['company']['ticker']!='5536'
        or source.get('url')!=url or source.get('coveredPeriods')!=[period]
        or digest!=pinned_hash or hashlib.sha256(path.read_bytes()).hexdigest()!=pinned_hash):
        raise ValueError('Acter issuer announcement identity mismatch')
    rows=[a for a in pkg['actuals'] if a.get('period')==period]
    if len(rows)!=1 or rows[0].get('eps')!=eps or sid not in rows[0].get('sourceIds',[]):
        raise ValueError('Acter issuer EPS claim mismatch')
    lines=[l.strip() for l in raw.splitlines() if f'{period[:4]}年第四季合併營收' in l and '股票代碼：5536' in l]
    if len(lines)!=1 or not re.search(r'每股稅後盈餘\(EPS\)達'+re.escape(format(eps,'g'))+r'元',lines[0]):
        raise ValueError('Acter issuer EPS disclosure missing')
    return 'Original issuer earnings release (quarterly EPS; amounts rounded in announcement):\n'+lines[0]



def _acter_q4_income_statement_evidence(row, bridge, by_id):
    """Exact FY minus 9M bridge: each PDF page belongs to its own source."""
    period=row['period']
    if period not in ('2024Q4','2025Q4'):
        raise ValueError('Unsupported Acter Q4 period')
    year=int(period[:4]); annual_id=f'acter-5536-acter-{year}fy'; ytd_id='acter-5536-acter-2025q3'
    # Each ID-page reference is explicit in the canonical method. Do not assign
    # the first page found in a multi-source claim to every source.
    if not {annual_id,ytd_id}.issubset(set(row['sourceIds'])) or not {annual_id,ytd_id}.issubset(set(bridge['sourceIds'])):
        raise ValueError('Missing Acter FY or 9M bridge source')
    method=bridge['method']; result={}; totals=[]
    for sid,n,col in ((annual_id,8,0),(ytd_id,6,3 if year==2024 else 2)):
        refs=re.findall(re.escape(sid)+r'\s+PDF p\.\s*(\d+)',method)
        if refs!=[str(n)]:
            raise ValueError('Acter Q4 source-page reference mismatch')
        e=by_id[sid];parts=re.split(r'(?m)^\[Page ([0-9]+)\]\n',e['excerpt'])
        pages=dict(zip(map(int,parts[1::2]),parts[2::2]));page=pages[n].strip()
        lines=page.splitlines()
        if not any('合併綜合損益表' in l.replace(' ','') for l in lines[:8]):
            raise ValueError('Acter Q4 page is not consolidated income statement')
        # Revenue row is immediately before the first cost caption. Its amount
        # and percentage columns are in the original physical column order.
        at=next(i for i,l in enumerate(lines) if re.fullmatch(r'營業成本\s*',l))
        vals=lines[at-1].replace('$','').split()
        width=4 if sid==annual_id else 8
        if len(vals)!=width or not all(re.fullmatch(r'\d[\d,]*',v) for v in vals):
            raise ValueError('Acter Q4 revenue column mismatch')
        totals.append(int(vals[col*2].replace(',','')))
        excerpt=f'Original cited PDF income statement page (physical):\n[Page {n}]\n'+page
        result[sid]={**e,'excerpt':excerpt,'citedPdfPages':[n],'citedExcerptSha256':sha256_text(excerpt),'coverage':'quarter_reconciliation_original_income_statement_page'}
    if totals[0]-totals[1]!=round(row['revenue']*1000):
        raise ValueError('Acter Q4 FY-minus-9M revenue does not reconcile')
    return result



def _acter_statement_proof(e, income_page, eps_page, column, year, ytd, eq, gross):
    """Bind exact selected annual/9M source cells to the canonical financial row."""
    parts=re.split(r'(?m)^\[Page ([0-9]+)\]\n',e['excerpt']);pages=dict(zip(map(int,parts[1::2]),parts[2::2]))
    ls=pages[income_page].strip().splitlines();n=4 if ytd else 2;roc=year-1911
    def require(ok):
        if not ok:raise ValueError('Acter statement period or original cell mismatch')
    require('合併綜合損益表' in ls[:8] and any('新台幣千元' in l for l in ls[:8]))
    header=ls[4].split()
    require(len(header)==n and header[column]==(f'{roc}年1月至9月' if ytd else f'{roc}年度'))
    def first(prefix):
        return next(i for i,l in enumerate(ls) if l.startswith(prefix))
    def number(token):
        return int(token.replace(',','').replace('(','-').replace(')',''))
    def cell(line):
        vals=line.replace('$','').split()[-2*n:];require(len(vals)==2*n)
        return number(vals[column*2])
    indices={'revenue':first('營業成本')-1,'grossProfit':first('營業毛利'),'operatingIncome':first('營業淨利'),'nonOperatingNet':first('稅前淨利')-1,'pretaxIncome':first('稅前淨利'),'incomeTax':first('7950'),'netIncome':first('本期淨利 '),'netIncomeAttributable':first('8610'),'noncontrollingIncome':first('8620')}
    values={k:cell(ls[i]) for k,i in indices.items()}
    for k in ('revenue','operatingIncome','nonOperatingNet','pretaxIncome','incomeTax','netIncomeAttributable'):
        require(values[k]==round(eq[k]*1000))
    require(values['grossProfit']==gross and values['operatingIncome']+values['nonOperatingNet']==values['pretaxIncome'] and values['pretaxIncome']-values['incomeTax']==values['netIncome'] and values['netIncomeAttributable']+values['noncontrollingIncome']==values['netIncome'])
    ep=pages[eps_page];basic=ep.split('基本每股盈餘：',1)[1].split('稀釋每股盈餘：',1)[0].strip();bl=basic.splitlines()
    eps_headers=bl[0].split() if not ytd else [' '.join(bl[i:i+2]) for i in range(0,8,2)]
    require(len(eps_headers)==n and eps_headers[column]==(f'{roc}年 1月至9月' if ytd else f'{roc}年度'))
    income_line=next(l for l in bl if l.startswith('淨利 $') or l.startswith('歸屬於本公司普通股權益持有人之本期淨利 '))
    share_line=next(l for l in bl if l.startswith('普通股加權平均流通在外股數(基本)'))
    eps_line=next(l for l in bl if l.startswith('基本每股盈餘(元)'))
    numerator=number(income_line.split()[-n:][column]);shares=number(share_line.split()[-n:][column]);eps=float(eps_line.split()[-n:][column])
    require(numerator==values['netIncomeAttributable'] and shares==round(eq['weightedAverageShares']*1000) and eps==eq['reportedEps'])
    values.update(weightedShares=shares,reportedEps=eps)
    out='Original cited consolidated income statement relevant rows only (physical):\n'+f'[Page {income_page}]\n'+'\n'.join(ls[:6])+'\n[Other rows omitted]\n'+'\n'.join(ls[i] for i in sorted(set(indices.values())|{first('9750')}))+'\n\n'+f'[Page {eps_page}]\nOriginal basic EPS note (physical):\n基本每股盈餘：\n'+basic
    return out,values


def _acter_eq_proof(e, equity, row, actual, year):
    ep=51 if year==2024 else 50
    income,values=_acter_statement_proof(e,8,ep,0,year,False,row,round(actual['grossProfit']*1000))
    out=equity['excerpt']+'\n\n'+income
    return {**e,'excerpt':out,'citedPdfPages':[7,8,ep],'citedExcerptSha256':sha256_text(out),'coverage':'annual_income_eps_and_year_end_equity'},values




def _kinsus_exact_namespace(by_id,claims=None):
    # Release prefixes globally shared source/claim IDs; never accept mixed or
    # ambiguous aliases. Existing canonical identities remain unchanged.
    sources=('official-month-history-twse-2026-09','official-monthly-twse')
    claim_names=('official-monthly-2026-11','official-monthly-2026-09','bridge-2026ytdq3')
    pairs=[(by_id,s) for s in sources]
    if claims is not None:pairs.extend((claims,c) for c in claim_names)
    candidates=[]
    for prefix in ('','kinsus-3189-'):
        if all(prefix+name in registry and (('kinsus-3189-' if not prefix else '')+name) not in registry for registry,name in pairs):
            candidates.append(tuple(prefix+name for _,name in pairs))
    assert len(candidates)==1
    return candidates[0]


def _kinsus_monthly_comparison(p,claims,by_id,srcs,kinsus_statements,kinsus_period_values):
    """Bind the two true original 2026 nine-month revenue comparisons, not November.

    All values are from authenticated selected official evidence. Scope-specific
    claim/period checks are not a general mandate that two accounting bases agree.
    """
    from .kinsus_scanned_income import SOURCES
    september,current,nov_claim,sep_claim,bridge_claim=_kinsus_exact_namespace(by_id,claims)
    quarter='kinsus-3189-official-2026q3'
    mc=claims[nov_claim]; sc=claims[sep_claim]; q=kinsus_statements[quarter]; m=by_id[september]
    assert set(mc['sourceIds'])=={current,quarter,september} and mc['inputClaimIds']==[sc['id'],bridge_claim]
    bc=claims[bridge_claim]; assert bc['sourceIds']==[quarter]
    assert sc['sourceIds']==[september] and srcs[september]['coveredPeriods']==['2026-09']
    assert m['excerpt'].startswith('Official MOPS 2026-09 original issuer row, TWD thousands:\n')
    r=json.loads(m['excerpt'].split('\n',1)[1]); assert r['公司代號']=='3189'
    cumulative=int(r['公告累計'].replace(',','')); financial=kinsus_period_values[quarter]['2026YTDQ3']['4000']
    assert q['fileSha256']==SOURCES[quarter][0] and q['citedPdfPages']==[7]
    assert cumulative==financial and f'{financial:,}' in bc['text'] and f'{cumulative:,}' in sc['text'] and mc['text'].count(f'{cumulative:,}')==2
    assert p['dashboard']['estimateNote'].count(f'{cumulative:,}')==2 and '0.000%' in mc['text'] and '0.000%' in p['dashboard']['estimateNote']
    assert m['fileSha256'] and m['citedExcerptSha256']==sha256_text(m['excerpt']) and q['citedExcerptSha256']==sha256_text(q['excerpt'])
    assert all(e.get('available') is True and e.get('restricted') is False and e.get('evidenceClass')=='official' for e in (m,q,by_id[current]))
    assert f'4000 Revenue:' in q['excerpt'] and str(financial) in q['excerpt']
    return {'claimId':mc['id'],'sources':{quarter:q,september:m,current:by_id[current]},'required':[quarter,september]}


def _kinsus_headline_dependency_union(p,by_id,srcs,comparison):
    """For a headline without sourceIds, preserve every independently implied source, not just comparison evidence."""
    from .kinsus_scanned_income import SOURCES
    from decimal import Decimal, ROUND_HALF_UP
    sep,current=_kinsus_exact_namespace(by_id)
    quarter='kinsus-3189-official-2026q3'; prior='kinsus-3189-official-2025q3'
    result=dict(comparison['sources']);assert set(result)=={current,quarter,sep}
    def check(e,sid):
        assert e['id']==sid and e['available'] is True and e['restricted'] is False and e['evidenceClass']=='official' and e['fileSha256'] and e['citedExcerptSha256']==sha256_text(e['excerpt'])
    def extract(e,n):
        parts=re.split(r'(?m)^\[Page ([0-9]+)\]\n',e['excerpt']); pages=dict(zip(map(int,parts[1::2]),parts[2::2])); assert n in e['citedPdfPages'] and n in pages and pages[n].strip();return pages[n].strip()
    def token(v):return f'{v:,}'
    for sid in (current,quarter,prior,sep):check(by_id[sid],sid)
    nov=by_id[current];assert srcs[current]['coveredPeriods']==['2026-11'] and nov['excerpt'].startswith('Official exchange issuer row:\n');raw=json.loads(nov['excerpt'].split('\n',1)[1]);assert raw['公司代號']=='3189' and raw['資料年月']=='11511'
    m=p['dashboard']['monthlyRevenue'];assert m['focusYear']==2026 and m['cumulativeThroughMonth']==11 and int(raw['累計營業收入-當月累計營收'])==m['reportedCumulative'];assert Decimal(raw['累計營業收入-前期比較增減(%)']).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)==Decimal(str(m['reportedCumulativeYoy']))
    main=by_id[quarter];older=by_id[prior]; assert main['fileSha256']==SOURCES[quarter][0] and older['fileSha256']==SOURCES[prior][0]
    eps_pages={}; actuals={a['period']:a for a in p['actuals']}
    for period,sid,n in (('2025Q3',prior,54),('2026Q3',quarter,53)):
        a=actuals[period];c=a['epsCalculation'];assert c['basis']=='basic' and c['numerator']['sourceId']==c['denominator']['sourceId']==sid and sid in a['sourceIds'];assert all(f'PDF p.{n}; {period};' in c[k]['location'] for k in ('numerator','denominator'))
        pg=extract(by_id[sid],n); numerator=c['numerator']['value'];shares=c['denominator']['value'];eps=Decimal(str(a['eps']));basic=pg.split('(1)基本每股盈餘',1)[1].split('(2)稀釋每股盈餘',1)[0].strip().splitlines();roc=int(period[:4])-1911;assert basic[0]==f'{roc}.07.01~' and basic[1].startswith(f'{roc}.09.30 ')
        ni=basic.index('利(仟元)');si=basic.index('股數(仟股)');ei=next(i for i,line in enumerate(basic) if line.startswith('基本每股盈餘(元) '));to_int=lambda v:int(v.replace('$','').replace(',','').replace('(','-').replace(')',''));assert len(basic[ni+1].split())==len(basic[si+1].split())==4 and len(basic[ei].split())==5
        assert to_int(basic[ni+1].split()[0])==numerator and to_int(basic[si+1].split()[0])==shares and Decimal(basic[ei].split()[1].replace('$',''))==eps and (Decimal(numerator)/Decimal(shares)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)==eps
        eps_pages[sid]=(n,pg)
    sg=extract(main,78); segments=[x for x in p['segments'] if x['period']=='2026Q3'];assert len(segments)==2 and all(quarter in x['sourceIds'] and not x['isEstimate'] and x['scale']=='million' for x in segments);total=sum(round(x['revenue']*1000) for x in segments);assert total==round(actuals['2026Q3']['revenue']*1000) and token(total) in sg
    lines=sg.splitlines();at=lines.index('115.07.01~115.09.30');assert lines[at-1]=='載板部門 光學部門 調整及銷除 合併';cells=lines[at+1].split();assert cells[0]=='來自外部客戶收入' and len(cells)==5 and cells[3]=='$-' and to_int(cells[4])==total
    for x in segments:
        amt=round(x['revenue']*1000);col={'載板部門':1,'光學部門':2}[x['segment']];assert to_int(cells[col])==amt and round(amt/total*100,4)==x['share']
    q=result[quarter];extra='\n\n[Page 53]\n'+eps_pages[quarter][1]+'\n\n[Page 78]\n'+sg;out=q['excerpt']+extra;result[quarter]={**q,'excerpt':out,'citedPdfPages':sorted(set(q['citedPdfPages'])|{53,78}),'citedExcerptSha256':sha256_text(out),'coverage':'headline_scanned_statement_eps_segment_union'}
    out='[Page 54]\n'+eps_pages[prior][1];result[prior]={**older,'excerpt':out,'citedPdfPages':[54],'citedExcerptSha256':sha256_text(out),'coverage':'headline_prior_basic_eps_note'}
    result[current]=nov
    return result

def prepare_generic_citations(context,root,*,epc_broker_root=None):
    p=context['package'];slug=p['company']['slug'];srcs={s['id']:s for s in p['sources']}
    def fail():return GeminiReviewError('Source-bound generic public evidence missing or changed',code='PUBLIC_PAGE_EVIDENCE_INVALID')
    def compact(text):return '\n'.join(re.sub(r'[ \t]+',' ',x).strip() for x in text.splitlines() if x.strip())
    evidence=context['sourceEvidence'];selected=[];kinsus_statements={};kinsus_period_values={}
    if len(evidence)!=len(srcs) or {e['id'] for e in evidence}!=set(srcs):raise fail()
    epc_v11=p.get("schemaVersion")=="1.1.0"
    try:
        if epc_v11 and slug=="lk-6139" and not p.get("dashboard",{}).get("brokerStudy"):
            from .lk_broker_scope import verify
            verify(p,epc_broker_root or root)
        else:recompute_study((epc_broker_root or root) if epc_v11 else root,p)
    except (OSError,KeyError,ValueError,TypeError,ArithmeticError,ImportError,AssertionError):raise fail() from None
    locators,_,locator_error=load_source_locators(root,slug,set(srcs))
    if locator_error:raise fail()
    epc_market={};epc_author={};epc_pipeline={};epc_registry={}
    if epc_v11:
        from .epc_market_scope import verify_market_rows
        from .epc_author_scope import build_author_claim_scope
        from .epc_pipeline_scope import verify_lk_pipeline_metrics
        from .epc_review_plan import sha,canonical
        epc_registry={sid:{"url":srcs[sid]["url"],"rawSha256":locators[sid]["sha256"],"path":locators[sid]["resolvedPath"]} for sid in srcs if sid in locators}
        try:
            epc_market={r["sourceId"]:r for r in verify_market_rows(p,epc_registry)["rows"]}
            epc_author=build_author_claim_scope(p,epc_registry)
            if slug=="lk-6139":epc_pipeline=verify_lk_pipeline_metrics(p,epc_registry)
        except (OSError,KeyError,ValueError,TypeError,ArithmeticError):raise fail() from None
    for e in evidence:
        sid=e['id'];raw=e.get('excerpt');digest=e.get('fileSha256')
        if e.get('restricted') is not False or e.get('available') is not True or e.get('evidenceClass')!='official' or not isinstance(raw,str) or not raw or sha256_text(raw)!=e.get('textSha256') or not isinstance(digest,str) or digest not in srcs[sid].get('notes',''):raise fail()
        historical=re.fullmatch(r'https://mopsov\.twse\.com\.tw/nas/t21/(sii|otc)/t21sc03_(\d{3})_(\d{1,2})_0\.html',srcs[sid].get('url',''))
        if historical:
            try:
                path=locators[sid]['resolvedPath']; actual=path.read_bytes(); assert hashlib.sha256(actual).hexdigest()==digest
                market,roc,m=historical.groups(); year=int(roc)+1911; month=int(m)
                assert srcs[sid]['coveredPeriods']==[f'{year}-{month:02d}']
                text=actual.decode('cp950',errors='strict'); market_label='上市' if market=='sii' else '上櫃'
                assert re.search(fr'{market_label}公司\s*{roc}年\s*0?{month}月份',text)
                # Collect direct table cells from the raw HTML independently of the acquisition parser.
                class Rows(HTMLParser):
                    def __init__(self):super().__init__(convert_charrefs=True);self.rows=[];self.row=None;self.cell=None
                    def handle_starttag(self,tag,attrs):
                        if tag=='tr': self.row=[]
                        elif tag=='td' and self.row is not None:self.cell=[]
                    def handle_data(self,v):
                        if self.cell is not None:self.cell.append(v)
                    def handle_endtag(self,tag):
                        if tag=='td' and self.cell is not None and self.row is not None:self.row.append(''.join(self.cell).strip());self.cell=None
                        elif tag=='tr' and self.row is not None:self.rows.append(self.row);self.row=None;self.cell=None
                parser=Rows();parser.feed(text);rows=[r for r in parser.rows if r and r[0]==p['company']['ticker']];assert len(rows)==1 and len(rows[0])==11
                row=rows[0]; report_row=next(r for r in p['monthlyRevenue'] if r['year']==year and r['month']==month); assert int(row[2].replace(',',''))==report_row['revenue'] and sid in report_row['sourceIds']
                excerpt=f'Official MOPS {year}-{month:02d} original issuer row, TWD thousands:\n'+json.dumps(dict(zip(['公司代號','公司名稱','當月營收','上月營收','去年當月營收','月增率','年增率','公告累計','去年累計','累計年增率','備註'],row)),ensure_ascii=False);pages=[]
            except (OSError,ValueError,KeyError,TypeError,UnicodeError,AssertionError,StopIteration):raise fail() from None
        elif epc_v11 and slug=="lk-6139" and sid=="lk-6139-issuer-monthly-2025-reconciliation":
            from .epc_market_scope import verify_lk_issuer_monthly_2025
            try:proof=verify_lk_issuer_monthly_2025(p,epc_registry);excerpt="Issuer original 2025 monthly consolidated revenue table and derived sums:\n"+json.dumps(proof,ensure_ascii=False);pages=[]
            except (OSError,KeyError,ValueError,TypeError,StopIteration):raise fail() from None
        elif epc_v11 and slug=="lk-6139" and sid=="lk-6139-fy2025-board-revenue-confirmation":
            from .epc_market_scope import verify_lk_board_revenue_2025
            try:proof=verify_lk_board_revenue_2025(p,epc_registry);excerpt="Issuer statutory FY2025 board approval; not a monthly revision:\n"+json.dumps(proof,ensure_ascii=False);pages=[]
            except (OSError,KeyError,ValueError,TypeError,StopIteration):raise fail() from None
        elif epc_v11 and sid in epc_market:
            excerpt='Official exchange dated issuer row (trade date, not publication):\n'+json.dumps(epc_market[sid]['row'],ensure_ascii=False);pages=[]
        elif epc_v11 and slug=="lk-6139" and sid=="lk-6139-month-2026-11-official-twse" and srcs[sid].get("url")=="https://openapi.twse.com.tw/v1/opendata/t187ap05_L":
            try:
                rows=[x for x in json.loads(raw) if str(x.get("公司代號"))=="6139"];assert len(rows)==1
                row=rows[0];assert str(row["資料年月"]).replace("/","")=="11511" and srcs[sid]["coveredPeriods"]==["2026-11"]
                actual=next(r for r in p["monthlyRevenue"] if r["year"]==2026 and r["month"]==11);assert sid in actual["sourceIds"] and int(str(row["營業收入-當月營收"]).replace(",",""))==actual["revenue"]
                excerpt="Official exchange issuer row, November 2026:\n"+json.dumps(row,ensure_ascii=False);pages=[]
            except (ValueError,KeyError,TypeError,AssertionError,StopIteration):raise fail() from None
        elif sid.endswith('official-monthly-twse') or sid.endswith('official-monthly-tpex'):
            try: rows=[x for x in json.loads(raw) if str(x.get('公司代號'))==p['company']['ticker']]
            except (ValueError,TypeError,AttributeError):raise fail() from None
            if len(rows)!=1:raise fail()
            excerpt='Official exchange issuer row:\n'+json.dumps(rows[0],ensure_ascii=False);pages=[]
        elif sid in _ACTER_QUARTER_NEWS:
            try: excerpt=_acter_quarter_news_excerpt(p,sid,srcs[sid],raw,digest,locators[sid]['resolvedPath']);pages=[]
            except (OSError,KeyError,TypeError,ValueError):raise fail() from None
        else:
            parts=re.split(r'(?m)^\[Page ([0-9]+)\]\n',raw);idx=list(map(int,parts[1::2]));by_page=dict(zip(idx,parts[2::2]));
            if not idx or idx!=list(range(1,len(idx)+1)):raise fail()
            cited={int(n) for c in p['claims'] if sid in c.get('sourceIds',[]) for n in re.findall(r'(?i)\bp\.\s*(\d+)',c.get('method',''))}
            # A multi-source claim may cite a page only in one filing; retain all cited pages that exist, never invent a page.
            pages=sorted(n for n in cited if n in by_page and by_page[n].strip());
            if not pages:raise fail()
            excerpt='Original cited PDF pages (physical):\n'+'\n\n'.join(f'[Page {n}]\n{compact(by_page[n])}' for n in pages)
        if slug=='kinsus-3189' and p['company']['ticker']=='3189':
            from .kinsus_scanned_income import SOURCES,scanned_income_statement
            if sid in SOURCES:
                try:
                    original=locators[sid]['resolvedPath'].read_bytes()
                    assert hashlib.sha256(original).hexdigest()==digest==SOURCES[sid][0]
                    addition,n,period_values=scanned_income_statement(sid,original);kinsus_period_values[sid]=period_values
                    assert n not in pages
                    excerpt+='\n\n'+addition;pages=sorted([*pages,n])
                    kinsus_statements[sid]={**e,'excerpt':addition,'citedPdfPages':[n],'citedExcerptSha256':sha256_text(addition),'coverage':'dual_dpi_scanned_income_statement'}
                except (OSError,ValueError,KeyError,TypeError,AssertionError,ImportError):raise fail() from None
        selected.append({**e,'excerpt':excerpt,'citedPdfPages':pages,'citedExcerptSha256':sha256_text(excerpt),'coverage':'cited_official_pages'})
    if slug=='kinsus-3189' and p['company']['ticker']=='3189':
        from .kinsus_scanned_income import check_financial_projection
        try:check_financial_projection(p,kinsus_period_values)
        except (KeyError,TypeError,ValueError,ArithmeticError):raise fail() from None
    # Scope quarter reconciliation to the exact cited income-statement page.
    # Full original cited pages remain in source/actual/claim review batches.
    isolated_checks={}; by_id={e['id']:e for e in selected}; claims={c['id']:c for c in p['claims']}
    lk_financial_scope={}
    if epc_v11 and slug=="lk-6139":
        from .epc_lk_financial_scope import financial_scopes
        lk_financial_scope=financial_scopes(p,{e["id"]:e for e in context["sourceEvidence"]},by_id)
    for check in context.get('deterministicChecks',{}).get('checks',[]):
        if check.get('category')!='quarterly_revenue_reconciliation':continue
        ptr=re.fullmatch(r'/actuals/(\d+)/revenue',check.get('jsonPointer',''))
        if not ptr:continue
        row=p['actuals'][int(ptr[1])]; proof={}
        if p.get("schemaVersion")=="1.1.0":
            from .epc_revenue_scope import quarter_scope
            try:
                from .epc_monthly_reference import warning_review_scope
                if check.get("status")=="WARN_CROSS_SOURCE_REFERENCE":scoped=warning_review_scope(p,row,check,by_id,epc_registry)
                elif lk_financial_scope:
                    from .epc_lk_financial_scope import reconciliation_scope
                    scoped=reconciliation_scope(p,row,check,by_id,lk_financial_scope)
                else:scoped=quarter_scope(p,row,check,by_id)
                if scoped is not None:
                    isolated_checks[check["id"]]=scoped
                    continue
            except (KeyError,TypeError,ValueError,ArithmeticError):raise fail() from None
        if slug=='acter-5536' and p['company']['ticker']=='5536' and row.get('period') in ('2024Q4','2025Q4'):
            try:
                bridge=next(claims[c] for c in row['claimIds'] if c in claims and 'bridge' in c)
                isolated_checks[check['id']]=_acter_q4_income_statement_evidence(row,bridge,by_id)
                continue
            except (KeyError,TypeError,ValueError,StopIteration,IndexError):raise fail() from None
        for sid in row.get('sourceIds',[]):
            if sid in kinsus_statements:
                proof[sid]=kinsus_statements[sid]
                continue
            e=by_id.get(sid)
            if not e or not e.get('citedPdfPages'):continue
            bridge=[claims[c] for c in row.get('claimIds',[]) if c in claims and 'bridge' in c and sid in claims[c].get('sourceIds',[])]
            if len(bridge)!=1:continue
            matches=re.findall(r'(?i)\bp\.\s*(\d+)',bridge[0].get('method',''))
            if not matches:continue
            n=int(matches[0]); parts=re.split(r'(?m)^\[Page ([0-9]+)\]\n',e['excerpt']); pages=dict(zip(map(int,parts[1::2]),parts[2::2]));
            if n not in pages:continue
            excerpt=f'Original cited PDF income statement page (physical):\n[Page {n}]\n'+pages[n].strip()
            proof[sid]={**e,'excerpt':excerpt,'citedPdfPages':[n],'citedExcerptSha256':sha256_text(excerpt),'coverage':'quarter_reconciliation_original_income_statement_page'}
        if proof:isolated_checks[check['id']]=proof
    # The headline fields do not have sourceIds in the canonical schema. Bind
    # the exact original financial/current-month evidence for this reviewed Acter
    # candidate; preserve other collections and their original full-page excerpts.
    collection_evidence={};monthly_claim_evidence={}
    if slug=='acter-5536' and p['company']['ticker']=='5536' and p['dashboard'].get('monthlyRevenue',{}).get('focusYear')==2026:
        latest=max((a for a in p['actuals'] if a.get('quarter') is not None),key=lambda a:a['period'])
        if latest['period']=='2026Q3':
            try:
                sid=latest['epsCalculation']['numerator']['sourceId'];assert sid==latest['epsCalculation']['denominator']['sourceId'] and sid in latest['sourceIds'];e=by_id[sid]
                parts=re.split(r'(?m)^\[Page ([0-9]+)\]\n',e['excerpt']); pp=dict(zip(map(int,parts[1::2]),parts[2::2]));assert all(n in pp for n in (6,28))
                assert all(token in pp[6] for token in ('14,277,917','39,262,316','12.86')) and all(token in pp[28] for token in ('1,596,086','124,081','12.86'))
                # Preserve exact original lines and column header; omit unrelated
                # comprehensive-income/diluted rows with an explicit marker.
                lines=pp[6].strip().splitlines();idx=next(i for i,l in enumerate(lines) if '14,277,917' in l and '39,262,316' in l);assert idx<12
                parent=next(l for l in lines if '8610' in l and '1,596,086' in l);eps=next(l for l in lines if '9750' in l and '12.86' in l)
                p6='\n'.join([*lines[:idx+1],'[Other statement rows omitted]',parent,eps]);basic=pp[28].split('基本每股盈餘：',1)[1].split('稀釋每股盈餘：',1)[0].strip();assert all(v in basic for v in ('1,596,086','124,081','12.86','115年'))
                excerpt='Original cited PDF pages (physical), exact relevant rows only:\n[Page 6]\n'+p6+'\n\n[Page 28]\n基本每股盈餘：\n'+basic
                q={**e,'excerpt':excerpt,'citedPdfPages':[6,28],'citedExcerptSha256':sha256_text(excerpt),'coverage':'headline_original_income_and_basic_eps_rows'}
                dashboard=p['dashboard']['monthlyRevenue'];assert dashboard['cumulativeThroughMonth']==11
                rows=sorted((a for a in p['monthlyRevenue'] if a['year']==2026 and a['month']<=9),key=lambda a:a['month']);assert [a['month'] for a in rows]==list(range(1,10)) and sum(a['revenue'] for a in rows)==39262316
                history={};
                for row in rows:
                    assert len(row['sourceIds'])==1;hsid=row['sourceIds'][0];he=by_id[hsid];assert not he['citedPdfPages'] and he['excerpt'].startswith('Official MOPS ');history[hsid]=he
                latest_month=next(a for a in p['monthlyRevenue'] if a['year']==2026 and a['month']==11);assert len(latest_month['sourceIds'])==1;msid=latest_month['sourceIds'][0];me=by_id[msid];assert msid.endswith('official-monthly-tpex') and me['excerpt'].startswith('Official exchange issuer row:');mdata=json.loads(me['excerpt'].split('\n',1)[1]);assert int(mdata['累計營業收入-當月累計營收'])==dashboard['reportedCumulative']==53095852 and round(float(mdata['累計營業收入-前期比較增減(%)']),2)==dashboard['reportedCumulativeYoy']==41.84
                collection_evidence={'report':{sid:q},'thesis':{sid:q},'dashboard':{sid:q,msid:me,**history}}
                # This canonical claim reconciles nine distinct official
                # historical MOPS rows to Q3 YTD; November cumulative alone
                # cannot establish the January-September sum.
                claim=claims.get('official-monthly-2026-11') or claims['acter-5536-official-monthly-2026-11']
                assert set(claim['sourceIds'])=={sid,msid} and 'PDF p.6' in claim['method']
                assert claim['text'].count('39,262,316')==2 and '0.000%' in claim['text']
                assert len(history)==9 and all(he.get('fileSha256') and he.get('citedExcerptSha256') for he in history.values())
                monthly_claim_evidence={'claimId':claim['id'],'quarter':q,'latest':me,'history':history,'sumTwdThousands':sum(r['revenue'] for r in rows),'reportTwdThousands':39262316}

            except (KeyError,TypeError,ValueError,AssertionError,StopIteration):raise fail() from None
    # Exact 2026 Kinsus comparison. Do not force other periods or issuers.
    kinsus_compare={}
    if slug=='kinsus-3189' and p['company']['ticker']=='3189' and '2026YTDQ3' in p['dashboard'].get('estimateNote','') and ('月報回推' in p['dashboard']['estimateNote'] or '9月月報公告累計' in p['dashboard']['estimateNote']):
        try:
            kinsus_compare=_kinsus_monthly_comparison(p,claims,by_id,srcs,kinsus_statements,kinsus_period_values)
            headline=_kinsus_headline_dependency_union(p,by_id,srcs,kinsus_compare)
            collection_evidence={col:headline for col in ('report','thesis','dashboard')}
        except (KeyError,TypeError,ValueError,AssertionError,StopIteration):raise fail() from None
    # Annual period rows can cite an interim filing solely for its prior
    # December 31 balance sheet comparison. Do not extend income-statement periods.
    annual_equity={};q4_full_proofs={}
    if slug=='acter-5536' and p['company']['ticker']=='5536':
        try:
            for period,annual_id,quarter_ids in [('2024FY','acter-2024fy',['acter-2025q3']),('2025FY','acter-2025fy',['acter-2026q1','acter-2026q2','acter-2026q3'])]:
                idx,row=next((i,r) for i,r in enumerate(p['earningsQuality']['periods']) if r['period']==period)
                bridge=claims.get('bridge-'+period.lower()) or claims['acter-5536-bridge-'+period.lower()]
                annual_base=annual_id;annual_id=annual_id if annual_id in by_id else 'acter-5536-'+annual_id
                expected=f"{round(row['shareholdersEquity']*1000):,}"
                roc=int(period[:4])-1911
                def equity_lines(sid,page,column):
                    e=by_id[sid];parts=re.split(r'(?m)^\[Page ([0-9]+)\]\n',e['excerpt']);pp=dict(zip(map(int,parts[1::2]),parts[2::2]));lines=pp[page].splitlines()
                    header=next(l for l in lines if re.fullmatch(r'\d{3}\.\d{1,2}\.\d{1,2}(?: \d{3}\.\d{1,2}\.\d{1,2})+',l))
                    date=header.split()[column];assert date==f'{roc}.12.31'
                    equity=next(l for l in lines if re.search(r'歸屬(?:於)?母公司業主之權益合計',l))
                    values=re.findall(r'\d[\d,]*',equity.split('合計',1)[1]);assert values[column*2]==expected
                    title=next(l for l in lines if '資產負債表' in l); unit=next(l for l in lines if '單位' in l and '千元' in l)
                    excerpt='Original balance-sheet comparison only (physical page):\n'+f'[Page {page}]\n'+'\n'.join((title,unit,header,'[Other rows omitted]',equity))
                    return {**e,'excerpt':excerpt,'citedPdfPages':[page],'citedExcerptSha256':sha256_text(excerpt),'coverage':'annual_year_end_equity_comparison_only'}
                assert annual_id in row['sourceIds'] and annual_id in bridge['sourceIds'] and f'{annual_base} ' in bridge['method']
                year=int(period[:4]);actual=next(x for x in p['actuals'] if x['period']==period)
                equity=equity_lines(annual_id,7,0)
                annual,annual_values=_acter_eq_proof(by_id[annual_id],equity,row,actual,year)
                q4=next((x for x in p['actuals'] if x['period']==f'{year}Q4'),None)
                if q4 is not None:
                    q4eq=next(x for x in p['earningsQuality']['periods'] if x['period']==q4['period'])
                    ytd=next(x for x in p['earningsQuality']['periods'] if x['period']==f'{year}YTDQ3')
                    ytd_id='acter-5536-acter-2025q3';news_id=f'acter-5536-acter-{year}q4-news'
                    ytd_e=by_id[ytd_id];news=by_id[news_id]
                    ytd_text,ytd_values=_acter_statement_proof(ytd_e,6,26,3 if year==2024 else 2,year,True,ytd,round((actual['grossProfit']-q4['grossProfit'])*1000))
                    ytd_proof={**ytd_e,'excerpt':ytd_text,'citedPdfPages':[6,26],'citedExcerptSha256':sha256_text(ytd_text),'coverage':'q4_nine_month_income_and_basic_eps'}
                    diffs={k:annual_values[k]-ytd_values[k] for k in ('revenue','grossProfit','operatingIncome','nonOperatingNet','pretaxIncome','incomeTax','netIncome','netIncomeAttributable','noncontrollingIncome')}
                    assert all(diffs[k]==round(q4eq[k]*1000) for k in ('revenue','operatingIncome','nonOperatingNet','pretaxIncome','incomeTax','netIncomeAttributable')) and diffs['grossProfit']==round(q4['grossProfit']*1000) and diffs['netIncomeAttributable']==round(q4['netIncome']*1000)
                    assert q4eq['shareholdersEquity']==row['shareholdersEquity']
                    assert round(q4eq['weightedAverageShares']*1000)==annual_values['weightedShares']==ytd_values['weightedShares']
                    assert q4['eps']==q4eq['reportedEps']==_ACTER_QUARTER_NEWS[news_id][3]
                    for k,label in [('netIncomeAttributable','numerator'),('weightedShares','denominator')]:
                        expected_value=diffs[k] if label=='numerator' else annual_values[k]
                        assert q4['epsCalculation'][label]['value']==expected_value
                    q4bridge=claims['acter-5536-bridge-'+q4['period'].lower()];q4eps=claims['acter-5536-eps-'+q4['period'].lower()]
                    assert all(set(c['sourceIds'])=={annual_id,ytd_id,news_id} for c in (q4bridge,q4eps))
                    q4_claim_values={('operatingProfit' if k=='operatingIncome' else 'parentNetIncome' if k=='netIncomeAttributable' else k):v for k,v in diffs.items()}
                    assert all(f'{k} {v:,}' in q4bridge['text'] for k,v in q4_claim_values.items())
                    q4_full_proofs[q4['period']]={'sources':{annual_id:annual,ytd_id:ytd_proof,news_id:news},'claimIds':[q4bridge['id'],q4eps['id']],'derivedQuarterTwdThousands':diffs,'weightedAverageSharesThousand':annual_values['weightedShares'],'reportedEPS':q4['eps'],'role':'Q4 income = annual physical p8 minus corresponding 9M physical p6 column; basic numerator reconciles both notes, day-weighted shares at thousand-share precision, issuer announcement supplies standalone Q4 EPS; annual p7 supports year-end equity.'}
                for sid_base in quarter_ids:
                    sid=sid_base if sid_base in by_id else 'acter-5536-'+sid_base
                    assert sid in row['sourceIds'] and sid in bridge['sourceIds'] and re.search(re.escape(sid_base)+r' [^；。]*PDF p\.5',bridge['method'])
                    q=equity_lines(sid,5,1)
                    annual_equity[f'package.earningsQuality.periods[{idx}]#{sid}']={'annual':annual,'quarter':q,'period':period,'bridgeClaimId':bridge['id'],'balanceDate':f'{period[:4]}-12-31','equityTwdThousands':int(expected.replace(',','')),'role':'Interim p5 is solely prior December 31 parent equity, not annual income/EPS. The attached annual source p7 confirms equity and p8/basic EPS note confirms full-year income and EPS for this same row.'}
        except (KeyError,TypeError,ValueError,AssertionError,StopIteration,IndexError):raise fail() from None
    epc_extra={}
    if epc_v11:
        author_evidence={};by_id={e['id']:e for e in selected}
        for cl in epc_author["claims"]:
            grouped={}
            for ref in cl["references"]:grouped.setdefault(ref["sourceId"],[]).append(ref)
            scoped={}
            for sid,refs in grouped.items():
                base=by_id[sid];assert all(ref["rawSha256"]==base["fileSha256"] for ref in refs)
                chunks=[(f'[Page {ref["pdfPage"]}]\n'+ref['excerpt']) if 'pdfPage' in ref else 'Official issuer row:\n'+json.dumps(ref['officialRow'],ensure_ascii=False) for ref in refs]
                excerpt='\n\n'.join(chunks);scoped[sid]={**base,'excerpt':excerpt,'citedPdfPages':[r['pdfPage'] for r in refs if 'pdfPage' in r],'citedExcerptSha256':sha256_text(excerpt),'coverage':'epc_author_exact_original_page_or_issuer_row'}
            author_evidence[cl["claimId"]]=scoped
        # Exact warning claim uses the same authenticated bounded source rows.
        if slug=="lk-6139":
            warn=[c for c in context.get("deterministicChecks",{}).get("checks",[]) if c.get("status")=="WARN_CROSS_SOURCE_REFERENCE"]
            if warn:
                from .epc_monthly_reference import CLAIM
                assert len(warn)==1
                claim=claims[CLAIM];proof=isolated_checks[warn[0]["id"]]
                author_evidence[CLAIM]={sid:proof[sid] for sid in claim["sourceIds"]}
        # Each legacy EPS/bridge claim gets its own exact source scope from
        # the same independently located financial row; never substitute for
        # a different claim or overwrite a richer author scope.
        if lk_financial_scope:
            for r in p["earningsQuality"]["periods"]:
                proof=lk_financial_scope["earningsQuality."+r["id"]]
                for cid in r["claimIds"]:
                    if cid not in claims or cid in author_evidence or not any(x in cid for x in ("eps-","bridge-")):continue
                    ids=claims[cid]["sourceIds"]
                    if set(ids).issubset(proof):author_evidence[cid]={sid:proof[sid] for sid in ids}
        epc_extra={"_isolatedFinancialEvidence":lk_financial_scope,"_isolatedClaimEvidence":author_evidence,"_epcAuthorScopeHash":epc_author["proofHash"],"_epcPipelineScopeHash":epc_pipeline.get("proofHash"),"_epcMarketScopeHash":sha(canonical(epc_market))}
    if kinsus_compare and epc_v11:raise fail()
    return {**context,**epc_extra,'sourceEvidence':selected,'_privateReferenceReviewBound':True,'_isolatedCheckEvidence':isolated_checks,'_isolatedAnnualEquityEvidence':annual_equity,'_isolatedActerQ4FullEvidence':q4_full_proofs,'_isolatedMonthlyClaimEvidence':monthly_claim_evidence,**({'_kinsusMonthlyComparisonEvidence':kinsus_compare,'_isolatedClaimEvidence':{kinsus_compare['claimId']:kinsus_compare['sources']}} if kinsus_compare else {}),**({'_isolatedHeadlineCollectionEvidence':collection_evidence} if collection_evidence else {})}
