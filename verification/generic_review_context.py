"""Bound the public review context to original cited issuer pages; no broker text transmitted."""
import json,re,hashlib
from html.parser import HTMLParser
from datetime import date
from .locators import load_source_locators
from .gemini_review import GeminiReviewError
from .hashing import sha256_text
from .broker_study import recompute_study


def prepare_generic_citations(context,root):
    p=context['package'];slug=p['company']['slug'];srcs={s['id']:s for s in p['sources']}
    def fail():return GeminiReviewError('Source-bound generic public evidence missing or changed',code='PUBLIC_PAGE_EVIDENCE_INVALID')
    def compact(text):return '\n'.join(re.sub(r'[ \t]+',' ',x).strip() for x in text.splitlines() if x.strip())
    evidence=context['sourceEvidence'];selected=[]
    if len(evidence)!=len(srcs) or {e['id'] for e in evidence}!=set(srcs):raise fail()
    try:recompute_study(root,p)
    except (OSError,KeyError,ValueError,TypeError,ArithmeticError,ImportError):raise fail() from None
    locators,_,locator_error=load_source_locators(root,slug,set(srcs))
    if locator_error:raise fail()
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
        elif sid.endswith('official-monthly-twse') or sid.endswith('official-monthly-tpex'):
            try: rows=[x for x in json.loads(raw) if str(x.get('公司代號'))==p['company']['ticker']]
            except (ValueError,TypeError,AttributeError):raise fail() from None
            if len(rows)!=1:raise fail()
            excerpt='Official exchange issuer row:\n'+json.dumps(rows[0],ensure_ascii=False);pages=[]
        else:
            parts=re.split(r'(?m)^\[Page ([0-9]+)\]\n',raw);idx=list(map(int,parts[1::2]));by_page=dict(zip(idx,parts[2::2]));
            if not idx or idx!=list(range(1,len(idx)+1)):raise fail()
            cited={int(n) for c in p['claims'] if sid in c.get('sourceIds',[]) for n in re.findall(r'(?i)\bp\.\s*(\d+)',c.get('method',''))}
            # A multi-source claim may cite a page only in one filing; retain all cited pages that exist, never invent a page.
            pages=sorted(n for n in cited if n in by_page and by_page[n].strip());
            if not pages:raise fail()
            excerpt='Original cited PDF pages (physical):\n'+'\n\n'.join(f'[Page {n}]\n{compact(by_page[n])}' for n in pages)
        selected.append({**e,'excerpt':excerpt,'citedPdfPages':pages,'citedExcerptSha256':sha256_text(excerpt),'coverage':'cited_official_pages'})
    # Scope quarter reconciliation to the exact cited income-statement page.
    # Full original cited pages remain in source/actual/claim review batches.
    isolated_checks={}; by_id={e['id']:e for e in selected}; claims={c['id']:c for c in p['claims']}
    for check in context.get('deterministicChecks',{}).get('checks',[]):
        if check.get('category')!='quarterly_revenue_reconciliation':continue
        ptr=re.fullmatch(r'/actuals/(\d+)/revenue',check.get('jsonPointer',''))
        if not ptr:continue
        row=p['actuals'][int(ptr[1])]; proof={}
        for sid in row.get('sourceIds',[]):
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
    return {**context,'sourceEvidence':selected,'_privateReferenceReviewBound':True,'_isolatedCheckEvidence':isolated_checks}
